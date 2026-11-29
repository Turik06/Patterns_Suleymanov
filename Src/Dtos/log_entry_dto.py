import json
from datetime import datetime
from Src.Core.entity_model import entity_model
from Src.Core.validator import validator
from Src.Core.event_type import event_type
from Src.Dtos.report_type_enum import report_type_enum


class log_entry_dto(entity_model):
    """DTO записи журнала событий"""

    __timestamp: datetime = None
    __event_type: str = ""
    __description: str = ""
    __action: str = ""
    __entity_type: str = ""
    __unique_code: str = ""
    __details: dict = None

    def __init__(
        self,
        event_type_name: str = "",
        action: str = "",
        entity_type: str = "",
        unique_code: str = "",
        details: dict = None,
        timestamp: datetime = None,
        description: str = "",
        **kwargs,
    ):
        super().__init__()
        raw_event = event_type_name or kwargs.get("event_type", kwargs.get("event", ""))
        self.__timestamp = timestamp if timestamp is not None else datetime.now()
        self.__event_type = str(raw_event or "").strip()
        self.__action = str(action or "").strip()
        self.__entity_type = str(entity_type or "").strip()
        self.__unique_code = str(unique_code or "").strip()
        self.__details = dict(details) if isinstance(details, dict) else {}
        self.__description = str(description or "").strip()
        if not self.__description and self.__event_type:
            self.__description = event_type.events().get(self.__event_type, "")

    @property
    def timestamp(self) -> datetime:
        """Метка времени события"""
        return self.__timestamp

    @property
    def event_type(self) -> str:
        """Тип события"""
        return self.__event_type

    @event_type.setter
    def event_type(self, value: str) -> None:
        validator.validate(value, str)
        self.__event_type = value.strip()

    @property
    def event(self) -> str:
        """Псевдоним для event_type"""
        return self.__event_type

    @event.setter
    def event(self, value: str) -> None:
        self.event_type = value

    @property
    def description(self) -> str:
        """Описание события"""
        return self.__description

    @description.setter
    def description(self, value: str) -> None:
        validator.validate(value, str)
        self.__description = value.strip()

    @property
    def action(self) -> str:
        """Действие или операция"""
        return self.__action

    @action.setter
    def action(self, value: str) -> None:
        validator.validate(value, str)
        self.__action = value.strip()

    @property
    def operation(self) -> str:
        """Псевдоним для action"""
        return self.__action

    @operation.setter
    def operation(self, value: str) -> None:
        self.action = value

    @property
    def entity_type(self) -> str:
        """Тип сущности или источник"""
        return self.__entity_type

    @entity_type.setter
    def entity_type(self, value: str) -> None:
        validator.validate(value, str)
        self.__entity_type = value.strip()

    @property
    def unique_code(self) -> str:
        """Идентификатор сущности"""
        return self.__unique_code

    @unique_code.setter
    def unique_code(self, value: str) -> None:
        validator.validate(value, str)
        self.__unique_code = value.strip()

    @property
    def id(self) -> str:
        """Псевдоним для unique_code"""
        return self.__unique_code

    @id.setter
    def id(self, value: str) -> None:
        self.unique_code = value

    @property
    def details(self) -> dict:
        """Дополнительные параметры"""
        return self.__details

    @details.setter
    def details(self, value: dict) -> None:
        validator.validate(value, dict)
        self.__details = value

    def get(self, key: str, default=None):
        """Словарный доступ для совместимости"""
        if self.__details and key in self.__details:
            return self.__details[key]
        if hasattr(self, key):
            val = getattr(self, key)
            if val:
                return val
        return default

    @classmethod
    def create(
        cls,
        event_type: str,
        action: str = "",
        entity_type: str = "",
        unique_code: str = "",
        details: dict = None,
        description: str = "",
        timestamp: datetime = None,
    ) -> "log_entry_dto":
        """Фабричный метод создания записи журнала событий"""
        dto = cls(
            event_type=event_type,
            action=action,
            entity_type=entity_type,
            unique_code=unique_code,
            details=details,
            timestamp=timestamp,
            description=description,
        )
        dto.name = f"{event_type}:{action}"[:50]
        return dto

    @classmethod
    def from_dict(cls, data: dict) -> "log_entry_dto":
        """Фабричный метод создания записи журнала из словаря"""
        validator.validate(data, dict)
        dto = cls(
            event_type=str(data.get("event_type", data.get("event", ""))),
            action=str(data.get("action", data.get("operation", ""))),
            entity_type=str(data.get("entity_type", data.get("target", ""))),
            unique_code=str(data.get("unique_code", data.get("id", ""))),
            details=data.get("details", data.get("params")),
            description=str(data.get("description", "")),
        )
        return dto

    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        result = {
            "timestamp": self.__timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": self.__event_type,
            "description": self.__description,
            "action": self.__action,
            "entity_type": self.__entity_type,
            "id": self.__unique_code,
        }
        if self.__details:
            result["details"] = self.__details
        return result


    def to_text(self) -> str:
        """Форматирование в текстовую строку лога"""
        time_str = self.__timestamp.strftime("%Y-%m-%d %H:%M:%S")
        desc = event_type.events().get(self.__event_type, "")
        desc_part = f" {desc}" if desc else ""

        params = []
        if self.__action:
            params.append(f"action: {self.__action}")
        if self.__entity_type:
            params.append(f"entity: {self.__entity_type}")
        if self.__unique_code:
            params.append(f"id: {self.__unique_code}")
        if self.__details:
            for k, v in self.__details.items():
                params.append(f"{k}: {v}")

        details_str = f" | {', '.join(params)}" if params else ""
        return f"[{time_str}] | [{self.__event_type}]{desc_part}{details_str}"

    def to_csv(self) -> str:
        """Форматирование в строку CSV"""
        time_str = self.__timestamp.strftime("%Y-%m-%d %H:%M:%S")
        details_clean = str(self.__details).replace('"', '""') if self.__details else ""
        return f'"{time_str}","{self.__event_type}","{self.__action}","{self.__entity_type}","{self.__unique_code}","{details_clean}"'

    def to_markdown(self) -> str:
        """Форматирование в строку таблицы Markdown"""
        time_str = self.__timestamp.strftime("%Y-%m-%d %H:%M:%S")
        details_str = json.dumps(self.__details, ensure_ascii=False) if self.__details else "-"
        return f"| {time_str} | {self.__event_type} | {self.__action or '-'} | {self.__entity_type or '-'} | {self.__unique_code or '-'} | {details_str} |"

    def to_json(self) -> str:
        """Форматирование в JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    def to_formatted(self, format_type) -> str:
        """Форматирование по типу отчета"""
        fmt = str(format_type).lower()
        if "csv" in fmt:
            return self.to_csv()
        if "markdown" in fmt or "md" in fmt:
            return self.to_markdown()
        if "json" in fmt:
            return self.to_json()
        return self.to_text()

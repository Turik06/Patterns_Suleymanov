import os
from datetime import datetime
from Src.Core.abstract_observabile import abstract_observabile
from Src.Core.event_type import event_type
from Src.Core.validator import validator
from Src.Dtos.report_type_enum import report_type_enum
from Src.Dtos.log_entry_dto import log_entry_dto
from Src.Logics.observer import observer


class logger_service(abstract_observabile):
    """Сервис логирования событий"""

    __log_file: str = "logs/app.log"
    __format: report_type_enum = report_type_enum.TXT
    __records: list = []
    __events = (
        event_type.change_settings(),
        event_type.load_settings(),
        event_type.crud_operation(),
        event_type.storage_operation(),
        event_type.web_call(),
    )

    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, "instance"):
            cls.instance = super(logger_service, cls).__new__(cls)
            cls.instance.__records = []
        return cls.instance

    def __init__(self, log_file: str = None, format_type: report_type_enum = report_type_enum.TXT):
        if log_file:
            self.__log_file = log_file
        if format_type:
            self.__format = format_type
        if not hasattr(self, "_logger_service__records") or self.__records is None:
            self.__records = []
        observer.add(self)

    @property
    def records(self) -> list[log_entry_dto]:
        """Буфер зафиксированных записей в памяти"""
        return list(self.__records)

    def clear(self) -> None:
        """Очистить буфер записей в памяти"""
        self.__records.clear()

    @property
    def log_file(self) -> str:
        return self.__log_file


    @log_file.setter
    def log_file(self, value: str) -> None:
        validator.validate(value, str)
        self.__log_file = value

    @property
    def format(self) -> report_type_enum:
        """Формат вывода логов"""
        return self.__format

    @format.setter
    def format(self, value: report_type_enum) -> None:
        self.__format = value

    def handler(self, event_types: str, params: object = None) -> None:
        """Обработка и запись события в лог"""
        if event_types not in self.__events:
            return

        if isinstance(params, log_entry_dto):
            entry = params
        elif isinstance(params, dict):
            entry = log_entry_dto(
                event_type=event_types,
                action=str(params.get("action", params.get("operation", ""))),
                entity_type=str(params.get("entity_type", "")),
                unique_code=str(params.get("id", "")),
                details=params,
            )
        else:
            entry = log_entry_dto(event_type=event_types, details={"value": str(params)} if params else {})

        self.__records.append(entry)

        line = entry.to_formatted(self.__format)

        print(line)
        log_dir = os.path.dirname(self.__log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        with open(self.__log_file, "a", encoding="utf-8") as file:
            file.write(line + "\n")


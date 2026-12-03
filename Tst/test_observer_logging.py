import os
import json
import pytest
from datetime import datetime
from Src.Core.abstract_observabile import abstract_observabile
from Src.Core.event_type import event_type
from Src.Core.exception import argument_exception
from Src.Dtos.report_type_enum import report_type_enum
from Src.Dtos.log_entry_dto import log_entry_dto
from Src.Logics.observer import observer
from Src.Logics.logger_service import logger_service
from Src.Logics.storage_manager import storage_manager
from Src.Logics.entity_service import entity_service
from Src.Logics.osv_service import osv_service
from Src.Models.storage_model import storage_model
from Src.Models.transaction_model import transaction_model
from Src.Models.settings_model import settings_model
from main import app


class mock_observer(abstract_observabile):
    """Тестовый наблюдатель для фиксации событий"""

    def __init__(self):
        self.events = []

    def handler(self, event_types: str, params: object = None) -> None:
        self.events.append((event_types, params))


def test_log_entry_dto_formats():
    """Проверка создания и форматирования log_entry_dto в различные форматы"""
    dto = log_entry_dto(
        event_type=event_type.crud_operation(),
        action="create",
        entity_type="range_model",
        unique_code="u123",
        details={"name": "штука"},
        timestamp=datetime(2026, 11, 29, 12, 0, 0),
    )

    # Валидация полей
    assert dto.action == "create"
    assert dto.operation == "create"
    assert dto.entity_type == "range_model"
    assert dto.unique_code == "u123"
    assert dto.id == "u123"
    assert dto.get("action") == "create"
    assert dto.get("name") == "штука"

    # Текстовый формат
    text = dto.to_text()
    assert "2026-11-29 12:00:00" in text
    assert "crud_operation" in text
    assert "action: create" in text
    assert "entity: range_model" in text

    # CSV формат
    csv_line = dto.to_csv()
    assert '"2026-11-29 12:00:00","crud_operation","create","range_model","u123"' in csv_line

    # Markdown формат
    md_line = dto.to_markdown()
    assert "| 2026-11-29 12:00:00 | crud_operation | create | range_model | u123 |" in md_line

    # JSON формат
    json_data = json.loads(dto.to_json())
    assert json_data["action"] == "create"
    assert json_data["entity_type"] == "range_model"
    assert json_data["id"] == "u123"

    assert dto.to_formatted(report_type_enum.CSV) == csv_line
    assert dto.to_formatted(report_type_enum.MARKDOWN) == md_line

    # Проверка фабричных методов create и from_dict
    created_dto = log_entry_dto.create(
        event_type=event_type.storage_operation(),
        action="add_storage",
        entity_type="storage_model",
        unique_code="s-1",
        details={"name": "Основной склад"},
    )
    assert created_dto.event == event_type.storage_operation()
    assert created_dto.action == "add_storage"
    assert created_dto.unique_code == "s-1"

    restored_dto = log_entry_dto.from_dict(created_dto.to_dict())
    assert restored_dto.event_type == created_dto.event_type
    assert restored_dto.action == created_dto.action
    assert restored_dto.unique_code == created_dto.unique_code



def test_observer_add_and_delete():
    """Проверка добавления и удаления подписчиков из наблюдателя"""
    obs = mock_observer()
    observer.add(obs)
    assert obs in observer.handlers

    # Дубликаты не должны добавляться
    observer.add(obs)
    assert observer.handlers.count(obs) == 1

    observer.delete(obs)
    assert obs not in observer.handlers


def test_observer_validate_type():
    """Проверка, что нельзя добавить неподходящий тип"""
    with pytest.raises(argument_exception):
        observer.add("не_наблюдатель")


def test_observer_create_calls_handler():
    """Проверка рассылки события подписчикам"""
    obs = mock_observer()
    observer.add(obs)

    dto = log_entry_dto(event_type=event_type.change_settings(), action="test", details={"test": 123})
    observer.create(event_type.change_settings(), dto)
    assert len(obs.events) > 0
    assert obs.events[-1] == (event_type.change_settings(), dto)

    observer.delete(obs)


def test_logger_service_writes_to_file(tmp_path):
    """Проверка записи логгером в файл в текстовом формате и формате CSV"""
    test_log = str(tmp_path / "test.log")
    logger = logger_service()
    logger.log_file = test_log
    logger.format = report_type_enum.TXT

    dto = log_entry_dto(event_type=event_type.storage_operation(), action="test_write")
    observer.create(event_type.storage_operation(), dto)

    assert os.path.exists(test_log)
    with open(test_log, "r", encoding="utf-8") as f:
        content = f.read()
    assert "storage_operation" in content
    assert "test_write" in content

    # Проверка смены формата на CSV
    test_csv = str(tmp_path / "test.csv")
    logger.log_file = test_csv
    logger.format = report_type_enum.CSV

    dto_csv = log_entry_dto(event_type=event_type.storage_operation(), action="csv_write", entity_type="test")
    observer.create(event_type.storage_operation(), dto_csv)

    with open(test_csv, "r", encoding="utf-8") as f:
        csv_content = f.read()
    assert "csv_write" in csv_content
    assert '"storage_operation"' in csv_content

    # Возврат настроек по умолчанию
    logger.format = report_type_enum.TXT
    logger.log_file = "logs/app.log"


def test_crud_operations_logging():
    """Проверка логирования CRUD операций с DTO"""
    obs = mock_observer()
    observer.add(obs)

    storage = storage_manager()
    storage.first_start()
    service = entity_service(storage)

    # Read
    first_range = list(storage.ranges.values())[0]
    service.get_entity("range_model", first_range.unique_code)

    crud_events = [e for e in obs.events if e[0] == event_type.crud_operation()]
    assert any(isinstance(e[1], log_entry_dto) and e[1].action == "read" for e in crud_events)

    # Create
    created = service.create_entity("range_model", {"name": "новая_ед_изм", "value": 10})
    crud_events = [e for e in obs.events if e[0] == event_type.crud_operation()]
    assert any(
        isinstance(e[1], log_entry_dto) and e[1].action == "create" and e[1].unique_code == created.unique_code
        for e in crud_events
    )

    # Update
    service.update_entity("range_model", created.unique_code, {"name": "обновленная_ед"})
    crud_events = [e for e in obs.events if e[0] == event_type.crud_operation()]
    assert any(isinstance(e[1], log_entry_dto) and e[1].action == "update" for e in crud_events)

    # Delete
    service.delete_entity("range_model", created.unique_code)
    crud_events = [e for e in obs.events if e[0] == event_type.crud_operation()]
    assert any(isinstance(e[1], log_entry_dto) and e[1].action == "delete" for e in crud_events)

    observer.delete(obs)


def test_storage_operations_logging():
    """Проверка логирования складских операций с DTO"""
    obs = mock_observer()
    observer.add(obs)

    storage = storage_manager()
    storage.first_start()

    # Добавление склада
    st = storage_model("Тестовый склад")
    storage.add_storage(st)

    # Добавление транзакции
    nom = list(storage.nomenclatures.values())[0]
    rng = list(storage.ranges.values())[0]
    tr = transaction_model(storage=st, nomenclature=nom, range_unit=rng, value=15.0)
    storage.add_transaction(tr)

    # Построение ОСВ
    osv_svc = osv_service(storage)
    osv_svc.build_osv()

    storage_events = [e for e in obs.events if e[0] == event_type.storage_operation()]
    assert all(isinstance(e[1], log_entry_dto) for e in storage_events)

    actions = [e[1].action for e in storage_events]
    assert "add_storage" in actions
    assert "add_transaction" in actions
    assert "build_osv" in actions

    observer.delete(obs)


def test_settings_change_logging():
    """Проверка логирования изменения настроек с DTO"""
    obs = mock_observer()
    observer.add(obs)

    settings = settings_model()
    settings.boss_name = "Новый Директор"
    settings.account_name = "Новый Бухгалтер"
    settings.is_first_start = True

    settings_events = [e for e in obs.events if e[0] == event_type.change_settings()]
    assert all(isinstance(e[1], log_entry_dto) for e in settings_events)

    fields = [e[1].details.get("field") for e in settings_events]
    assert "boss_name" in fields
    assert "account_name" in fields
    assert "is_first_start" in fields

    observer.delete(obs)


def test_web_call_logging():
    """Проверка логирования вызовов веб-методов через тестовый клиент с DTO"""
    obs = mock_observer()
    observer.add(obs)

    app.testing = True
    client = app.test_client()

    response = client.get("/api/reports/formats")
    assert response.status_code == 200

    web_events = [e for e in obs.events if e[0] == event_type.web_call()]
    assert len(web_events) > 0
    last_event = web_events[-1][1]
    assert isinstance(last_event, log_entry_dto)
    assert last_event.entity_type == "/api/reports/formats"
    assert last_event.details.get("status") == 200

    observer.delete(obs)

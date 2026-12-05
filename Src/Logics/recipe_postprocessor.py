from Src.Core.abstract_observabile import abstract_observabile
from Src.Core.event_type import event_type
from Src.Dtos.log_entry_dto import log_entry_dto
from Src.Logics.observer import observer
from Src.Logics.storage_manager import storage_manager


class recipe_postprocessor(abstract_observabile):
    """Очистить рецепты после удаления номенклатуры"""

    def __init__(self, storage: storage_manager):
        """Сохранить хранилище рецептов"""
        self._storage = storage

    def handler(self, event_types: str, params: object = None) -> None:
        """Обработать удаление номенклатуры"""
        if event_types != event_type.crud_operation() or not isinstance(params, log_entry_dto):
            return
        if params.action != "delete":
            return
        if self._storage.resolve_category(params.entity_type) != self._storage.nomenclature_key():
            return

        log_entries = []
        for recipe in self._storage.recipes.values():
            removed_rows = recipe.remove_nomenclature(params.unique_code)
            if removed_rows:
                log_entries.append(
                    log_entry_dto(
                        event_type=event_types,
                        action="remove_recipe_ingredient",
                        entity_type="recipe_model",
                        unique_code=recipe.unique_code,
                        details={
                            "nomenclature_code": params.unique_code,
                            "removed_rows": len(removed_rows),
                        },
                    ),
                )

        if log_entries:
            self._storage.rebuild_repository()
            for entry in log_entries:
                observer.create(event_types, entry)

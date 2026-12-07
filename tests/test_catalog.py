from dataclasses import FrozenInstanceError, replace
from datetime import date
from types import SimpleNamespace

import pytest

from aircraft_catalog.catalog import Catalog
from aircraft_catalog.errors import DuplicateIDError, InvalidPartError, PartNotFoundError

from parts import SENSOR, VALVE


def test_valid_part_is_immutable():
    """Проверяет поля детали и запрет на изменение её ID."""
    assert VALVE.mass == 320
    assert VALVE.manufacturer == "Завод А"
    with pytest.raises(FrozenInstanceError):
        VALVE.item_id = "другой"


def test_bad_text_field():
    """Проверяет отказ при пустых и неверных текстовых полях."""
    for field in ("item_id", "name", "category", "part_number", "manufacturer"):
        for value in ("", "  ", 42):
            with pytest.raises(InvalidPartError):
                replace(VALVE, **{field: value})


def test_bad_year():
    """Проверяет отказ при неверном типе или значении года."""
    for year in (0, date.today().year + 1, 2024.0, True):
        with pytest.raises(InvalidPartError):
            replace(VALVE, year=year)


def test_bad_mass():
    """Проверяет отказ при неверном типе или значении массы."""
    for mass in (0, -1, 0.5, True):
        with pytest.raises(InvalidPartError):
            replace(VALVE, mass=mass)


def test_add_get_remove():
    """Проверяет добавление, получение и удаление детали."""
    catalog = Catalog()
    assert catalog.add(VALVE) is None
    assert len(catalog) == 1
    assert VALVE.item_id in catalog
    assert catalog.get(VALVE.item_id) == VALVE
    assert catalog.remove(VALVE.item_id) == VALVE
    assert len(catalog) == 0
    assert VALVE.item_id not in catalog
    assert catalog.find_by_category(VALVE.category) == ()


def test_failed_operations_preserve_catalog():
    """Проверяет, что ошибки операций сохраняют прежние детали."""
    catalog = Catalog()
    catalog.add(VALVE)
    with pytest.raises(DuplicateIDError):
        catalog.add(replace(SENSOR, item_id=VALVE.item_id))
    with pytest.raises(PartNotFoundError):
        catalog.get("нет")
    with pytest.raises(PartNotFoundError):
        catalog.remove("нет")
    assert list(catalog) == [VALVE]
    assert catalog.find_by_category(SENSOR.category) == ()


def test_search_order_and_independent_results():
    """Проверяет поиск, порядок деталей и сохранность прежних результатов."""
    catalog = Catalog()
    second = replace(VALVE, item_id="AV-3", name="Клапан сливной", category=" гидравлика ")
    for item in (VALVE, SENSOR, second):
        catalog.add(item)
    assert list(catalog) == list(catalog) == [VALVE, SENSOR, second]
    saved = catalog.find_by_category("ГИДРАВЛИКА")
    assert saved == catalog.find_by_name("ЛаПаН") == (VALVE, second)
    assert catalog.find_by_name("насос") == ()
    catalog.remove(VALVE.item_id)
    assert VALVE.item_id not in catalog
    assert catalog.find_by_category(VALVE.category) == (second,)
    catalog.add(VALVE)
    assert list(catalog) == [SENSOR, second, VALVE]
    assert catalog.find_by_category(VALVE.category) == (second, VALVE)
    assert saved == (VALVE, second)


def test_catalog_view_reads_current_details():
    """Проверяет чтение через представление до и после изменений каталога."""
    catalog = Catalog()
    view = catalog.view()
    assert len(view) == 0
    catalog.add(VALVE)
    assert len(view) == 1
    assert VALVE.item_id in view
    assert list(view) == [VALVE]
    assert view.get(VALVE.item_id) == VALVE
    assert view.find_by_name("ЛаПаН") == (VALVE,)
    assert view.find_by_category("ГИДРАВЛИКА") == (VALVE,)

    for name in ("add", "remove", "load", "save", "items", "items_by_category", "catalog"):
        assert not hasattr(view, name)

    catalog.remove(VALVE.item_id)
    assert VALVE.item_id not in view
    assert view.find_by_category("гидравлика") == ()


def test_catalog_dictionaries_are_internal():
    """Проверяет защиту словарей от очистки через прежние публичные имена."""
    catalog = Catalog()
    catalog.add(VALVE)
    with pytest.raises(AttributeError):
        catalog.items.clear()
    with pytest.raises(AttributeError):
        catalog.items_by_category.clear()
    assert catalog.get(VALVE.item_id) == VALVE
    assert catalog.find_by_category(VALVE.category) == (VALVE,)


def test_add_rejects_non_aircraft_part():
    """Проверяет отказ при добавлении объекта, который прошёл мимо конструктора детали."""
    catalog = Catalog()
    catalog.add(VALVE)
    fake_part = SimpleNamespace(item_id="BAD", category=VALVE.category, mass=-1)

    with pytest.raises(InvalidPartError, match="AircraftPart"):
        catalog.add(fake_part)

    assert "BAD" not in catalog
    assert list(catalog) == [VALVE]
    assert catalog.find_by_category(VALVE.category) == (VALVE,)

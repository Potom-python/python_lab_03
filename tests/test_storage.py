import json
import os
from dataclasses import asdict, replace
from tempfile import TemporaryDirectory

import pytest

from aircraft_catalog.catalog import Catalog
from aircraft_catalog.errors import CorruptFileError, UnsupportedVersionError

from .parts import SENSOR, VALVE


def write_document(path, version, records):
    """Записывает тестовый JSON с заданной версией и списком записей."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"format_version": version, "items": records}, file, ensure_ascii=False)


def test_round_trip_replaces_catalog():
    """Проверяет сохранение и замену каталога данными из файла."""
    catalog = Catalog()
    catalog.add(SENSOR)
    view = catalog.view()
    source = Catalog()
    second = replace(VALVE, item_id="AV-1")
    source.add(VALVE)
    source.add(second)
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        source.save(path)
        with open(path, encoding="utf-8") as file:
            saved = json.load(file)
        assert saved == {
            "format_version": 1, "items": [asdict(VALVE), asdict(second)]
        }
        catalog.load(path)
    assert list(catalog) == [VALVE, second]
    assert catalog.get(second.item_id) == second
    assert catalog.find_by_category(VALVE.category) == (VALVE, second)
    assert catalog.find_by_category(SENSOR.category) == ()
    assert list(view) == [VALVE, second]


def test_empty_load():
    """Проверяет загрузку пустого списка деталей."""
    catalog = Catalog()
    catalog.add(VALVE)
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        Catalog().save(path)
        catalog.load(path)
    assert list(catalog) == []


def test_unknown_version():
    """Проверяет отказ при неподдерживаемой версии JSON."""
    catalog = Catalog()
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        for version in (0, 2, 3, 99):
            write_document(path, version, [])
            with pytest.raises(UnsupportedVersionError):
                catalog.load(path)
            assert len(catalog) == 0


def test_bad_document():
    """Проверяет отказ при повреждённом JSON или неверной структуре файла."""
    catalog = Catalog()
    catalog.add(VALVE)
    documents = (
        b'{"items": [',
        b"\xff",
        b"[]",
        b"{}",
        b'{"format_version":true,"items":[]}',
        b'{"format_version":"1","items":[]}',
        b'{"format_version":1,"items":{}}',
    )
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        for data in documents:
            with open(path, "wb") as file:
                file.write(data)
            with pytest.raises(CorruptFileError):
                catalog.load(path)
            assert list(catalog) == [VALVE]


def test_error_in_second_record_preserves_catalog():
    """Проверяет сохранность каталога при ошибке во второй записи."""
    first = asdict(VALVE)
    wrong_fields = first.copy()
    del wrong_fields["manufacturer"]
    catalog = Catalog()
    catalog.add(SENSOR)
    view = catalog.view()
    bad_mass = dict(first, item_id="AV-3", mass=0)
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        for bad in (first.copy(), bad_mass, wrong_fields, None):
            write_document(path, 1, [first, bad])
            with pytest.raises(CorruptFileError, match="№2"):
                catalog.load(path)
            assert list(catalog) == [SENSOR]
            assert catalog.get(SENSOR.item_id) == SENSOR
            assert VALVE.item_id not in catalog
            assert catalog.find_by_category(SENSOR.category) == (SENSOR,)
            assert catalog.find_by_category(VALVE.category) == ()
            assert list(view) == [SENSOR]
            assert view.find_by_category(SENSOR.category) == (SENSOR,)


def test_load_old_mass_key_and_save_new_key():
    """Проверяет чтение ключа mass_g и сохранение массы под ключом mass."""
    record = asdict(VALVE)
    record["mass_g"] = record.pop("mass")
    catalog = Catalog()
    with TemporaryDirectory() as directory:
        path = os.path.join(directory, "parts.json")
        write_document(path, 1, [record])
        catalog.load(path)
        assert catalog.get(VALVE.item_id).mass == VALVE.mass
        catalog.save(path)
        with open(path, encoding="utf-8") as file:
            assert json.load(file)["items"] == [asdict(VALVE)]

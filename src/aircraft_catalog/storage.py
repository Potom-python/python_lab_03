import json
from collections.abc import Iterable
from dataclasses import asdict

from .errors import CorruptFileError, DuplicateIDError, InvalidPartError, UnsupportedVersionError
from .model import AircraftPart

FORMAT_VERSION = 1


def save_parts(path: str, items: Iterable[AircraftPart]) -> None:
    """Записывает переданные детали в JSON по указанному пути.

    Перебирает items и превращает каждую деталь в словарь через asdict.
    Затем помещает эти словари в массив items и добавляет format_version
    на верхнем уровне документа. Открывает файл в режиме w, поэтому при
    повторном сохранении прежнее содержимое заменяется целиком.

    json.dump записывает документ с отступами и сохраняет читаемую кириллицу.
    После выхода из with файл закрывается.
    """
    document = {"format_version": FORMAT_VERSION, "items": [asdict(item) for item in items]}
    with open(path, "w", encoding="utf-8") as file:
        json.dump(document, file, ensure_ascii=False, indent=2)
        file.write("\n")


def read_parts(path: str) -> dict[str, AircraftPart]:
    """Читает JSON и возвращает словарь деталей по ID.

    Сначала открывает файл в UTF-8 и читает его через json.load. Затем
    проверяет, что корень документа является словарём, format_version
    содержит поддерживаемый номер, а items является списком.
    После этого проходит по записям с нумерацией от единицы. В старой записи
    переносит mass_g в mass, затем передаёт поля в AircraftPart через **record.
    Конструктор проверяет поля, а функция проверяет повтор ID в собранном
    словаре. При ошибке сообщает номер записи. Возвращает словарь только
    после проверки всего списка.
    """
    try:
        with open(path, encoding="utf-8") as file:
            document = json.load(file)
    except (ValueError, RecursionError) as error:
        raise CorruptFileError("Файл должен содержать JSON в кодировке UTF-8") from error

    if not isinstance(document, dict) or type(document.get("format_version")) is not int:
        raise CorruptFileError("В корне ожидается объект с целым полем format_version")
    version = document["format_version"]
    if version != FORMAT_VERSION:
        raise UnsupportedVersionError(f"Неподдерживаемая версия: {version}")
    if not isinstance(document.get("items"), list):
        raise CorruptFileError("Поле items должно содержать массив деталей")

    items = {}
    for number, record in enumerate(document["items"], start=1):
        try:
            if not isinstance(record, dict):
                raise InvalidPartError("Ожидается объект с полями детали")
            if "manufacturer" not in record:
                raise InvalidPartError("Пропущено поле manufacturer")
            if "mass" not in record and "mass_g" in record:
                record["mass"] = record.pop("mass_g")
            item = AircraftPart(**record)
            if item.item_id in items:
                raise DuplicateIDError(f"ID уже занят: {item.item_id}")
            items[item.item_id] = item
        except (TypeError, InvalidPartError, DuplicateIDError) as error:
            raise CorruptFileError(f"Ошибка в записи №{number}: {error}") from error
    return items

from collections.abc import Iterator

from . import storage
from .errors import DuplicateIDError, InvalidPartError, PartNotFoundError
from .model import AircraftPart


class Catalog:
    FORMAT_VERSION = storage.FORMAT_VERSION

    def __init__(self) -> None:
        """Создаёт пустой каталог со словарями по ID и категории."""
        self.__items: dict[str, AircraftPart] = {}
        self.__items_by_category: dict[str, dict[str, AircraftPart]] = {}

    def add(self, item: AircraftPart) -> None:
        """Добавляет деталь в каталог по её ID.

        Сначала проверяет, что передан объект AircraftPart. Затем ищет ID
        в основном словаре. Если ключ уже занят, выдаёт DuplicateIDError до изменения словарей. Если ID свободен, приводит
        категорию к одному регистру и убирает крайние пробелы.
        После этого сохраняет деталь в основном словаре и в словаре её категории.
        Если категория встречается впервые, setdefault создаёт для неё пустую группу.
        """
        if not isinstance(item, AircraftPart):
            raise InvalidPartError("В каталог можно добавить только AircraftPart")
        if item.item_id in self.__items:
            raise DuplicateIDError(f"ID уже занят: {item.item_id}")
        category = item.category.strip().casefold()
        self.__items[item.item_id] = item
        self.__items_by_category.setdefault(category, {})[item.item_id] = item

    def get(self, item_id: str) -> AircraftPart:
        """Возвращает деталь по ID или выдаёт PartNotFoundError."""
        try:
            return self.__items[item_id]
        except KeyError:
            raise PartNotFoundError(f"Деталь не найдена: {item_id}") from None

    def remove(self, item_id: str) -> AircraftPart:
        """Удаляет деталь из каталога и возвращает её.

        Сначала вызывает get, чтобы получить деталь по ID и узнать её категорию.
        Если такого ID нет, get выдаёт PartNotFoundError до удаления.
        Затем метод удаляет ID из основного словаря и из группы этой категории.
        Если в группе больше нет деталей, удаляет её из индекса категорий.
        """
        item = self.get(item_id)
        category = item.category.strip().casefold()
        group = self.__items_by_category[category]
        del self.__items[item_id]
        del group[item_id]
        if not group:
            del self.__items_by_category[category]
        return item

    def find_by_category(self, category: str) -> tuple[AircraftPart, ...]:
        """Возвращает детали категории в порядке добавления."""
        key = category.strip().casefold()
        group = self.__items_by_category.get(key, {})
        return tuple(group.values())

    def find_by_name(self, query: str) -> tuple[AircraftPart, ...]:
        """Ищет детали по части названия без учёта регистра."""
        needle = query.casefold()
        return tuple(item for item in self if needle in item.name.casefold())

    def __len__(self) -> int:
        """Возвращает число деталей в каталоге."""
        return len(self.__items)

    def __iter__(self) -> Iterator[AircraftPart]:
        """Позволяет перебирать детали в порядке добавления."""
        return iter(self.__items.values())

    def __contains__(self, item_id: str) -> bool:
        """Проверяет, есть ли деталь с указанным ID."""
        return item_id in self.__items

    def view(self) -> "CatalogView":
        """Возвращает представление каталога только для чтения."""
        return CatalogView(self)

    def save(self, path: str) -> None:
        """Сохраняет детали каталога в JSON по указанному пути."""
        storage.save_parts(path, self)

    def load(self, path: str) -> None:
        """Загружает каталог из JSON и строит индекс по категориям.

        Сначала read_parts проверяет содержимое файла и возвращает словарь
        деталей по ID. Затем метод перебирает эти детали в порядке файла
        и добавляет каждую в нужную группу категорий.
        Оба словаря присваиваются каталогу в конце. Если чтение или проверка
        записи вызовет ошибку, каталог продолжит использовать прежние словари.
        """
        items = storage.read_parts(path)
        items_by_category = {}
        for item in items.values():
            category = item.category.strip().casefold()
            items_by_category.setdefault(category, {})[item.item_id] = item

        self.__items = items
        self.__items_by_category = items_by_category


class CatalogView:
    """Предоставляет операции чтения исходного каталога.

    Хранит ссылку на Catalog. Каждый поиск вызывает соответствующий метод
    этого каталога. Обход, len и проверка ID через in тоже берут данные
    из текущего состояния. Поэтому представление, созданное до add,
    remove или load, при следующем обращении видит результат операции.
    """
    def __init__(self, catalog: Catalog) -> None:
        """Запоминает каталог, из которого представление будет читать детали."""
        self.__catalog = catalog

    def get(self, item_id: str) -> AircraftPart:
        """Возвращает деталь из исходного каталога по ID."""
        return self.__catalog.get(item_id)

    def find_by_name(self, query: str) -> tuple[AircraftPart, ...]:
        """Возвращает детали, в названии которых встречается запрос.

        Сначала приводит запрос к форме для сравнения без учёта регистра.
        Затем перебирает каталог и проверяет, входит ли запрос в название
        каждой детали после casefold. Совпадения попадают в кортеж
        в порядке добавления деталей.
        """
        return self.__catalog.find_by_name(query)

    def find_by_category(self, category: str) -> tuple[AircraftPart, ...]:
        """Возвращает детали указанной категории в порядке добавления.

        Сначала убирает крайние пробелы из запроса и приводит его к одному
        регистру через casefold. Затем ищет группу по этому ключу в индексе.
        Если группа найдена, собирает её детали в кортеж. Если группы нет,
        возвращает пустой кортеж.
        """
        return self.__catalog.find_by_category(category)

    def __len__(self) -> int:
        """Возвращает текущее число деталей в каталоге."""
        return len(self.__catalog)

    def __iter__(self) -> Iterator[AircraftPart]:
        """Позволяет перебирать детали исходного каталога."""
        return iter(self.__catalog)

    def __contains__(self, item_id: str) -> bool:
        """Проверяет наличие ID в исходном каталоге."""
        return item_id in self.__catalog

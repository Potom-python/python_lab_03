import argparse
import sys

from .catalog import Catalog
from .errors import CatalogError
from .model import AircraftPart, UNKNOWN_MANUFACTURER


def load_catalog(path: str) -> Catalog:
    """Загружает каталог из файла по переданному пути.

    Сначала создаёт пустой Catalog, затем вызывает его метод load. Если файл
    ещё не создан, возвращает пустой каталог, чтобы команда add могла добавить
    первую деталь. Если файл есть, но его не удалось прочитать или проверить,
    ошибка передаётся в обработчик CLI.
    """
    catalog = Catalog()
    try:
        catalog.load(path)
    except FileNotFoundError:
        pass
    return catalog


def show_parts(items) -> None:
    """Выводит детали в таблице с заголовками.

    В первую строку кладёт названия столбцов, после чего добавляет по строке
    для каждой детали. Год и масса переводятся в строки, чтобы можно было
    измерить их длину и выровнять вместе с остальными полями.

    zip(*rows) собирает столбцы из строк. Для каждого столбца map(len, column)
    вычисляет длины значений, а max выбирает наибольшую. Затем функция проходит
    по строкам и для каждой ячейки берёт её ширину по тому же индексу.
    ljust добавляет пробелы справа, join соединяет ячейки через вертикальную черту,
    после чего функция печатает строку.
    """
    headers = ("ID", "Название", "Категория", "Год", "Каталожный номер", "Масса (г)", "Изготовитель")
    rows = [headers]
    for item in items:
        rows.append((item.item_id, item.name, item.category, str(item.year),
                     item.part_number, str(item.mass), item.manufacturer))

    widths = [max(map(len, column)) for column in zip(*rows)]

    for row in rows:
        cells = []
        for i in range(len(row)):
            cells.append(row[i].ljust(widths[i]))
        print(" | ".join(cells).rstrip())


def change_catalog(args: argparse.Namespace) -> None:
    """Выполняет команду, которая меняет содержимое каталога.

    Сначала загружает файл, выбранный через --file. При команде add передаёт поля
    из args в AircraftPart, после чего каталог проверяет уникальность ID.
    При команде remove находит и удаляет деталь по ID. Удалённый объект
    используется в сообщении, чтобы показать название детали.

    После успешной операции сохраняет весь каталог в тот же файл и печатает
    подтверждение. Если проверка детали или операция с ID вызовет исключение,
    до сохранения выполнение не дойдёт.
    """
    catalog = load_catalog(args.file)
    if args.command == "add":
        item = AircraftPart(args.item_id, args.name, args.category, args.year,
                            args.part_number, args.mass, args.manufacturer)
        catalog.add(item)
        message = f"Добавлена деталь {item.item_id}: {item.name}"
    else:
        item = catalog.remove(args.item_id)
        message = f"Удалена деталь {item.item_id}: {item.name}"
    catalog.save(args.file)
    print(message)


def main() -> None:
    """Обрабатывает команды каталога через argparse.

    Сначала создаёт парсер и задаёт общий аргумент --file. По умолчанию каталог
    читается из parts.json в текущей папке. Затем для каждой команды задаёт свои
    аргументы. Год и масса переводятся в целые числа при разборе команды.
    Для find нужно выбрать один способ поиска, по названию или по категории.
    add: передаёт поля детали в change_catalog для проверки и сохранения.
    remove: передаёт ID для удаления и сохранения обновлённого каталога.
    get: получает одну деталь по ID и передаёт её в show_parts.
    list: передаёт всё представление каталога в show_parts.
    find: ищет по фрагменту названия или по полной категории.
    --help: выводит справку, которую argparse собирает из описаний команд.
    Например, python -m aircraft_catalog get AV-001 выводит деталь по ID,
    а python -m aircraft_catalog find --category Гидравлика выводит её категорию.
    Если список пуст или поиск ничего не нашёл, выводит отдельное сообщение.
    """
    parser = argparse.ArgumentParser(
        prog="python -m aircraft_catalog",
        description="Каталог авиационных деталей",
        epilog=(
            "Примеры команд:\n"
            "  python -m aircraft_catalog list\n"
            "  python -m aircraft_catalog get AV-9\n"
            "  python -m aircraft_catalog find --name клапан\n"
            "  python -m aircraft_catalog remove AV-9\n"
            "  python -m aircraft_catalog add --help"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--file", default="parts.json", metavar="ПУТЬ",
                        help="файл каталога (по умолчанию parts.json в текущей папке)")
    commands = parser.add_subparsers(dest="command", required=True, metavar="КОМАНДА")
    add = commands.add_parser("add", help="добавить деталь")
    add.add_argument("item_id", metavar="ID")
    add.add_argument("--name", required=True, help="название детали")
    add.add_argument("--category", required=True, help="категория")
    add.add_argument("--year", type=int, required=True, help="год выпуска")
    add.add_argument("--part-number", required=True, help="каталожный номер модели")
    add.add_argument("--mass", "--mass-g", type=int, required=True, help="масса в граммах")
    add.add_argument("--manufacturer", default=UNKNOWN_MANUFACTURER, help="изготовитель")
    commands.add_parser("list", help="показать все детали")
    commands.add_parser("get", help="показать деталь по ID").add_argument("item_id", metavar="ID")
    commands.add_parser("remove", help="удалить деталь по ID").add_argument("item_id", metavar="ID")
    find = commands.add_parser("find", help="найти детали по названию или категории")
    filters = find.add_mutually_exclusive_group(required=True)
    filters.add_argument("--name", help="фрагмент названия")
    filters.add_argument("--category", help="название категории")
    arguments = parser.parse_args()
    if arguments.command in ("add", "remove"):
        change_catalog(arguments)
        return

    view = load_catalog(arguments.file).view()
    if arguments.command == "get":
        show_parts((view.get(arguments.item_id),))
        return
    if arguments.command == "list":
        results = view
    elif arguments.name is not None:
        results = view.find_by_name(arguments.name)
    else:
        results = view.find_by_category(arguments.category)
    if not results:
        print("Каталог пуст." if arguments.command == "list" else "Совпадений нет.")
        return
    show_parts(results)


if __name__ == "__main__":
    try:
        main()
    except (CatalogError, OSError) as error:
        print(f"{type(error).__name__} Ошибка: {error}", file=sys.stderr)
        sys.exit(2)

# Базовый класс для ошибок каталога.
class CatalogError(Exception):
    pass


# Недопустимые поля детали.
class InvalidPartError(CatalogError):
    pass


# Деталь с таким ID уже есть в каталоге.
class DuplicateIDError(CatalogError):
    pass


# Деталь с запрошенным ID отсутствует.
class PartNotFoundError(CatalogError):
    pass


# Версия формата файла не поддерживается.
class UnsupportedVersionError(CatalogError):
    pass


# Повреждённый JSON или неверная структура каталога.
class CorruptFileError(CatalogError):
    pass

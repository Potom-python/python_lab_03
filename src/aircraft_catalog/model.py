from dataclasses import dataclass
from datetime import date

from .errors import InvalidPartError


UNKNOWN_MANUFACTURER = "Не указан"


@dataclass(frozen=True, slots=True)
class AircraftPart:
    item_id: str
    name: str
    category: str
    year: int
    part_number: str
    mass: int
    manufacturer: str = UNKNOWN_MANUFACTURER

    def __post_init__(self) -> None:
        """Проверяет поля после их заполнения конструктором dataclass.

        Сначала проходит по именам строковых полей и получает значения через
        getattr. Для каждого проверяет тип и убирает пробелы по краям при проверке
        на пустоту. Затем проверяет, что год является целым числом от 1
        до текущего года, а масса является положительным целым числом в граммах.
        Если одна из проверок не проходит, выдаёт InvalidPartError.
        Эти проверки выполняются при создании детали из команды add
        и при создании детали из записи JSON.
        """
        for field in ("item_id", "name", "category", "part_number", "manufacturer"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise InvalidPartError(f"{field} должно быть непустой строкой")

        if type(self.year) is not int or not 1 <= self.year <= date.today().year:
            raise InvalidPartError("Год выпуска должен быть целым числом от 1 до текущего года")
        if type(self.mass) is not int or self.mass <= 0:
            raise InvalidPartError("Масса должна быть целым положительным числом граммов")

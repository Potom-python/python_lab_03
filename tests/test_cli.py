import os
import subprocess
import sys
from tempfile import TemporaryDirectory


def run_cli(directory, *args):
    """Запускает команду в отдельном процессе и возвращает её вывод и код выхода."""
    src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
    env = dict(os.environ, PYTHONPATH=src, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-m", "aircraft_catalog", *args],
                          cwd=directory, env=env, capture_output=True, encoding="utf-8")


def valve_args(item_id):
    """Собирает аргументы для добавления тестового клапана."""
    return ["add", item_id, "--name", "Клапан обратный", "--category", "Гидравлика",
            "--year", "2024", "--part-number", "КО-07", "--mass", "320"]


def test_cli_catalog_between_runs():
    """Проверяет, что разные запуски команд работают с одним файлом каталога."""
    with TemporaryDirectory() as directory:
        empty = run_cli(directory, "list")
        assert empty.returncode == 0 and "Каталог пуст" in empty.stdout
        assert not os.path.exists(os.path.join(directory, "parts.json"))
        added = run_cli(directory, *valve_args("AV-9"), "--manufacturer", "Завод А")
        assert added.returncode == 0, added.stderr
        for args in (["list"], ["get", "AV-9"], ["find", "--name", "ЛаПаН"],
                     ["find", "--category", "гидравлика"]):
            result = run_cli(directory, *args)
            assert result.returncode == 0, result.stderr
            header, row = result.stdout.splitlines()
            assert [value.strip() for value in header.split("|")] == [
                "ID", "Название", "Категория", "Год", "Каталожный номер", "Масса (г)", "Изготовитель"
            ]
            assert [value.strip() for value in row.split("|")] == [
                "AV-9", "Клапан обратный", "Гидравлика", "2024", "КО-07", "320", "Завод А"
            ]
        assert "Совпадений нет" in run_cli(directory, "find", "--name", "датчик").stdout
        removed = run_cli(directory, "remove", "AV-9")
        assert removed.returncode == 0 and "Удалена" in removed.stdout
        assert "Каталог пуст" in run_cli(directory, "list").stdout
        assert os.listdir(directory) == ["parts.json"]
        missing = run_cli(directory, "get", "AV-9")
        assert missing.returncode == 2 and "не найдена" in missing.stderr


def test_cli_file_and_errors_preserve_data():
    """Проверяет выбор файла и сохранность его данных при ошибках команд."""
    with TemporaryDirectory() as directory:
        prefix = ["--file", "второй склад.json"]
        result = run_cli(directory, *prefix, *valve_args("AV-9"))
        assert result.returncode == 0, result.stderr
        path = os.path.join(directory, prefix[1])
        with open(path, "rb") as file:
            original = file.read()
        bad_mass = valve_args("AV-2")
        bad_mass[-1] = "-1"
        for args in (valve_args("AV-9"), ["remove", "нет"], bad_mass, ["add", "AV-3"]):
            error = run_cli(directory, *prefix, *args)
            assert error.returncode == 2 and error.stderr
            with open(path, "rb") as file:
                assert file.read() == original
        assert not os.path.exists(os.path.join(directory, "parts.json"))
        with open(path, "wb") as file:
            file.write(b"{")
        error = run_cli(directory, *prefix, *valve_args("AV-2"))
        assert error.returncode == 2 and "JSON" in error.stderr
        with open(path, "rb") as file:
            assert file.read() == b"{"


def test_help_and_required_command():
    """Проверяет справку и ошибку при запуске без команды."""
    with TemporaryDirectory() as directory:
        help_result = run_cli(directory, "--help")
        assert help_result.returncode == 0
        assert "python -m aircraft_catalog get AV-9" in help_result.stdout
        result = run_cli(directory)
        assert result.returncode == 2
        assert "usage:" in result.stderr

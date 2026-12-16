import json
import shutil
import hashlib
from pathlib import Path
from typing import Any


class FileUtils:

    @staticmethod
    def create_directory(path: str | Path) -> Path:
        directory = Path(path)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    @staticmethod
    def file_exists(path: str | Path) -> bool:
        return Path(path).is_file()

    @staticmethod
    def directory_exists(path: str | Path) -> bool:
        return Path(path).is_dir()

    @staticmethod
    def read_text(path: str | Path, encoding: str = "utf-8") -> str:
        return Path(path).read_text(encoding=encoding)

    @staticmethod
    def write_text(
        path: str | Path,
        content: str,
        encoding: str = "utf-8",
    ) -> Path:

        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding=encoding)

        return file_path

    @staticmethod
    def read_json(path: str | Path) -> Any:
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def write_json(
        path: str | Path,
        data: Any,
        indent: int = 4,
    ) -> Path:

        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=indent, default=str)

        return file_path

    @staticmethod
    def copy_file(
        source: str | Path,
        destination: str | Path,
    ) -> Path:

        source_path = Path(source)
        destination_path = Path(destination)

        if not source_path.is_file():
            raise FileNotFoundError(source_path)

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        return Path(
            shutil.copy2(source_path, destination_path)
        )

    @staticmethod
    def delete_file(path: str | Path) -> bool:
        file_path = Path(path)

        if not file_path.is_file():
            return False

        file_path.unlink()
        return True

    @staticmethod
    def get_file_size_mb(path: str | Path) -> float:
        file_path = Path(path)

        if not file_path.is_file():
            raise FileNotFoundError(file_path)

        return round(file_path.stat().st_size / (1024 ** 2), 4)

    @staticmethod
    def calculate_sha256(path: str | Path) -> str:
        file_path = Path(path)
        digest = hashlib.sha256()

        with file_path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)

        return digest.hexdigest()

    @staticmethod
    def list_files(
        directory: str | Path,
        extension: str | None = None,
        recursive: bool = False,
    ) -> list[Path]:

        root = Path(directory)

        if not root.is_dir():
            raise NotADirectoryError(root)

        iterator = root.rglob("*") if recursive else root.iterdir()

        files = [
            path for path in iterator
            if path.is_file()
            and (
                extension is None
                or path.suffix.lower() == extension.lower()
            )
        ]

        return sorted(files)
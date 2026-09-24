"""
Defines classes that represent and manage persistent storage of files and extracted data
"""

import shutil
import os
import json
from pathlib import Path
from datetime import datetime
from abc import ABC, abstractmethod

from pydantic import BaseModel

from .fs_permissions import PathMode, init_internal_dir, temporarily_writable


class BaseRepo[T](ABC):
    """
    Abstract base class for all file storage backends.

    Each backend stores artifacts keyed by file_id and exposes a normalized
    lifecycle: dump, load, exists, list_ids.
    """

    name: str

    def __init__(self, dst: Path, mode: PathMode = PathMode.READ) -> None:
        self.mode = mode
        self.path = init_internal_dir(dst / self.name, mode=mode)

    @abstractmethod
    def dump(self, file_id: str, data: T) -> None:
        """Persist an artifact for the given file_id."""

    @abstractmethod
    def load(self, file_id: str) -> T | None:
        """Load the artifact for file_id, or return None if missing."""

    @abstractmethod
    def exists(self, file_id: str) -> bool:
        """Return True if an artifact for file_id exists."""

    @abstractmethod
    def list_ids(self) -> list[str]:
        """Return all file_ids stored in this backend."""


class FileRepo(BaseRepo[Path]):
    """
    Base class for repositories that store filesystem artifacts.

    Each file is named "<file_id>.<extension>" under the designated
    `repo_root / name` directory. Extension may include or omit the leading dot;
    paths are normalized internally.

    """

    name: str = "bills"
    extension: str = "pdf"

    @property
    def _ext(self) -> str:
        """Normalized extension without leading dot."""
        return self.extension.lstrip(".")

    def _path_for(self, file_id: str) -> Path:
        """Return the filesystem path for the data file."""
        return self.path / f"{file_id}.{self._ext}"

    def dump(self, file_id: str, data: Path) -> None:
        """Store a file under the canonical repo location."""
        target = self._path_for(file_id)
        tmp = target.with_suffix(".tmp")
        with temporarily_writable(self.path):
            shutil.copy2(data, tmp)
            os.replace(tmp, target)

    def load(self, file_id: str) -> Path | None:
        """Return the path to the stored file, or None if missing."""
        path = self._path_for(file_id)
        return path if path.exists() else None

    def exists(self, file_id: str) -> bool:
        """Check whether a file exists for the given file_id."""
        return self._path_for(file_id).exists()

    def list_ids(self) -> list[str]:
        """List all ids of stored files."""
        if not self.path.exists():
            return []
        return [p.stem for p in self.path.glob(f"*.{self.extension}")]


class JsonDataRepo[T: BaseModel](BaseRepo[T]):
    """
    /!\\ TEMPORARY /!\\
    
    JSON-based implementation of BaseBillRepo.
    """

    name = "json_db"

    def __init__(self, dst: Path, model_cls: type[T]) -> None:
        super().__init__(dst)
        self._model_cls = model_cls

    def _path_for(self, file_id: str) -> Path:
        """Return the filesystem path for the bill's JSON file."""
        return self.path / f"{file_id}.json"

    def dump(self, file_id: str, data: T) -> None:
        """Write bill data and metadata to a JSON file."""

        metadata = {
            "type": type(data).__name__,
            "pdf_hash": file_id,
            "parsed_at": datetime.now().isoformat(),
        }
        payload = {
            "data": data.model_dump(mode="json"),
            "metadata": metadata,
        }

        with temporarily_writable(self.path):
            json_path = self._path_for(file_id)
            with json_path.open("w", encoding="utf-8") as fp:
                json.dump(payload, fp, ensure_ascii=False, indent=2)

    def load(self, file_id: str) -> T | None:
        """Load bill information from JSON, returning None if missing."""
        json_path = self._path_for(file_id)

        if not json_path.exists():
            return None

        with json_path.open("r", encoding="utf-8") as fp:
            payload = json.load(fp)

        return self._model_cls.model_validate(payload["data"])

    def exists(self, file_id: str) -> bool:
        """Return True if the JSON file exists for bill_id."""
        return self._path_for(file_id).exists()

    def list_ids(self) -> list[str]:
        """Return all bill_ids stored as JSON files."""
        if not self.path.exists():
            return []
        return [p.stem for p in self.path.glob("*.json")]

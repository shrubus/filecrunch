"""
Core abstractions for storage backends.

Concrete implementations live in modules under `io.storage`.
"""

import shutil
import os
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Type

from ..fs_permissions import PathMode, init_internal_dir, temporarily_writable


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


class BaseFileRepo(BaseRepo[Path]):
    """
    Base class for repositories that store filesystem artifacts.

    Each file is named "<file_id>.<extension>" under the designated
    `repo_root / name` directory. Extension may include or omit the leading dot;
    paths are normalized internally.
    """

    extension: str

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


class BaseDataRepo[T](BaseRepo[T]):
    """Base class for repositories that store structured parsed data."""

    def __init__(self, dst: Path, model_cls: Type[T]) -> None:
        super().__init__(dst)
        self._model_cls = model_cls

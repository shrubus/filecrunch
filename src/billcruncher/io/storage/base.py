"""
Core abstractions for storage backends.

Concrete implementations live in modules under `io.storage`.
"""

from pathlib import Path
from abc import ABC, abstractmethod
from ..fs_permissions import PathMode, init_internal_dir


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

"""
Core abstractions for BillCruncher's storage backends, which live in sibling modules under `io.db`.
"""

from abc import ABC, abstractmethod
from pathlib import Path

from ..fs_permissions import PathMode, initialize_dir


class BaseBillRepo[T](ABC):
    """
    Abstract base class for all bill storage backends.

    Each backend stores artifacts keyed by bill_id and exposes a normalized
    lifecycle: dump, load, exists, list_ids.

    Concrete backends (JSON, PDF, SQLite, etc.) implement the details.
    """

    def __init__(self, state_root: Path, mode: PathMode) -> None:
        self.state_root = initialize_dir(state_root, mode)
        self.mode = mode

    @abstractmethod
    def dump(self, bill_id: str, data: T) -> None:
        """Persist an artifact for the given bill_id."""

    @abstractmethod
    def load(self, bill_id: str) -> T | None:
        """Load the artifact for bill_id, or return None if missing."""

    @abstractmethod
    def exists(self, bill_id: str) -> bool:
        """Return True if an artifact for bill_id exists."""

    @abstractmethod
    def list_ids(self) -> list[str]:
        """Return all bill_ids stored in this backend."""

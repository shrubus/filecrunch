"""
Initialization of the internal state root directory shared across all environments.
"""

from pathlib import Path
from dataclasses import dataclass

from billcruncher import BillCruncherError

from .fs_permissions import initialize_dir, remove_io_tree
from .fs_permissions import PathMode


class StateRootError(BillCruncherError):
    """Raised when the state root cannot be initialized or managed."""


@dataclass(frozen=True)
class StateRootPaths:
    """Canonical paths that make up the state directory."""

    root: Path
    data: Path
    logs: Path
    config_file: Path


class StateRootService:
    """Lifecycle manager for the internal state root directory."""

    def __init__(self, root: Path, mode: PathMode):
        if not root.parent.is_dir():
            no_dir_mgs = f"State root parent should be an existing directory: {root}"
            raise StateRootError(no_dir_mgs)
        self.root = root
        self.mode = mode
        self._paths = self._initialize()

    def _initialize(self) -> StateRootPaths:
        """Create or reconcile the canonical state root layout."""
        root = initialize_dir(self.root, self.mode)
        data = initialize_dir(self.root / "data", self.mode)
        logs = initialize_dir(self.root / "logs", PathMode.WRITE)
        config_file = self.root / "config.json"

        return StateRootPaths(root, data, logs, config_file)

    @property
    def path(self) -> StateRootPaths:
        """Read-only view of the canonical filesystem layout for this state root."""
        return self._paths

    def reset(self) -> None:
        """Remove all contents from the state root and rebuild it."""
        if self.root.is_dir():
            remove_io_tree(self.root)

        self._paths = self._initialize()

    def reset_data(self) -> None:
        """Remove all contents from the data directory only."""
        data_dir = self._paths.data

        if data_dir.is_dir():
            remove_io_tree(data_dir)

        initialize_dir(data_dir, self.mode)

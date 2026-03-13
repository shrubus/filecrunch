"""
Initialization of the internal state-root directory shared across all environments.
"""

from pathlib import Path
from dataclasses import dataclass

from billcruncher import BillCruncherError

from ..fs_permissions import initialize_dir, remove_io_tree
from ..fs_permissions import PathMode, DirScope


class StateRootError(BillCruncherError):
    """Raised when the state-root cannot be initialized or managed."""


@dataclass(frozen=True)
class StateRootPaths:
    """Canonical paths that make up the state directory."""

    root: Path
    config_file: Path
    logs: Path
    data: Path
    files: Path


class StateRootService:
    """Lifecycle manager for the internal state-root directory."""

    def __init__(self, root: Path, mode: PathMode):
        if not root.parent.is_dir():
            no_dir_mgs = f"State-root parent directory must exist: {root.parent}"
            raise StateRootError(no_dir_mgs)
        self.root = root
        self.mode = mode
        self._paths = self._initialize()

    def _initialize(self) -> StateRootPaths:
        """
        Create or reconcile the canonical state-root layout:

            state_root/
                config.json
                logs/
                data/
                    sqlite.db
                    files/

        """
        root = initialize_dir(self.root, self.mode)
        config_file = root / "config.json"
        logs = initialize_dir(root / "logs", PathMode.WRITE)
        data = initialize_dir(root / "data", self.mode)
        files = initialize_dir(data / "files", self.mode)

        return StateRootPaths(
            root=root,
            config_file=config_file,
            logs=logs,
            data=data,
            files=files,
        )

    @property
    def path(self) -> StateRootPaths:
        """Read-only view of the canonical filesystem layout for this state-root."""
        return self._paths

    def _confirm_operation(self) -> None:
        """Prompt the user for explicit confirmation before destructive operations."""
        confirm_msg = (
            "DANGER: this command deletes internal databases and repositories. "
            "Type 'yes' to continue: "
        )
        is_safe = input(confirm_msg)
        if is_safe.lower().strip() != "yes":
            raise SystemExit("State-root operation aborted")

    def remove(self, force: bool = False) -> None:
        """Remove the state-root directory."""
        if not force:
            self._confirm_operation()

        if self.root.is_dir():
            remove_io_tree(self.root)

    def reset(self, force: bool = False) -> None:
        """Remove all contents from the state-root and rebuild it."""
        self.remove(force=force)
        self._paths = self._initialize()

    def reset_data(self, force: bool = False) -> None:
        """Remove all contents from the data directory only."""
        if not force:
            self._confirm_operation()

        data_dir = self.path.data
        if data_dir and data_dir.is_dir():
            remove_io_tree(data_dir, parent_scope=DirScope.INTERNAL)

        initialize_dir(data_dir, self.mode)
        self._paths = self._initialize()

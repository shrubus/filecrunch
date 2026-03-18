"""
Initialization of the internal state-root directory shared across all environments.
"""

from pathlib import Path
from dataclasses import dataclass

from billcruncher import BillCruncherError

from ..fs_permissions import init_internal_dir, remove_internal_tree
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
            no_dir_msg = f"State-root parent directory must exist: {root.parent}"
            raise StateRootError(no_dir_msg)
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
        root = init_internal_dir(self.root, mode=self.mode)
        config_file = root / "config.json"
        logs = init_internal_dir(root / "logs", mode=PathMode.WRITE)
        data = init_internal_dir(root / "data", mode=self.mode)
        files = init_internal_dir(data / "files", mode=self.mode)

        return StateRootPaths(
            root=root,
            config_file=config_file,
            logs=logs,
            data=data,
            files=files,
        )

    def get_paths(self) -> StateRootPaths:
        """Read-only view of the canonical filesystem layout for this state-root."""
        return self._paths

    def _confirm_operation(self) -> None:
        """Prompt the user for explicit confirmation before destructive operations."""
        confirm_msg = (
            "DANGER: this command deletes internal state, including databases and repositories. "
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
            remove_internal_tree(self.root, parent_scope=DirScope.EXTERNAL)

    def reset(self, force: bool = False) -> None:
        """Remove all contents from the state-root and rebuild it."""
        self.remove(force=force)
        self._paths = self._initialize()

    def reset_data(self, force: bool = False) -> None:
        """Remove all contents from the data directory only."""
        if not force:
            self._confirm_operation()

        data_dir = self.get_paths().data
        if data_dir and data_dir.is_dir():
            remove_internal_tree(data_dir, parent_scope=DirScope.INTERNAL)

        init_internal_dir(data_dir, mode=self.mode)
        self._paths = self._initialize()

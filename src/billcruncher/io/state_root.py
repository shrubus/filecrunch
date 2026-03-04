"""
Initialization of the internal state root directory shared across all environments.
"""

from pathlib import Path
from dataclasses import dataclass
import os
import shutil

from .fs_permissions import PathMode, initialize_dir, NotExistDirectoryError


@dataclass(frozen=True)
class StateRootPaths:
    """Canonical paths that make up the state directory."""

    root: Path
    persistent: Path
    logs: Path
    config_file: Path


def initialize_state_root_paths(state_root: Path, mode: PathMode) -> StateRootPaths:
    """
    Initialize the state root directory.

    Creates the canonical internal layout and applies the permission model:
      • state_root/ and persistent/ are locked down according to `mode`
      • persistent/logs/ is always writable for logging
    """

    if not state_root.parent.is_dir():
        raise NotExistDirectoryError(
            f"State root parent should be an existing directory: {state_root}"
        )

    root = initialize_dir(state_root, mode)
    persistent = initialize_dir(state_root / "persistent", mode)
    logs = initialize_dir(persistent / "logs", PathMode.WRITE)
    config = persistent / "config.json"

    return StateRootPaths(root, persistent, logs, config)


def reset_state_root(state_root: Path) -> None:
    """
    Reset the state root directory by removing all ephemeral subdirectories.
    The persistent/ subtree (including logs and config) is preserved.
    """

    for path in state_root.iterdir():
        if path.name != "persistent":
            os.chmod(path, PathMode.WRITE.value)
            shutil.rmtree(path, ignore_errors=True)

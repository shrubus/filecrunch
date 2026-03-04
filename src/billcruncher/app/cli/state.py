"""
Helpers for managing the state root directory used by the CLI application.
"""

import os
from pathlib import Path

from billcruncher.io import (
    PathMode,
    StateRootPaths,
    initialize_state_root_paths,
    reset_state_root,
)


def resolve_cli_state_root_paths(mode: PathMode = PathMode.READ) -> StateRootPaths:
    """
    Resolve the default state root directory path for CLI usage and initialize it.

    Resolution order:
      1. $XDG_DATA_HOME/billcruncher if set
      2. ~/.local/share/billcruncher otherwise
    """
    root = (
        Path(xdg).expanduser() / "billcruncher"
        if (xdg := os.environ.get("XDG_DATA_HOME"))
        else Path.home() / ".local" / "share" / "billcruncher"
    )

    root.mkdir(parents=True, exist_ok=True)

    return initialize_state_root_paths(root, mode)


def reset_cli_state_root(state_root: Path) -> None:
    """
    Reset the CLI state root directory by removing all ephemeral subdirectories.
    The persistent/ subtree (including logs and config) is preserved.
    """

    reset_state_root(state_root)
    print(f"Reset completed for: {state_root}")

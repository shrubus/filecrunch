"""
Helper for resolving the state root directory used by the CLI application.
"""

import os
from pathlib import Path


def resolve_cli_data_path(*, name: str) -> Path:
    """
    Resolve the default state root directory path for CLI usage.

    Resolution order:
      1. $XDG_DATA_HOME/billcruncher if set
      2. ~/.local/share/billcruncher otherwise
    """
    parent = (
        Path(xdg).expanduser()
        if (xdg := os.environ.get("XDG_DATA_HOME"))
        else Path.home() / ".local" / "share"
    )

    parent.mkdir(parents=True, exist_ok=True)

    return (parent / name).resolve()

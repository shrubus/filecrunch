"""
Helper for resolving the state root directory used by the CLI application.
"""

import os
from pathlib import Path


def resolve_state_root() -> Path:
    """
    Resolve the default state root directory path for CLI usage.

    Resolution order:
      1. $XDG_DATA_HOME/billcruncher if set
      2. ~/.local/share/billcruncher otherwise
    """
    root = (
        Path(xdg).expanduser() / "billcruncher"
        if (xdg := os.environ.get("XDG_DATA_HOME"))
        else Path.home() / ".local" / "share" / "billcruncher"
    )

    root.parent.mkdir(parents=True, exist_ok=True)

    return root

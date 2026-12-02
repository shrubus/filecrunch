# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Helpers for resolving the environment root directories used by the CLI application.
"""

import os
from pathlib import Path


def resolve_cli_data_root() -> Path:
    """
    Resolve the default environment data root directory path for CLI usage.

    Resolution order:
      1. $XDG_DATA_HOME/ if set
      2. ~/.local/share/ otherwise
    """
    env_data_root = (
        Path(xdg).expanduser()
        if (xdg := os.environ.get("XDG_DATA_HOME"))
        else Path.home() / ".local" / "share"
    )

    env_data_root.mkdir(parents=True, exist_ok=True)

    return env_data_root.resolve()


def resolve_cli_state_root() -> Path:
    """
    Resolve the default environment state root directory path for CLI usage.

    Resolution order:
      1. $XDG_STATE_HOME/ if set
      2. ~/.local/state/ otherwise
    """
    env_state_root = (
        Path(xdg).expanduser()
        if (xdg := os.environ.get("XDG_STATE_HOME"))
        else Path.home() / ".local" / "state"
    )

    env_state_root.mkdir(parents=True, exist_ok=True)

    return env_state_root.resolve()


def resolve_cli_config_root() -> Path:
    """
    Resolve the default environment config directory path for CLI usage.

    Resolution order:
      1. $XDG_CONFIG_HOME/ if set
      2. ~/.config/ otherwise
    """
    env_config_root = (
        Path(xdg).expanduser()
        if (xdg := os.environ.get("XDG_CONFIG_HOME"))
        else Path.home() / ".config"
    )

    env_config_root.mkdir(parents=True, exist_ok=True)

    return env_config_root.resolve()

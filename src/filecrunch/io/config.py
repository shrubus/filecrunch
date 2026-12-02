# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Helpers for reading and writing the FileCrunch configuration file.

This module provides minimal filesystem utilities for loading and saving a
JSON configuration file.
"""

import json
import os
import hashlib
from pathlib import Path
from typing import Any

from .filesystem import temporarily_writable
from .exceptions import IoError


class ConfigError(IoError):
    """Raise if JSON configuration file cannot be read correctly"""


def _move_corrupted_config(config_file: Path, sha: str) -> None:
    """
    Rename the corrupted configuration file to `config_corrupted_<sha>.json` for future reference.
    Raise ConfigError if the corrupted file cannot be renamed.
    """
    backup = config_file.parent / f"config_corrupted_{sha}.json"

    try:
        with temporarily_writable(config_file.parent):
            os.replace(config_file, backup)
    except OSError as e:
        err_msg = f"Config file is corrupted and could not be renamed: {config_file}"
        raise ConfigError(err_msg) from e


def read_config(config_file: Path) -> dict[str, Any]:
    """
    Load and return the JSON configuration stored in `config_file`.

    If the config file does not exist, return an empty dictionary.

    If the file exists but contains invalid JSON, move it aside as
    `config_corrupted_<hash>.json` and return an empty dictionary.

    If the file exists but cannot be moved, raise a ConfigError.
    """

    if not config_file.is_file():
        return {}

    try:
        raw = config_file.read_bytes()
    except OSError as e:
        raise ConfigError(f"Cannot read config file: {config_file}") from e

    sha = hashlib.sha256(raw).hexdigest()[:8]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        _move_corrupted_config(config_file, sha)
        return {}

    if not isinstance(data, dict):
        _move_corrupted_config(config_file, sha)
        return {}

    return data


def write_config(config_file: Path, config: dict[str, Any]) -> Path:
    """
    Write the passed configuration dictionary to `config_file` and return
    the config file path.
    """
    with temporarily_writable(config_file.parent):
        with config_file.open("w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, sort_keys=True)
    return config_file

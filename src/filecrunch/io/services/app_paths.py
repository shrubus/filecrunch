# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Initialization of the internal app directories and files shared across all environments.
"""

from pathlib import Path

from ..filesystem import init_internal_dir, remove_internal_tree, PathMode


class AppPathsService:
    """Lifecycle manager for the internal app directories and files."""

    def __init__(
        self,
        app_name: str,
        env_data_root: Path,
        env_state_root: Path,
        env_config_root: Path,
    ):
        self._data_dir = env_data_root / app_name
        self._state_dir = env_state_root / app_name
        self._config_dir = env_config_root / app_name
        self._log_file = self._state_dir / "runtime.log"
        self._config_file = self._config_dir / "config.json"

    @property
    def data(self) -> Path:
        """Lazily initialized path to app internal data directory."""
        if not self._data_dir.exists(follow_symlinks=False):
            init_internal_dir(self._data_dir, mode=PathMode.WRITE)
        return self._data_dir

    @property
    def log(self) -> Path:
        """Path to log file; app state directory is lazily initialized."""
        if not self._state_dir.exists(follow_symlinks=False):
            init_internal_dir(self._state_dir, mode=PathMode.WRITE)
        return self._log_file

    @property
    def config(self) -> Path:
        """Path to config file; app config directory is lazily initialized."""
        if not self._config_dir.exists(follow_symlinks=False):
            init_internal_dir(self._config_dir, mode=PathMode.WRITE)
        return self._config_file

    def _confirm_operation(self) -> None:
        """Prompt the user for explicit confirmation before destructive operations."""
        confirm_msg = (
            "DANGER: this command deletes internal data, including databases and repositories. "
            "Type 'yes' to continue: "
        )
        is_safe = input(confirm_msg)
        if is_safe.lower().strip() != "yes":
            raise SystemExit("Path removal operation aborted")

    def remove(self, force: bool = False) -> None:
        """Remove all app internal directories."""
        if not force:
            self._confirm_operation()

        if self._data_dir.is_dir():
            remove_internal_tree(self._data_dir)
        if self._config_dir.is_dir():
            remove_internal_tree(self._config_dir)
        if self._state_dir.is_dir():
            remove_internal_tree(self._state_dir)

    def reset_data(self, force: bool = False) -> None:
        """Remove data directory."""
        if not force:
            self._confirm_operation()
        if self._data_dir.is_dir():
            remove_internal_tree(self._data_dir)

    def reset_log(self) -> None:
        """Remove the log file."""
        if self._log_file.is_file():
            self._log_file.unlink(missing_ok=True)

    def reset_config(self) -> None:
        """Remove the config file."""
        if self._config_file.is_file():
            self._config_file.unlink(missing_ok=True)

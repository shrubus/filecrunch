"""
Manage the user home directory.

This module handles creation, removal, relocation, and configuration of the
user-specific home directory.
"""

from pathlib import Path
import os

from billcruncher import BillCruncherError

from ..exceptions import IoError

from ..filesystem import (
    DirScope,
    PathMode,
    init_internal_dir,
    remove_internal_tree,
    temporarily_writable,
    IoPermissionError,
)
from ..config import read_config, write_config


class UserHomeDirException(BillCruncherError):
    """Raised when user home directory operations fail."""


class UserHomeService:
    """
    Manage resolution, creation, removal, renaming, and relocation of the user-specific
    BillCruncher home directory. The home directory is defined by a parent directory and
    a name, both stored in `state_root/persistent/config.json`.
    """

    def __init__(
        self,
        config_file: Path,
        mode: PathMode,
        default_dst: Path | None = None,
        default_name: str | None = None,
    ):
        self.config_file = config_file
        self.default_dst = default_dst
        self.default_name = default_name
        self.mode = mode

    def get_path(self) -> Path:
        """
        Return the resolved user home directory <dst>/<name>.

        Raises UserHomeDirException if no canonical home exists.
        """
        dst, name = self._get_config()
        if dst is None or name is None:
            raise UserHomeDirException("The home directory does not exist")
        return dst / name

    def _is_user_dir(self, path: Path | None) -> Path | None:
        """
        Validate that the user-provided parent directory exists and is a directory.
        """
        if path is None:
            return None

        if not path.exists():
            msg = f"The home parent directory does not exist: {path}"
            raise UserHomeDirException(msg)

        if not path.is_dir():
            msg = f"The home parent directory is not a directory: {path}"
            raise UserHomeDirException(msg)

        return path

    def _get_config(self) -> tuple[Path, str] | tuple[None, None]:
        """
        Load user home directory from configuration file.
        Return
            (<dst>, <name>)     if both are valid strings and <dst>/<name> exists.
            (None, None)        otherwise
        """
        cfg = read_config(self.config_file).get("user_home_dir", {})
        dst, name = cfg.get("parent"), cfg.get("name")

        dst = Path(dst) if (dst and isinstance(dst, str)) else None
        name = name if (name and isinstance(name, str)) else None

        if dst and name and (dst / name).is_dir():
            return dst, name
        self._set_config(None, None)
        return None, None

    def _set_config(self, dst: Path | None, name: str | None) -> None:
        """
        Store the current home directory parent and name in the configuration.
        """
        config = read_config(self.config_file)

        if dst and name:
            config["user_home_dir"] = {"parent": str(dst), "name": name}
        else:
            config["user_home_dir"] = {}

        write_config(self.config_file, config)

    def create(self, into: Path | None, user_name: str | None = None) -> Path:
        """
        Create a new user home directory when none exists on disk.

        The operation fails if a canonical user home directory already exists, if the
        target path already exists on the filesystem, or if no destination and name
        can be resolved from the provided arguments or configured defaults.

        When successful, the directory is created and recorded as the new canonical
        user home directory.

        Returns the created user home directory path.
        """

        cfg_dst, cfg_name = self._get_config()
        cfg_home = cfg_dst / cfg_name if (cfg_dst and cfg_name) else None
        if cfg_home:
            msg = f"The home directory already exists: {cfg_home}"
            raise UserHomeDirException(msg)

        dst = self._is_user_dir(path=into) or self.default_dst
        name = user_name or self.default_name

        if dst is None or name is None:
            msg = (
                "Cannot create the home directory. Provide both an existing destination path "
                "and a home directory name explicitly, or configure defaults."
            )
            raise UserHomeDirException(msg)

        home = dst / name
        if home.exists():
            msg = f"The home directory path provided already exists: {home}"
            raise UserHomeDirException(msg)

        init_internal_dir(home, mode=self.mode)
        self._set_config(dst, name)
        return home

    def _safe_rename(self, cfg_home: Path, new_home: Path) -> Path:
        try:
            with temporarily_writable(cfg_home):
                os.rename(cfg_home, new_home)
        except PermissionError as err:
            raise IoPermissionError(
                f"Cannot move the home directory from {cfg_home} to {new_home}:\n{err}"
            ) from err
        except OSError as err:
            raise IoError(
                f"Cannot move the home directory from {cfg_home} to {new_home}:\n{err}"
            ) from err
        return new_home

    def move(self, into: Path | None) -> Path:
        """
        Relocate the canonical user home directory to a new existing parent directory.

        The current home must exist and be valid. The destination directory must already
        exist and be a directory. The move is rejected if the target path already exists,
        if the destination is the same as the current parent (no-op), or if the destination
        lies inside the current home directory. Permissions of user-owned directories are
        never modified; the move fails naturally if the filesystem denies it.
        """
        cfg_parent, cfg_name = self._get_config()
        if cfg_parent is None or cfg_name is None:
            raise UserHomeDirException(
                "The home directory does not exist yet or its configuration is corrupted: "
                "nothing to move"
            )
        cfg_home = cfg_parent / cfg_name

        dst = self._is_user_dir(path=into)
        if dst is None:
            raise UserHomeDirException("A destination directory must be provided.")

        if dst == cfg_parent:
            return cfg_home

        new_home = dst / cfg_name
        if new_home.exists():
            msg = f"The home directory target path already exists: {new_home}"
            raise UserHomeDirException(msg)

        if dst.is_relative_to(cfg_home):
            msg = f"Cannot move the home directory inside itself: {dst}"
            raise UserHomeDirException(msg)

        new_home = self._safe_rename(cfg_home, new_home)
        self._set_config(dst, cfg_name)
        return new_home

    def remove(self) -> None:
        """
        Remove the canonical user home directory from disk.

        The operation fails if no canonical home exists. When the directory is
        present, it is removed recursively and the configuration entry is cleared.
        """
        cfg_dst, cfg_name = self._get_config()
        cfg_home = cfg_dst / cfg_name if (cfg_dst and cfg_name) else None

        if cfg_home is None:
            msg = "The home directory does not exist: nothing to remove"
            raise UserHomeDirException(msg)

        remove_internal_tree(cfg_home, parent_scope=DirScope.EXTERNAL)
        self._set_config(None, None)

    def rename(self, name: str | None) -> Path:
        """
        Rename the canonical user home directory.

        The operation fails if no canonical home exists, if no new name is provided,
        or if the target path already exists. Only the directory name changes; the
        parent directory remains the same.
        """

        if not name:
            raise UserHomeDirException("Rename failed: a name should be passed")

        cfg_dst, cfg_name = self._get_config()
        if cfg_dst is None or cfg_name is None:
            raise UserHomeDirException(
                "The home directory does not exist or its configuration is corrupted: "
                "nothing to rename"
            )

        cfg_home = cfg_dst / cfg_name
        new_home = cfg_dst / name

        if new_home == cfg_home:
            return cfg_home

        if new_home.exists():
            msg = f"Rename failed: target path already exists: {new_home}"
            raise UserHomeDirException(msg)

        new_home = self._safe_rename(cfg_home, new_home)
        self._set_config(cfg_dst, name)
        return new_home

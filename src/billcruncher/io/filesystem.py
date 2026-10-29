"""
Create, remove, and modify managed directories.

This module defines the filesystem permission policy for internal directories
(via canonical READ/WRITE PathMode values) and provides helper utilities
for safely manipulating those directories, including temporary write access
and recursive removal.
"""

import os
from pathlib import Path
from contextlib import contextmanager
from typing import Generator
from enum import Enum

from .exceptions import IoError


class IoPermissionError(IoError):
    """Raised when the user does not have authorization to modify the filesystem."""


class DirScope(Enum):
    """
    Classification of directories as managed ('INTERNAL') or external
    to the managed boundary ('EXTERNAL').
    """

    INTERNAL = "internal"
    EXTERNAL = "external"


class PathMode(Enum):
    """
    Canonical permission modes for internal directories. Each value encodes the octal
    permission bits to apply.

    READ mode prevents accidental edits, critical in user-facing directories.
    Directory permissions apply only to the directory itself: existing files
    keep their own permission bits but cannot be deleted, renamed, or moved
    when the directory lacks write permission.
    """

    READ = 0o500
    WRITE = 0o700


def init_internal_dir(path: Path, *, mode: PathMode) -> Path:
    """
    Create an internally managed directory, applying the specified permission mode.
    Raises an IoError if path parent is not an existing directory or
    an IoPermissionError if parent permissions cannot be relaxed.
    """

    err_msg = "Internal directory cannot be created"

    parent = path.parent
    if not parent.exists():
        raise IoError(f"{err_msg}; path does not exist: {parent}")
    if not parent.is_dir():
        raise IoError(f"{err_msg}; path is not a directory: {parent}")

    with temporarily_writable(parent):
        try:
            path.mkdir(exist_ok=True)
        except PermissionError as err:
            msg = f"{err_msg}; path is not writable: {parent}"
            raise IoPermissionError(msg) from err

    os.chmod(path, mode=mode.value)

    return path.resolve()


def project_directories(relative: Path, *, into: Path, mode: PathMode) -> Path:
    """
    Project a relative directory path into an existing managed boundary.

    Creates any missing directory components of `relative` under `into`, applying
    the specified permission mode to each created directory.

    `relative` must consist only of literal directory names (no '.', '..', '~', or
    absolute paths). The boundary directory `into` must already exist.
    """

    if relative.is_absolute():
        msg = f"Projection path should be relative: {relative}"
        raise ValueError(msg)

    invalid = {".", "..", "~"}
    if not relative.parts or any(part in invalid for part in relative.parts):
        raise ValueError(f"Projection path must consist only of directory names: {relative}")

    if not into.is_dir(follow_symlinks=False):
        raise IoError(f"Cannot project directories into non-directory boundary: {into}")

    if len(relative.parts) > 1:
        parent = into / relative.parent
        if not parent.is_dir(follow_symlinks=False):
            project_directories(relative.parent, into=into, mode=mode)

    return init_internal_dir(into / relative, mode=mode)


def remove_internal_tree(path: Path) -> None:
    """
    Recursively remove an internally managed directory tree (not a symlink).

    The parent directory permissions are temporarily relaxed.
    """

    if not path.is_dir(follow_symlinks=False):
        return

    with temporarily_writable(path.parent):
        os.chmod(path, mode=PathMode.WRITE.value)
        for subpath in path.iterdir():
            if subpath.is_dir(follow_symlinks=False):
                remove_internal_tree(subpath)
                continue
            try:
                os.remove(subpath)
            except FileNotFoundError:
                continue
        path.rmdir()


@contextmanager
def temporarily_writable(path: Path) -> Generator[None]:
    """
    Temporarily set directory permissions to writable (0o700) and restore
    its original POSIX mode afterward.

    This helper operates purely at the filesystem level: it does not interpret
    or enforce canonical PathMode values. Symlinks are not followed.

    The caller must pass an existing directory (not a symlink) whose permissions
    govern the intended operation.
    """

    if not path.is_dir(follow_symlinks=False):
        raise IoError(f"temporarily_writable expects a directory, got: {path}")

    original_mode = path.stat().st_mode & 0o777
    try:
        os.chmod(path, mode=PathMode.WRITE.value)
    except PermissionError as err:
        err_msg = f"Cannot modify permissions for directory: {path}"
        raise IoPermissionError(err_msg) from err

    try:
        yield
    finally:
        if path.exists():
            err_msg = "Cannot restore directory permissions"
            try:
                os.chmod(path, original_mode)
            except PermissionError as err:
                raise IoPermissionError(f"{err_msg}: {path}") from err

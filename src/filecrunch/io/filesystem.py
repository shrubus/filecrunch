# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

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


class IoPathModeError(IoError):
    """Raised when an internal directory or file has a non-canonical mode."""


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


def get_canonical_mode(path: Path) -> PathMode:
    """
    Return path canonical PathMode, or raise IoPathModeError if mode is non-canonical
    """

    mode = path.lstat().st_mode & 0o777

    if mode not in PathMode:
        raise IoPathModeError(f"Internal directory/file path non-canonical mode: {path}")

    return PathMode(mode)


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

    err_msg_relax = "Cannot relax permissions"

    if not path.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg_relax}; extected a directory, but got: {path}")

    original_mode = path.stat().st_mode & 0o777
    try:
        os.chmod(path, mode=PathMode.WRITE.value)
    except PermissionError as err:
        raise IoPermissionError(f"{err_msg_relax} of directory {path}") from err

    try:
        yield
    finally:
        err_msg_restore = "Cannot restore directory permissions"
        try:
            os.chmod(path, original_mode)
        except PermissionError as err:
            raise IoPermissionError(f"{err_msg_restore}: {path}") from err
        except FileNotFoundError as err:
            raise IoError(f"{err_msg_restore}; path no longer exists: {path}") from err


def init_internal_dir(path: Path, *, mode: PathMode) -> Path:
    """
    Create an internally managed directory, applying the specified permission mode.

    If path already exists, return resolved path with passed mode.

    Raises an IoError if path parent is not an existing directory or
    an IoPermissionError if parent permissions cannot be relaxed.
    """

    err_msg = "Internal directory cannot be created"

    if path.exists(follow_symlinks=False):
        if path.is_symlink():
            raise IoError(f"{err_msg}; path is a symlink: {path}")
        if not path.is_dir(follow_symlinks=False):
            raise IoError(f"{err_msg}; path exists and is not a directory: {path}")
        os.chmod(path, mode=mode.value)
        return path.resolve()

    parent = path.parent
    if not parent.exists():
        raise IoError(f"{err_msg}; path parent does not exist: {parent}")
    if not parent.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg}; path parent is not a directory: {parent}")

    with temporarily_writable(parent):
        try:
            path.mkdir()
        except PermissionError as err:
            msg = f"{err_msg}; path is not writable: {parent}"
            raise IoPermissionError(msg) from err

    os.chmod(path, mode=mode.value)
    return path.resolve()


def project_directories(relative: Path, *, into: Path) -> Path:
    """
    Project a relative directory path into an existing managed boundary.

    Create any missing directory components of `relative` under `into`, applying
    `into`'s permission mode to each new or existing directory in the `relative` path.

    `relative` must consist only of literal directory names (no '.', '..', '~', or
    absolute paths). The boundary directory `into` must already exist.
    """

    err_msg = "Internal tree cannot be created"

    if relative.is_absolute():
        msg = f"{err_msg}; path to project should be relative: {relative}"
        raise IoError(msg)

    invalid = {".", "..", "~"}
    if not relative.parts or any(part in invalid for part in relative.parts):
        raise IoError(f"{err_msg}; path parts should not contain '.', '..', or '~': {relative}")

    if not into.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg}; cannot project directories into non-directory boundary: {into}")

    mode = get_canonical_mode(into)
    path = into
    for part in relative.parts:
        path = init_internal_dir(path / part, mode=mode)

    return path


def remove_internal_tree(path: Path) -> None:
    """
    Recursively remove an internally managed directory tree (not a symlink).

    The parent directory permissions are temporarily relaxed.
    """

    err_msg = "Internal directory cannot be removed"

    if path.is_symlink():
        raise IoError(f"{err_msg}; path is a symlink: {path}")
    if path.exists() and not path.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg}; path exists and is not a directory: {path}")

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


def move_internal_tree(src: Path, dst: Path) -> Path:
    """
    Move or rename an internally managed directory tree (not a symlink).

    Source parent directory permissions are temporarily relaxed, to allow the
    renaming operation. Destination path must not exist and its parent should
    exist and have the required permissions.

    The original mode is preserved on the destination.
    """

    err_msg = "Cannot move internal directory"

    if not src.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg}; {src} is not a directory")
    if dst.exists():
        raise IoError(f"{err_msg}; attempt to overwrite existing directory: {dst}")
    if not dst.parent.exists():
        raise IoError(f"{err_msg}; destination parent does not exist: {dst.parent}")
    if not dst.parent.is_dir(follow_symlinks=False):
        raise IoError(f"{err_msg}; destination parent is not a directory: {dst.parent}")

    try:
        moved = False
        with temporarily_writable(src.parent):
            original_mode = src.stat().st_mode & 0o777
            os.chmod(src, mode=PathMode.WRITE.value)
            try:
                os.rename(src, dst)
                moved = True
            finally:
                os.chmod(dst if moved else src, original_mode)

    except FileNotFoundError as err:
        raise IoError(f"{err_msg}; missing path: {src}") from err
    except PermissionError as err:
        raise IoPermissionError(f"{err_msg}; no permissions: {err}") from err
    except OSError as err:
        raise IoError(f"{err_msg};: {err}") from err

    return dst

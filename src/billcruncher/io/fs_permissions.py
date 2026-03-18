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

from .exceptions import FilesystemError


class FilesystemPermissionError(FilesystemError):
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
    Raises a FilesystemError if path parent is not an existing directory or a
    FilesystemPermissionError if parent permissions cannot be relaxed.
    """

    parent = path.parent
    if not parent.exists():
        raise FilesystemError(f"Parent directory '{parent}' does not exist.")
    if not parent.is_dir():
        raise FilesystemError(f"Parent '{parent}' is not a directory.")

    with temporarily_writable(parent):
        try:
            path.mkdir(exist_ok=True)
        except PermissionError as err:
            msg = f"Cannot create directory at {path.resolve()}. Parent directory is not writable."
            raise FilesystemPermissionError(msg) from err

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

    if not into.is_dir():
        raise FilesystemError(f"Cannot project directories into non-directory boundary: {into}")

    if len(relative.parts) > 1:
        parent = into / relative.parent
        if not parent.is_dir():
            project_directories(relative.parent, into=into, mode=mode)

    return init_internal_dir(into / relative, mode=mode)


def remove_internal_tree(path: Path, parent_scope: DirScope) -> None:
    """
    Recursively remove an internally managed directory tree with controlled
    permission relaxation.

    By default, only the target directory is made temporarily writable. When
    `parent_scope` is `DirScope.INTERNAL`, the parent directory is treated as
    part of the managed boundary and may also be made temporarily writable to
    allow full internal teardown.
    """

    if not path.is_dir():
        return

    permit_target = path if parent_scope is DirScope.EXTERNAL else path.parent
    with temporarily_writable(permit_target):
        for subpath in path.iterdir():
            if subpath.is_dir():
                remove_internal_tree(subpath, parent_scope)
                continue
            try:
                with temporarily_writable(path):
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
    or enforce canonical PathMode values. The caller must pass
    an existing directory whose permissions govern the intended operation.
    """

    if not path.is_dir():
        raise ValueError(f"temporarily_writable expects a directory, got: {path}")

    original_mode = path.stat().st_mode & 0o777
    try:
        os.chmod(path, PathMode.WRITE.value)
    except PermissionError as err:
        msg = f"Cannot modify permissions for directory: {path}"
        raise FilesystemPermissionError(msg) from err

    try:
        yield
    finally:
        if path.exists():
            try:
                os.chmod(path, original_mode)
            except PermissionError as err:
                msg = f"Cannot restore permissions for directory: {path}"
                raise FilesystemPermissionError(msg) from err

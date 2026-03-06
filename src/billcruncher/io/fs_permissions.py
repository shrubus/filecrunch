"""
Create, remove, and modify BillCruncher-managed directories.

This module defines the filesystem permission policy for internal
BillCruncher directories (via canonical READ/WRITE PathMode values) and
provides helper utilities for safely manipulating those directories,
including temporary write access and recursive removal.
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
    Classification of directories as BillCruncher-managed ('INTERNAL')
    or external to the managed boundary ('EXTERNAL').
    """

    INTERNAL = "internal"
    EXTERNAL = "external"


class PathMode(Enum):
    """
    Cannonical permission modes for internal directories. Each value encodes the octal
    permission bits to apply.

    READ mode prevents accidental edits, critical in user-facing directories.
    Directory permissions apply only to the directory itself: existing files
    keep their own permission bits but cannot be deleted, renamed, or moved
    when the directory lacks write permission.
    """

    READ = 0o500
    WRITE = 0o700


def initialize_dir(path: Path, mode: PathMode = PathMode.READ) -> Path:
    """
    Create the target directory if missing and apply the given permission mode.

    Missing parent directories are created recursively using a safe default
    permission mode (PathMode.READ). Only the target directory receives the
    requested `mode`, which itself defaults to PathMode.READ.
    """

    parent = path.parent

    if not parent.is_dir():
        initialize_dir(parent, PathMode.READ)

    with temporarily_writable(parent):
        try:
            path.mkdir(parents=True, exist_ok=True)
        except PermissionError as err:
            msg = (
                f"Cannot create directory at {path.absolute()}. "
                f"Parent directory '{parent.absolute()}' is not writable."
            )
            raise FilesystemPermissionError(msg) from err

    os.chmod(path, mode=mode.value)

    return path


def remove_io_tree(path: Path, parent_scope: DirScope = DirScope.EXTERNAL) -> None:
    """
    Recursively remove a managed directory tree with controlled permission
    relaxation.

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
                remove_io_tree(subpath, parent_scope)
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
    or enforce BillCruncher's canonical PathMode values. The caller must pass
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

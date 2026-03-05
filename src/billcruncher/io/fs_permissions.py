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


def remove_io_tree(path: Path) -> None:
    """
    Recursively remove a BillCruncher-managed directory tree. Each directory is
    made temporarily writable while its contents are removed, and its original
    POSIX mode is restored afterward.
    """

    if not path.is_dir():
        return

    with temporarily_writable(path):
        for subpath in path.iterdir():
            if subpath.is_dir():
                remove_io_tree(subpath)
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

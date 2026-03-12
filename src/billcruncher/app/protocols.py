"""
Generic protocol definitions for app-level extension points.

These protocols describe the interfaces that domain layers must implement
to integrate with the app's projection and orchestration pipelines.
"""

from pathlib import Path
from typing import Protocol, TypeVar

from billcruncher.io import PathMode

T_contra = TypeVar("T_contra", contravariant=True)


class ProjectFile(Protocol[T_contra]):  # pylint: disable=too-few-public-methods
    """
    Projection policy for materializing a canonical file into the user home directory.

    A `ProjectFile` implementation takes a source file and its domain record,
    and produces a deterministic, idempotent projection under `home_root`
    without mutating canonical storage.

    Parameters
    ----------
    file_path : Path
        Canonical source file.
    home_root : Path
        Root of the user-facing workspace.
    record : T
        Domain-specific data for the file.
    mode : PathMode
        Filesystem permission mode for creating directories or writing files.

    Returns
    -------
    Path
        Path to the projected file inside the user home directory.
    """

    def __call__(
        self,
        *,
        file_path: Path,
        home_root: Path,
        record: T_contra,
        mode: PathMode,
    ) -> Path: ...

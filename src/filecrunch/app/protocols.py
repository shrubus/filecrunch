# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Generic protocol definitions for app-level extension points.

These protocols describe the interfaces that domain layers must implement
to integrate with the app's projection and orchestration pipelines.
"""

from pathlib import Path
from typing import Protocol

from pydantic import BaseModel


class ProjectFile[DataModel: BaseModel](Protocol):  # pylint: disable=too-few-public-methods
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
        record: DataModel,
    ) -> Path: ...

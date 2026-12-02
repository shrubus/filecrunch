# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Application-level orchestration for FileCrunch.

This package contains the high-level pipelines and flows that coordinate
the ingestion of files into the canonical state store and the construction
of user-facing workspaces.

Public (internal) API:
    process_files(...)
        Run the ingestion pipeline: parse files, classify, and store results
        under the state root.

    build_home_dir(...)
        Build or refresh a user-visible workspace by projecting the canonical
        state into a structured output directory.

These functions are intended for use by the CLI and other application
entry points.
"""

from .ingest_pipeline import process_files
from .home_projection import build_home_dir

__all__ = [
    "process_files",
    "build_home_dir",
]

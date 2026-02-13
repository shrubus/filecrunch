"""
Application-level orchestration for BillCruncher.

This package contains the high-level pipelines and flows that coordinate
the ingestion of bills into the canonical state store and the construction
of user-facing workspaces.

Public (internal) API:
    process_bills(...)
        Run the ingestion pipeline: parse PDFs, classify, and store results
        under the state root.

    build_user_workspace(...)
        Build or refresh a user-visible workspace by projecting the canonical
        state into a structured output directory.

These functions are intended for use by the CLI and other application
entry points.
"""

from .ingestion_pipeline import process_bills
from .user_home_pipeline import build_user_home_dir

__all__ = [
    "process_bills",
    "build_user_home_dir",
]

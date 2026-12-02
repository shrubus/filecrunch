# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Command-line interface for file processing.

This module defines the `file` command group and its subcommands, providing
CLI access to file ingestion operations.
"""

import argparse
from pathlib import Path

from pydantic import BaseModel

from filecrunch.app.runtime import AppContext
from filecrunch.app.ingest_pipeline import process_files

from ..common import make_progress_bar, SubParsersAction


def process_directory[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Parse and ingest files from the given source directories."""

    for src in args.sources:
        process_files(
            src=Path(src),
            file_ext=ctx.file_ext,
            file_repo=ctx.file_repo,
            data_repo=ctx.data_repo,
            parser_registry=ctx.parser_registry,
            reparse=args.reparse,
            on_progress=make_progress_bar,
        )


def register(commands: SubParsersAction) -> None:
    """Register the `file` command group and its subcommands."""

    file = commands.add_parser("file", help="")
    verbs = file.add_subparsers(dest="verb", required=True, metavar="command")

    process = verbs.add_parser("process", help="Low-level ingestion entry point (testing)")
    process.add_argument("--reparse", action="store_true", help="Reparse")
    process.add_argument("sources", nargs="*", help="Files source directory")
    process.set_defaults(func=process_directory)

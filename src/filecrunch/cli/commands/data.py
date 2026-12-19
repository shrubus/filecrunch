# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Command-line interface for exporting stored data.

This module defines the `data` command group and its adapters.
"""

import argparse
import csv
from pathlib import Path

from pydantic import BaseModel

from filecrunch.app.runtime import AppContext
from filecrunch.io import load_data_sample

from ..common import SubParsersAction


def _export_to_csv[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Export all records fields to CSV."""

    fields = list(ctx.data_repo.model_cls.model_fields)
    rows = [record.model_dump(mode="python") for record in ctx.data_repo.records()]

    with args.to_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Exported {len(rows)} rows to {args.to_csv}")


def export_data[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Select exporting format"""
    if args.to_csv is not None:
        _export_to_csv(ctx, args)


def extract_sample_data[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Copy bundled sample documents into a new directory under the given parent."""

    target = load_data_sample(
        pkg=ctx.data_sample_pkg, parent=args.into, domain_name=ctx.domain_name
    )
    print(f"Extracted sample data to {target}")


def register(commands: SubParsersAction) -> None:
    """Register the `data` command group and its subcommands."""

    data = commands.add_parser("data", help="Inspect and export stored data")
    verbs = data.add_subparsers(dest="verb", required=True, metavar="command")

    export = verbs.add_parser("export", help="Export stored data")
    export_excl_group = export.add_mutually_exclusive_group(required=True)
    export_excl_group.add_argument(
        "--to-csv",
        type=Path,
        metavar="PATH",
        help="Write the stored records to a CSV file",
    )
    export.set_defaults(func=export_data)

    sample = verbs.add_parser("sample", help="Extract bundled sample documents")
    sample.add_argument(
        "--into",
        type=Path,
        required=True,
        metavar="SRC",
        help="Destination parent directory for the extracted sample data",
    )
    sample.set_defaults(func=extract_sample_data)

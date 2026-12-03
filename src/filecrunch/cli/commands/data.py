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

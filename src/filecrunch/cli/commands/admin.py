# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Command-line interface for FileCrunch system administration.

This module defines the `admin` command group and its subcommands, providing
CLI access to internal app path reset, removal, and inspection operations.
"""

import argparse

from pydantic import BaseModel

from filecrunch.app.runtime import AppContext

from ..common import SubParsersAction


def reset_app_paths[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Reset a selected internal app path."""

    if args.data:
        ctx.app_paths.reset_data(force=args.force)
        print("Successfully deleted internal data directory")

    if args.log:
        ctx.app_paths.reset_log()
        print("Successfully deleted the log file")

    if args.config:
        ctx.app_paths.reset_config()
        print("Successfully deleted the configuration file")


def remove_app_paths[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Remove internal data, config, and state directories."""
    ctx.app_paths.remove(force=args.force)
    print("Successfully removed data, config and state internal directories")


def show_app_paths[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Show internal app paths."""

    paths = {
        "data": ctx.app_paths.data,
        "log": ctx.app_paths.log,
        "config": ctx.app_paths.config,
    }

    if args.path == "all":
        print("Application paths")
        for name, path in paths.items():
            print(f"{name}: {path}")
        return

    print(paths[args.path])


def register(commands: SubParsersAction) -> None:
    """Register the `admin` command group and its subcommands."""

    admin = commands.add_parser("admin", help="Administrative tools: use carefully")
    verbs = admin.add_subparsers(dest="verb", required=True, metavar="command")

    danger_data = "DANGER: deletes internal data, including databases and repositories."
    danger_log = "DANGER: deletes the runtime log file."
    danger_config = "DANGER: deletes the configuration file."

    reset = verbs.add_parser("reset", help="DANGER: resets selected internal app paths")
    reset_excl_group = reset.add_mutually_exclusive_group(required=True)
    reset_excl_group.add_argument("--data", action="store_true", help=danger_data)
    reset_excl_group.add_argument("--log", action="store_true", help=danger_log)
    reset_excl_group.add_argument("--config", action="store_true", help=danger_config)
    reset.add_argument("--force", action="store_true", help="Skip confirmation prompt")
    reset.set_defaults(func=reset_app_paths)

    danger_remove = "DANGER: removes internal data, config, and state directories"

    remove = verbs.add_parser("remove", help=danger_remove)
    remove.add_argument("--force", action="store_true", help="Skip confirmation prompt")
    remove.set_defaults(func=remove_app_paths)

    show = verbs.add_parser("show", help="Inspect internal app paths")
    path_help = "Show a specific path from the internal app layout"
    path_choices = ["all", "data", "log", "config"]
    show.add_argument("--path", choices=path_choices, required=True, help=path_help)
    show.set_defaults(func=show_app_paths)

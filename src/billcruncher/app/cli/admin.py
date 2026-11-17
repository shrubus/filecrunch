"""
Command-line interface for BillCruncher system administration.

This module defines the `admin` command group and its subcommands, providing
CLI access to state-root reset operations.
"""

import sys
import argparse
import logging

from dataclasses import fields
from pprint import pprint
from functools import wraps

from pydantic import BaseModel

from billcruncher.io.services import StateRootError
from billcruncher.io.services.state_root import StateRootPaths

from ..runtime import AppContext
from .common import DomainType, CliAction

logger = logging.getLogger(__name__)


def state_root_exception_handler[T: BaseModel](admin_action: CliAction[T]) -> CliAction[T]:
    """
    Decorator that handles domain-level exceptions for state-root operations.

    Domain errors are converted into user-facing messages, while unexpected failures
    just terminate the process.
    """

    @wraps(admin_action)
    def inner(ctx: AppContext[T], args: argparse.Namespace) -> None:

        try:
            admin_action(ctx, args)
        except StateRootError as err:
            logger.error(err)
            print(err, file=sys.stderr)
        except Exception as exc:
            logger.error(exc)
            raise SystemExit(str(exc)) from exc

    return inner


@state_root_exception_handler
def reset_state_root[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Reset internal state-root directories, partially or fully."""

    state_root = ctx.state_root
    if args.data:
        state_root.reset_data(force=args.force)
        print("Successfully deleted data repositories from internal state")
        return
    if args.all:
        state_root.reset(force=args.force)
        print("Successfully reset internal state")
        return


@state_root_exception_handler
def remove_state_root[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Remove the internal state-root directory."""
    state_root = ctx.state_root
    state_root.remove(force=args.force)
    print("Successfully removed the internal state")


@state_root_exception_handler
def show_state_root_paths[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Show paths to the internal state-root directory and subdirectories."""
    paths = ctx.state_root.get_paths()
    if args.path == "all":
        pprint(paths)
    else:
        sys.stdout.write(f"{getattr(paths, args.path)}\n")


def register(domains: DomainType) -> None:
    """Register the `admin` command group and its subcommands."""

    admin = domains.add_parser("admin", help="Administrative tools: use carefully")
    verbs = admin.add_subparsers(dest="verb", required=True, metavar="command")

    msg_danger = "DANGER: deletes all data internal repositories."

    reset_msg = "Reset internal state."
    reset = verbs.add_parser("reset", help=f"{reset_msg}, partially or totally")
    reset_excl_group = reset.add_mutually_exclusive_group(required=True)
    reset_excl_group.add_argument("--data", action="store_true", help=msg_danger)
    reset_excl_group.add_argument("--all", action="store_true", help=f"{reset_msg} {msg_danger}")
    reset.add_argument("--force", action="store_true", help=f"Skip prompt. {msg_danger}")
    reset.set_defaults(func=reset_state_root)

    remove_msg = "Remove the internal state directory"
    remove = verbs.add_parser("remove", help=remove_msg)
    remove.add_argument("--force", action="store_true", help=f"Skip prompt. {msg_danger}")
    remove.set_defaults(func=remove_state_root)

    show = verbs.add_parser("show", help="Inspect internal state and configuration")
    path_choices = ["all"] + [f.name for f in fields(StateRootPaths)]
    path_help = "Show a specific path from the internal state-root layout"
    show.add_argument("--path", choices=path_choices, required=True, help=path_help)
    show.set_defaults(func=show_state_root_paths)

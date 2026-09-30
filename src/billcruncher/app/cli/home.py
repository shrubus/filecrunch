"""
Command-line interface for managing the BillCruncher user home directory.

This module defines the `home` command group and its subcommands, providing
CLI access to creation, removal, relocation, renaming, inspection, and
updating of the user-facing BillCruncher home directory.

Structural and configuration operations are delegated to `UserHomeService`.
Content population and synchronization are handled by the home projection
pipeline, which materializes bill data from the application state into the
canonical workspace layout.
"""

import sys
import argparse
import logging

from pathlib import Path
from functools import wraps

from billcruncher.io.services import UserHomeDirException
from billcruncher.domain.bills import project_bill_file

from ..home_projection import build_home_dir
from .common import make_progress_bar, DomainType, BillCruncherAction

logger = logging.getLogger(__name__)


def exception_handler(home_action: BillCruncherAction) -> BillCruncherAction:
    """
    Decorator that handles domain-level exceptions for user-home CLI commands.

    Domain errors are converted into user-facing messages, while
    unexpected failures terminate the process.
    """

    @wraps(home_action)
    def inner(args: argparse.Namespace) -> None:

        try:
            home_action(args)
        except UserHomeDirException as exc:
            print(exc, file=sys.stderr)
        except Exception as exc:
            logger.error(exc)
            raise SystemExit(str(exc)) from exc

    return inner


@exception_handler
def create_home(args: argparse.Namespace) -> None:
    """Create the user home directory."""

    home_path = args.home_service.create(args.into, args.name)
    print(f"Successfully created home directory: {home_path}")


@exception_handler
def remove_home(args: argparse.Namespace) -> None:
    """Remove the user home directory."""

    args.home_service.remove()
    print("Successfully removed home directory")


@exception_handler
def rename_home(args: argparse.Namespace) -> None:
    """Rename the user home directory."""

    default = args.home_service.default_name if args.default else None
    home_path = args.home_service.rename(name=args.name or default)
    print(f"Successfully renamed the home directory: {home_path}")


@exception_handler
def move_home(args: argparse.Namespace) -> None:
    """Move the user home directory to a new parent directory."""

    default = args.home_service.default_dst if args.to_default else None
    home_path = args.home_service.move(into=args.into or default)
    print(f"Successfully moved the home directory: {home_path}")


@exception_handler
def update_home(args: argparse.Namespace) -> None:
    """Rebuild the contents of the home directory."""
    build_home_dir(
        home_service=args.home_service,
        file_repo=args.file_repo,
        data_repo=args.data_repo,
        model_cls=args.model_cls,
        project_file=project_bill_file,
        on_progress=make_progress_bar,
    )


@exception_handler
def show_home(args: argparse.Namespace) -> None:
    """Show the path of the user home directory."""

    home_path = args.home_service.get_path()
    sys.stdout.write(f"{home_path}\n")


def register(domains: DomainType) -> None:
    """Register the `home` command group and its subcommands."""

    home = domains.add_parser("home", help="Manage the home directory")
    verbs = home.add_subparsers(dest="verb", required=True, metavar="command")

    create = verbs.add_parser("create", help="Create the home directory")
    create.add_argument("--into", type=Path, help="Parent directory (must exist)")
    create.add_argument("--name", help="New name")
    create.set_defaults(func=create_home)

    remove = verbs.add_parser("remove", help="Remove the home directory")
    remove.set_defaults(func=remove_home)

    rename = verbs.add_parser("rename", help="Rename the home directory")
    rename_excl_group = rename.add_mutually_exclusive_group(required=True)
    rename_excl_group.add_argument("--default", action="store_true")
    rename_excl_group.add_argument("name", nargs="?", help="New name")
    rename.set_defaults(func=rename_home)

    move = verbs.add_parser("move", help="Move the home directory")
    move_excl_group = move.add_mutually_exclusive_group(required=True)
    move_excl_group.add_argument("--to-default", action="store_true")
    move_excl_group.add_argument("--into", type=Path, help="Destination directory")
    move.set_defaults(func=move_home)

    update = verbs.add_parser("update", help="Rebuild the home directory contents")
    update.set_defaults(func=update_home)

    show = verbs.add_parser("show", help="Show the home directory path")
    show.set_defaults(func=show_home)

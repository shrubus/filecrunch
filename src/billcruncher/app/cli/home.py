"""
Command-line interface for managing the BillCruncher user home directory.

This module defines the `home` command group and its subcommands, providing
CLI access to creation, removal, relocation, renaming, inspection, and
updating of the user-facing BillCruncher home directory.

Structural and configuration operations are delegated to `UserHomeService`.
Content population and synchronization are handled by the home projection
pipeline (`build_user_home_dir`), which materializes bill data from the
application state into the canonical workspace layout.
"""

import sys
import argparse
import logging

from pathlib import Path
from functools import wraps
from typing import Callable, Any

from billcruncher.io import UserHomeService, UserHomeDirException
from billcruncher.io import JsonBillRepo, PdfBillRepo
from billcruncher.io import StateRootPaths

from ..home_projection import build_user_home_dir
from .state import resolve_cli_state_root_paths
from .common import make_progress_bar


logger = logging.getLogger(__name__)


def init_user_home_service(
    home_action: Callable[..., Any],
) -> Callable[[argparse.Namespace], None]:
    """
    Decorator that prepares the execution environment for a user-home CLI command.

    The decorator resolves the application's state-root paths, constructs a
    `UserHomeService` with the configured defaults, and invokes the wrapped
    command handler with the initialized service and state paths. Any domain
    errors raised during execution are converted into user-facing termination
    messages.
    """

    @wraps(home_action)
    def inner(args: argparse.Namespace) -> None:

        state_paths = resolve_cli_state_root_paths()
        home_service = UserHomeService(
            config_file=state_paths.config_file,
            default_dst=Path.home(),
            default_name="billcrunched",
        )

        try:
            home_action(args=args, home_service=home_service, state_paths=state_paths)
        except UserHomeDirException as exc:
            print(exc, file=sys.stderr)
        except Exception as exc:
            logger.error(exc)
            raise SystemExit(str(exc)) from exc

    return inner


@init_user_home_service
def create_home(
    args: argparse.Namespace, home_service: UserHomeService, **_: Any
) -> None:
    """Create the user home directory."""

    home_path = home_service.create(args.into, args.name)
    print(f"Successfully created home directory: {home_path}")


@init_user_home_service
def remove_home(home_service: UserHomeService, **_: Any) -> None:
    """Remove the user home directory."""

    home_service.remove()
    print("Successfully removed home directory")


@init_user_home_service
def rename_home(
    args: argparse.Namespace, home_service: UserHomeService, **_: Any
) -> None:
    """Rename the user home directory."""

    default = home_service.default_name if args.default else None
    home_path = home_service.rename(name=args.name or default)
    print(f"Successfully renamed the home directory: {home_path}")


@init_user_home_service
def move_home(
    args: argparse.Namespace, home_service: UserHomeService, **_: Any
) -> None:
    """Move the user home directory to a new parent directory."""

    default = home_service.default_dst if args.to_default else None
    home_path = home_service.move(into=args.into or default)
    print(f"Successfully moved the home directory: {home_path}")


@init_user_home_service
def update_home(
    home_service: UserHomeService, state_paths: StateRootPaths, **_: Any
) -> None:
    """Rebuild the contents of the home directory."""

    build_user_home_dir(
        db_repo=JsonBillRepo(state_root=state_paths.root),
        pdf_repo=PdfBillRepo(state_root=state_paths.root),
        home_root=home_service.get_path(),
        on_progress=make_progress_bar,
    )


@init_user_home_service
def show_home(home_service: UserHomeService, **_: Any) -> None:
    """Show the path of the user home directory."""

    home_path = home_service.get_path()
    sys.stdout.write(f"{home_path}\n")


def register(domains: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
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

"""BillCruncher CLI for batch bill processing and generation of user home directory."""

from pathlib import Path
import argparse
from typing import Callable
import logging

from tqdm import tqdm

from billcruncher.logging import setup_logging
from billcruncher.io.db import PdfBillRepo, JsonBillRepo
from billcruncher.io import UserHomeDir, FilesystemError, UserHomeDirException
from billcruncher.core import BaseFields

from .state import resolve_cli_state_root_paths, reset_cli_state_root
from ..ingestion_pipeline import process_bills
from ..user_home_pipeline import build_user_home_dir

logger = logging.getLogger(__name__)


def validate_src_dir(arg: str) -> Path:
    """Ensure that the argument is an existing source directory."""
    path = Path(arg)
    if not path.is_dir():
        raise argparse.ArgumentTypeError("source directory does not exist")
    return path


def print_start_message() -> None:
    """Print header of the processing operation being started."""
    n_char = 30
    print("\nBillCruncher" f"\n{'='*n_char}\n")


def print_end_message(src: Path, dst: Path, reparse: bool) -> None:
    """Print run summary"""
    n_char = 30
    print(
        f"\nSource:     {src}\n"
        f"Reparse:    {'yes' if reparse else 'no'}\n"
        f"User directory:  {dst}\n\n"
        "Done\n"
        f"{'='*n_char}\n"
    )


def make_progress_bar(total: int) -> Callable[[int], None]:
    """Return a tqdm-based progress callback that updates the bar to the given current index."""
    bar_format = "  {l_bar}{bar}| {n_fmt}/{total_fmt} [{remaining}]"
    tqdm_bar = tqdm(total=total, bar_format=bar_format, ncols=80)

    def progress_bar(current: int) -> None:
        tqdm_bar.n = current
        tqdm_bar.refresh()

    return progress_bar


def read_cli_command() -> argparse.ArgumentParser:
    """Parse and validate CLI arguments for the bill processing tool."""

    help_ = {
        "description": (
            "Process utility bills in batch and build a clean, human-readable "
            "workspace containing the organized bills."
        ),
        "src": "Source directory containing the bills to process",
        "dst": "Specify user directory containing processed and organized bills (optional)",
        "workspace": (
            "Select the workspace layout. Two layouts are supported:\n"
            "   nested: <src>/crunched/ (default)\n"
            "   flat: <src>_crunched/\n"
            "If omitted, the default layout is 'nested'."
        ),
        "reparse": (
            "Reparse all bills in the source directory, ignoring any cached results. "
            "Use this after fixing a parsing bug or changing the parsing logic. "
            "Warning: this may take a long time."
        ),
        "debug": "Enable debug-level logging. Use for troubleshooting or development.",
        "reset": (
            "Delete internal state (e.g. pdf repository and database), then exit. "
            "WARNING: this may cause data loss."
        ),
    }

    argsparser = argparse.ArgumentParser(description=help_["description"])
    argsparser.add_argument("src", nargs="?", type=validate_src_dir, help=help_["src"])
    argsparser.add_argument("dst", nargs="?", help=help_["dst"])
    argsparser.add_argument("--reparse", action="store_true", help=help_["reparse"])
    argsparser.add_argument("--debug", action="store_true", help=help_["debug"])
    argsparser.add_argument("--reset", action="store_true", help=help_["reset"])
    argsparser.add_argument("--remove-home", action="store_true", help=help_["reset"])
    argsparser.add_argument("config", nargs="?")

    return argsparser


def main() -> None:
    """Main CLI entry point for batch bill processing."""

    argsparser = read_cli_command()
    args = argsparser.parse_args()

    try:
        state_paths = resolve_cli_state_root_paths()
    except FileExistsError as err:
        argsparser.error(str(err))

    setup_logging(
        log_dir=state_paths.logs, filename="billcruncher.log", debug=args.debug
    )

    user_home_dir = UserHomeDir(
        config_file=state_paths.config_file,
        dst=Path.home(),
        name="billcrunched",
    )

    if args.config:
        print(state_paths.config_file.read_text(encoding="utf-8"))
        return

    if args.reset:
        reset_cli_state_root(state_root=state_paths.root)
        return

    if args.remove_home:
        user_home_dir.remove()
        return

    if args.src is None:
        argsparser.error("src is required unless --reset is used")

    print_start_message()

    print("Processing bills...")
    process_bills(
        src=args.src,
        state_root=state_paths.root,
        reparse=args.reparse,
        on_progress=make_progress_bar,
    )

    print("\nBuilding user directory...")

    try:
        home = user_home_dir.create(args.dst)
    except UserHomeDirException as exc:
        logger.error("Cannot create user home directory: %s", exc)
        argsparser.error(str(exc))

    try:
        db_repo: JsonBillRepo[BaseFields] = JsonBillRepo(state_root=state_paths.root)
        pdf_repo = PdfBillRepo(state_root=state_paths.root)
    except FilesystemError as err:
        logger.error("Cannot initialize/access repository: %s", err)
        argsparser.error(str(err))

    try:
        dst = build_user_home_dir(
            db_repo=db_repo,
            pdf_repo=pdf_repo,
            dst=home,
            on_progress=make_progress_bar,
        )
    except FilesystemError as err:
        logger.error("Cannot build user home directory: %s", err)
        argsparser.error(str(err))
    except UserHomeDirException as exc:
        logger.error("Cannot build user home directory: %s", exc)
        argsparser.error(str(exc))

    print_end_message(src=args.src, dst=dst, reparse=args.reparse)


if __name__ == "__main__":
    main()

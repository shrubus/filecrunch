"""
Command-line interface for file processing

This module defines the `file` command group and its subcommands, providing
CLI access to file ingestion operations.
"""

import argparse
import logging

from pathlib import Path
from functools import wraps

from billcruncher.core import gen_id
from billcruncher.parse import parse_file
from ..ingest_pipeline import process_files
from .common import make_progress_bar, DomainType, BillCruncherAction

logger = logging.getLogger(__name__)


def ingestion_exception_handler(file_action: BillCruncherAction) -> BillCruncherAction:
    """
    Decorator that handles domain-level exceptions for user-home CLI commands.

    Domain errors are converted into user-facing messages, while
    unexpected failures terminate the process.
    """

    @wraps(file_action)
    def inner(args: argparse.Namespace) -> None:

        try:
            file_action(args)
        except Exception as exc:
            logger.error(exc)
            raise SystemExit(str(exc)) from exc

    return inner


@ingestion_exception_handler
def process_directory(args: argparse.Namespace) -> None:
    """Create the user home directory."""

    for src in args.sources:
        process_files(
            src=Path(src),
            file_ext=args.file_ext,
            file_repo=args.file_repo,
            data_repo=args.data_repo,
            model_cls=args.model_cls,
            build_id=gen_id,
            parse_file=parse_file,
            parser_registry=args.parser_registry,
            reparse=args.reparse,
            on_progress=make_progress_bar,
        )


def register(domains: DomainType) -> None:
    """Register the `file` command group and its subcommands."""

    file = domains.add_parser("file", help="")
    verbs = file.add_subparsers(dest="verb", required=True, metavar="command")

    process = verbs.add_parser("process", help="Low-level ingestion entry point (testing)")
    process.add_argument("--reparse", action="store_true", help="Reparse")
    process.add_argument("sources", nargs="*", help="Files source directory")
    process.set_defaults(func=process_directory)

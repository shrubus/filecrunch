"""
Command-line interface for file processing.

This module defines the `file` command group and its subcommands, providing
CLI access to file ingestion operations.
"""

import argparse
import logging

from pathlib import Path
from functools import wraps

from pydantic import BaseModel

from billcruncher.core import gen_id
from billcruncher.parse import parse_file

from ..runtime import AppContext
from ..ingest_pipeline import process_files
from .common import make_progress_bar, DomainType, CliAction

logger = logging.getLogger(__name__)


def ingestion_exception_handler[T: BaseModel](file_action: CliAction[T]) -> CliAction[T]:
    """
    Decorator that handles domain-level exceptions for file ingestion commands.

    Domain errors are converted into user-facing messages, while
    unexpected failures terminate the process.
    """

    @wraps(file_action)
    def inner(ctx: AppContext[T], args: argparse.Namespace) -> None:

        try:
            file_action(ctx, args)
        except Exception as exc:
            logger.error(exc)
            raise SystemExit(str(exc)) from exc

    return inner


@ingestion_exception_handler
def process_directory[T: BaseModel](ctx: AppContext[T], args: argparse.Namespace) -> None:
    """Parse and ingest files from the given source directories."""

    for src in args.sources:
        process_files(
            src=Path(src),
            file_ext=ctx.file_ext,
            file_repo=ctx.file_repo,
            data_repo=ctx.data_repo,
            build_id=gen_id,
            parse_file=parse_file,
            parser_registry=ctx.parser_registry,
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

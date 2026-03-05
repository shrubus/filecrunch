"""
Command-line entry point for the BillCruncher application.

This module builds the top-level argument parser, registers all command
groups, and dispatches parsed commands to their handlers. It provides the
CLI routing layer only; domain logic is implemented in the underlying
services and pipelines.
"""

import logging
import argparse
from importlib.metadata import version
from billcruncher.logging import setup_logging

from .state import resolve_cli_state_root_paths
from . import home

logger = logging.getLogger(__name__)


def build_cli_argparser() -> argparse.ArgumentParser:
    """Construct the top-level CLI parser and register all command groups."""

    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "-v", "--version", action="version", version=version("billcruncher")
    )
    argparser.add_argument("--debug", action="store_true", help="Debug mode")
    domains = argparser.add_subparsers(dest="domain", required=True, metavar="")

    home.register(domains)

    return argparser


def main() -> None:
    """Parse command-line arguments and dispatch the selected command."""

    cli_argparser = build_cli_argparser()
    args = cli_argparser.parse_args()

    try:
        state_paths = resolve_cli_state_root_paths()
    except FileExistsError as err:
        cli_argparser.error(str(err))

    setup_logging(log_dir=state_paths.logs, file="billcruncher.log", debug=args.debug)

    try:
        args.func(args)  # dispatch
    except Exception as exc:  # pylint: disable=broad-except
        logger.error(exc)
        cli_argparser.error(str(exc))

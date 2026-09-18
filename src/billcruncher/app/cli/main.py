"""
Command-line entry point for the BillCruncher application.

This module builds the top-level argument parser, registers all command
groups, and dispatches parsed commands to their handlers. It provides the
CLI routing layer only; domain logic is implemented in the underlying
services and pipelines.
"""

import logging
from pathlib import Path

import argparse
from importlib.metadata import version

from billcruncher.logging import setup_logging
from billcruncher.io import PathMode
from billcruncher.io.storage import PdfFileRepo, JsonDataRepo
from billcruncher.parse import load_layouts
from billcruncher.domain.bills import layouts
from billcruncher.domain.bills.models import InvoiceModel

from ..runtime import (
    RuntimeConfig,
    EnvConfig,
    StorageConfig,
    build_state_root_service,
    build_user_home_service,
    build_repository_service,
)

from .state import resolve_state_root
from . import admin, file, home

logger = logging.getLogger(__name__)


def build_cli_argparser() -> argparse.ArgumentParser:
    """Construct the top-level CLI parser and register all command groups."""

    argparser = argparse.ArgumentParser()
    argparser.add_argument("-v", "--version", action="version", version=version("billcruncher"))
    argparser.add_argument("--debug", action="store_true", help="Debug mode")
    domains = argparser.add_subparsers(dest="domain", required=True, metavar="COMMAND")

    admin.register(domains)
    home.register(domains)
    file.register(domains)

    return argparser


def build_runtime_config(state_root_name: str) -> RuntimeConfig[InvoiceModel]:
    """TODO"""
    return RuntimeConfig(
        env=EnvConfig(
            state_root_path=resolve_state_root(name=state_root_name),
            user_home_path=Path.home(),
            user_home_name="billcrunched",
            mode=PathMode.READ,
        ),
        storage=StorageConfig(
            model_cls=InvoiceModel,
            file_repo_cls=PdfFileRepo,
            data_repo_cls=JsonDataRepo[InvoiceModel],
        ),
    )


def main() -> None:
    """Parse command-line arguments and dispatch the selected command."""

    cli_argparser = build_cli_argparser()
    args = cli_argparser.parse_args()

    rc = build_runtime_config(state_root_name="billcruncher")

    args.state_root = build_state_root_service(rc.env)
    setup_logging(
        log_dir=args.state_root.get_paths().logs, file="billcruncher.log", debug=args.debug
    )

    args.home_service = build_user_home_service(rc.env, args.state_root)
    args.repo_service = build_repository_service(rc.storage, args.state_root)
    args.parser_registry = load_layouts(layouts)

    try:
        args.func(args)  # dispatch
    except Exception as exc:  # pylint: disable=broad-except
        logger.error(exc)
        cli_argparser.error(str(exc))

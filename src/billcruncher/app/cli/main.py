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

from pydantic import BaseModel

from billcruncher.logging import setup_logging
from billcruncher.io import PathMode
from billcruncher.io.storage import FileRepo, DataRepo, setup_database
from billcruncher.parse import load_layouts
from billcruncher.domain.bills import layouts
from billcruncher.domain.bills.models import InvoiceModel, InvoiceTable

from ..runtime import (
    RuntimeConfig,
    EnvConfig,
    build_state_root_service,
    build_user_home_service,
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


def build_runtime_config[DataModel: BaseModel](
    state_root_name: str,
    model_cls: type[DataModel],
) -> RuntimeConfig[DataModel]:
    """TODO"""
    return RuntimeConfig(
        env=EnvConfig(
            state_root_path=resolve_state_root(name=state_root_name),
            user_home_path=Path.home(),
            user_home_name="billcrunched",
            mode=PathMode.READ,
        ),
        file_repo_cls=FileRepo,
        data_repo_cls=DataRepo[DataModel],
        file_ext="pdf",
        model_cls=model_cls,
    )


def main() -> None:
    """Parse command-line arguments and dispatch the selected command."""

    cli_argparser = build_cli_argparser()
    args = cli_argparser.parse_args()

    rc = build_runtime_config(state_root_name="billcruncher", model_cls=InvoiceModel)

    args.file_ext = rc.file_ext
    args.model_cls = rc.model_cls

    args.state_root = build_state_root_service(rc.env)
    setup_logging(
        log_dir=args.state_root.get_paths().logs, file="billcruncher.log", debug=args.debug
    )

    args.home_service = build_user_home_service(rc.env, args.state_root)

    data_root = args.state_root.get_paths().data
    engine = setup_database(root=data_root)
    args.file_repo = rc.file_repo_cls(root=data_root, engine=engine)
    args.data_repo = rc.data_repo_cls(engine=engine, model_cls=rc.model_cls, table_cls=InvoiceTable)

    args.parser_registry = load_layouts(layouts)

    try:
        args.func(args)  # dispatch
    except Exception as exc:  # pylint: disable=broad-except
        logger.error(exc)
        cli_argparser.error(str(exc))

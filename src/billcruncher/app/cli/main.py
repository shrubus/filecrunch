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
from billcruncher.domain import bills
from billcruncher.domain.bills import layouts

from ..runtime import RuntimeConfig, DomainPlugin, build_app_context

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


rc = RuntimeConfig(
    state_root_path=resolve_state_root(name="billcruncher"),
    user_home_path=Path.home(),
    user_home_name="billcrunched",
    mode=PathMode.READ,
)

domain_plugin = DomainPlugin(
    name="billcruncher",
    model_cls=bills.models.InvoiceModel,
    table_cls=bills.models.InvoiceTable,
    file_ext="pdf",
    layouts_pkg=layouts,
    project_file=bills.projection.project_bill_file,
)


def main() -> None:
    """Parse command-line arguments and dispatch the selected command."""

    cli_argparser = build_cli_argparser()
    args = cli_argparser.parse_args()

    ctx = build_app_context(rc=rc, domain_plugin=domain_plugin)

    setup_logging(log_dir=ctx.state_root.get_paths().logs, file="runtime.log", debug=args.debug)

    try:
        args.func(ctx, args)  # dispatch
    except Exception as exc:  # pylint: disable=broad-except
        logger.error(exc)
        cli_argparser.error(str(exc))

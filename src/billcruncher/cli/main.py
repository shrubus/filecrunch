"""
Command-line entry point for the BillCruncher application.

This module builds the top-level argument parser, registers all command
groups, and dispatches parsed commands to their handlers. It provides the
CLI routing layer only; domain logic is implemented in the underlying
services and pipelines.
"""

from pathlib import Path

import argparse
from importlib.metadata import version

from billcruncher.io.filesystem import PathMode
from billcruncher.domain import bills
from billcruncher.domain.bills import layouts
from billcruncher.app.runtime import RuntimeConfig, DomainPlugin, bootstrap, log_unexpected_error

from .commands import admin, file, home
from .state import resolve_cli_data_root, resolve_cli_config_root, resolve_cli_state_root


def build_cli_argparser() -> argparse.ArgumentParser:
    """Construct the top-level CLI parser and register all command groups."""

    argparser = argparse.ArgumentParser()
    argparser.add_argument("-v", "--version", action="version", version=version("billcruncher"))
    argparser.add_argument("--debug", action="store_true", help="Debug mode")
    commands = argparser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    admin.register(commands)
    home.register(commands)
    file.register(commands)

    return argparser


rc = RuntimeConfig(
    app_name="billcruncher",
    env_data_root=resolve_cli_data_root(),
    env_config_root=resolve_cli_config_root(),
    env_state_root=resolve_cli_state_root(),
    user_home_path=Path.home(),
    user_home_name="billcrunched",
    mode=PathMode.READ,
)

domain_plugin = DomainPlugin(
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

    try:
        ctx = bootstrap(rc=rc, domain_plugin=domain_plugin, debug=args.debug)
        with log_unexpected_error():
            args.func(ctx, args)  # dispatch
    except Exception as exc:  # pylint: disable=broad-except
        cli_argparser.exit(1, f"{exc}\n")

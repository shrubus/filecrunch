# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Command-line entry point for the FileCrunch application.

This module builds the top-level argument parser, registers all command
groups, and dispatches parsed commands to their handlers. It provides the
CLI routing layer only; domain logic is implemented in the underlying
services and pipelines.
"""

from pathlib import Path

import argparse
from importlib.metadata import version

from filecrunch.io.filesystem import PathMode
from filecrunch.domain import bills
from filecrunch.app.runtime import RuntimeConfig, DomainPlugin, bootstrap, log_unexpected_error

from .commands import admin, data, file, home
from .state import resolve_cli_data_root, resolve_cli_config_root, resolve_cli_state_root


def build_cli_argparser() -> argparse.ArgumentParser:
    """Construct the top-level CLI parser and register all command groups."""

    argparser = argparse.ArgumentParser(
        description="FileCrunch: pipeline for parsing, analyzing, and organizing files"
    )
    argparser.add_argument("-v", "--version", action="version", version=version("filecrunch"))
    argparser.add_argument("--debug", action="store_true", help="Debug mode")
    commands = argparser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    admin.register(commands)
    home.register(commands)
    file.register(commands)
    data.register(commands)

    return argparser


rc = RuntimeConfig(
    app_name="filecrunch",
    env_data_root=resolve_cli_data_root(),
    env_config_root=resolve_cli_config_root(),
    env_state_root=resolve_cli_state_root(),
    user_home_path=Path.home(),
    user_home_name="filecrunch",
    mode=PathMode.READ,
)

domain_plugin = DomainPlugin(
    name="bills",
    model_cls=bills.InvoiceModel,
    table_cls=bills.InvoiceTable,
    file_ext="pdf",
    layouts_pkg=bills.layouts,
    project_file=bills.project_file,
    data_sample_pkg=bills.sample,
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

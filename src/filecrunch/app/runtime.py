# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Runtime environment construction.

This module defines the data-only runtime configuration (`RuntimeConfig`), the domain
wiring descriptor (`DomainPlugin`), and the assembled application context (`AppContext`),
together with the builders that construct them.

`bootstrap` is the single entry point used by composition roots (CLI, tests, future
entry points) to assemble the app paths, logging, home service, storage repositories, and
parser registry. It must not be called from command handlers, decorators, or domain logic.
"""

import logging
from pathlib import Path
from dataclasses import dataclass
from contextlib import contextmanager
from types import ModuleType
from typing import Generator

from pydantic import BaseModel

from filecrunch.logging import setup_logging
from filecrunch.exceptions import UsageError
from filecrunch.io.filesystem import PathMode
from filecrunch.io.storage import FileRepo, DataRepo, DataBaseSchema, setup_database
from filecrunch.io.services import AppPathsService, UserHomeService
from filecrunch.parse import BaseParser, load_layouts

from .protocols import ProjectFile

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RuntimeConfig:
    """Immutable, data-only startup configuration for the runtime."""

    app_name: str
    env_data_root: Path
    env_config_root: Path
    env_state_root: Path
    user_home_path: Path
    user_home_name: str
    mode: PathMode


@dataclass(frozen=True)
class DomainPlugin[DataModel: BaseModel]:
    """Domain-specific wiring for models, storage, parsers, and projection."""

    name: str
    model_cls: type[DataModel]
    table_cls: type[DataBaseSchema]
    file_ext: str | None
    layouts_pkg: ModuleType
    project_file: ProjectFile[DataModel]
    data_sample_pkg: ModuleType | None = None


@dataclass(frozen=True)
class AppContext[DataModel: BaseModel]:  # pylint: disable=too-many-instance-attributes
    """Fully constructed application context shared by command handlers."""

    app_paths: AppPathsService
    home_service: UserHomeService
    file_repo: FileRepo
    data_repo: DataRepo[DataModel]
    parser_registry: list[type[BaseParser]]
    domain_name: str
    file_ext: str | None
    project_file: ProjectFile[DataModel]
    data_sample_pkg: ModuleType | None = None


def _build_app_paths(rc: RuntimeConfig) -> AppPathsService:
    """Build the app paths from runtime configuration."""

    return AppPathsService(
        app_name=rc.app_name,
        env_data_root=rc.env_data_root,
        env_state_root=rc.env_state_root,
        env_config_root=rc.env_config_root,
    )


def _build_home_service(
    rc: RuntimeConfig,
    app_paths: AppPathsService,
) -> UserHomeService:
    """Build the home service from runtime config and app paths."""

    return UserHomeService(
        config_file=app_paths.config,
        mode=rc.mode,
        default_dst=rc.user_home_path,
        default_name=rc.user_home_name,
    )


def _build_storage[DataModel: BaseModel](
    app_paths: AppPathsService,
    domain_plugin: DomainPlugin[DataModel],
) -> tuple[FileRepo, DataRepo[DataModel]]:
    """Initialize the database and build the file and data repositories."""

    data_root = app_paths.data
    engine = setup_database(root=data_root)
    file_repo = FileRepo(root=data_root, engine=engine)
    data_repo = DataRepo(
        engine=engine, model_cls=domain_plugin.model_cls, table_cls=domain_plugin.table_cls
    )

    return file_repo, data_repo


def _build_app_context[DataModel: BaseModel](
    app_paths: AppPathsService,
    rc: RuntimeConfig,
    domain_plugin: DomainPlugin[DataModel],
) -> AppContext[DataModel]:
    """Assemble the application context from runtime config and the domain plugin."""

    home_service = _build_home_service(rc, app_paths)
    file_repo, data_repo = _build_storage(app_paths, domain_plugin)
    parser_registry = load_layouts(domain_plugin.layouts_pkg)

    return AppContext(
        app_paths=app_paths,
        home_service=home_service,
        file_repo=file_repo,
        data_repo=data_repo,
        parser_registry=parser_registry,
        domain_name=domain_plugin.name,
        file_ext=domain_plugin.file_ext,
        project_file=domain_plugin.project_file,
        data_sample_pkg=domain_plugin.data_sample_pkg,
    )


@contextmanager
def log_unexpected_error() -> Generator[None]:
    """Context Manager to log non-usage related Exceptions"""
    try:
        yield
    except UsageError:
        raise
    except Exception as exc:
        logger.exception("Unhandled error while executing command: %s", exc)
        raise


def bootstrap[DataModel: BaseModel](
    rc: RuntimeConfig,
    domain_plugin: DomainPlugin[DataModel],
    debug: bool = False,
) -> AppContext[DataModel]:
    """Startup routine"""

    app_paths = _build_app_paths(rc)
    setup_logging(app_paths.log, debug=debug)

    with log_unexpected_error():
        return _build_app_context(app_paths=app_paths, rc=rc, domain_plugin=domain_plugin)

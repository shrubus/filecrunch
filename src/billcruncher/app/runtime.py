"""
Runtime environment construction.

This module defines the data-only runtime configuration (`RuntimeConfig`), the domain
wiring descriptor (`DomainPlugin`), and the assembled application context (`AppContext`),
together with the builders that construct them.

`bootstrap` is the single entry point used by composition roots (CLI, tests, future
entry points) to assemble the state root, logging, home service, storage repositories, and
parser registry. It must not be called from command handlers, decorators, or domain logic.
"""

import logging
from pathlib import Path
from dataclasses import dataclass
from contextlib import contextmanager
from types import ModuleType
from typing import Generator

from pydantic import BaseModel

from billcruncher.logging import setup_logging
from billcruncher.exceptions import BillCruncherError
from billcruncher.io import PathMode
from billcruncher.io.storage import FileRepo, DataRepo, DataBaseSchema, setup_database
from billcruncher.io.services import StateRootService, UserHomeService, StateRootError
from billcruncher.parse import BaseParser, load_layouts

from .protocols import ProjectFile

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RuntimeConfig:
    """Immutable, data-only startup configuration for the runtime."""

    state_root_path: Path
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


@dataclass(frozen=True)
class AppContext[DataModel: BaseModel]:
    """Fully constructed application context shared by command handlers."""

    state_root: StateRootService
    home_service: UserHomeService
    file_repo: FileRepo
    data_repo: DataRepo[DataModel]
    parser_registry: list[type[BaseParser]]
    file_ext: str | None
    project_file: ProjectFile[DataModel]


def _build_state_root(rc: RuntimeConfig) -> StateRootService:
    """Build the state root from runtime configuration."""

    try:
        state_root_service = StateRootService(
            root=rc.state_root_path,
            mode=rc.mode,
        )
    except StateRootError as err:
        raise RuntimeError(str(err)) from err

    return state_root_service


def _build_home_service(
    rc: RuntimeConfig,
    state_root_service: StateRootService,
) -> UserHomeService:
    """Build the user home service from runtime config and the state root."""

    return UserHomeService(
        config_file=state_root_service.get_paths().config_file,
        mode=rc.mode,
        default_dst=rc.user_home_path,
        default_name=rc.user_home_name,
    )


def _build_storage[DataModel: BaseModel](
    state_root: StateRootService,
    domain_plugin: DomainPlugin[DataModel],
) -> tuple[FileRepo, DataRepo[DataModel]]:
    """Initialize the database and build the file and data repositories."""

    data_root = state_root.get_paths().data
    engine = setup_database(root=data_root)
    file_repo = FileRepo(root=data_root, engine=engine)
    data_repo = DataRepo(
        engine=engine, model_cls=domain_plugin.model_cls, table_cls=domain_plugin.table_cls
    )

    return file_repo, data_repo


def _build_app_context[DataModel: BaseModel](
    state_root: StateRootService,
    rc: RuntimeConfig,
    domain_plugin: DomainPlugin[DataModel],
) -> AppContext[DataModel]:
    """Assemble the application context from runtime config and the domain plugin."""

    home_service = _build_home_service(rc, state_root)
    file_repo, data_repo = _build_storage(state_root, domain_plugin)
    parser_registry = load_layouts(domain_plugin.layouts_pkg)

    return AppContext(
        state_root=state_root,
        home_service=home_service,
        file_repo=file_repo,
        data_repo=data_repo,
        parser_registry=parser_registry,
        file_ext=domain_plugin.file_ext,
        project_file=domain_plugin.project_file,
    )


@contextmanager
def log_unexpected_error() -> Generator[None]:
    """Context Manager to log non-domain Exceptions"""
    try:
        yield
    except BillCruncherError:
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

    state_root = _build_state_root(rc)
    setup_logging(log_dir=state_root.get_paths().logs, file="runtime.log", debug=debug)

    with log_unexpected_error():
        return _build_app_context(state_root=state_root, rc=rc, domain_plugin=domain_plugin)

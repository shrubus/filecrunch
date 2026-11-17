"""
Runtime environment construction.

This module defines the data-only runtime configuration (`RuntimeConfig`), the domain
wiring descriptor (`DomainPlugin`), and the assembled application context (`AppContext`),
together with the builders that construct them.

`build_app_context` is the single entry point used by composition roots (CLI, tests, future
entry points) to assemble the state root, home service, storage repositories, and parser
registry. It must not be called from command handlers, decorators, or domain logic.
"""

import logging
from pathlib import Path
from dataclasses import dataclass
from types import ModuleType

from pydantic import BaseModel

from billcruncher.io import PathMode
from billcruncher.io.storage import FileRepo, DataRepo, DataBaseSchema, setup_database
from billcruncher.io.services import StateRootService, UserHomeService
from billcruncher.io.services import StateRootError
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


def _build_state_root_service(rc: RuntimeConfig) -> StateRootService:
    """Build and validate the state root, exiting the process on any failure."""

    try:
        state_root_service = StateRootService(
            root=rc.state_root_path,
            mode=rc.mode,
        )
    except StateRootError as err:
        raise SystemExit(str(err)) from err
    except Exception as exc:
        raise SystemExit(str(exc)) from exc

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


def build_app_context[DataModel: BaseModel](
    rc: RuntimeConfig,
    domain_plugin: DomainPlugin[DataModel],
) -> AppContext[DataModel]:
    """Assemble the application context from runtime config and the domain plugin."""

    state_root = _build_state_root_service(rc)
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

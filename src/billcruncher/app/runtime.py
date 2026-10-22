"""
Runtime environment construction.

This module provides helper functions for building the user-scoped environment services
(StateRootService, UserHomeService) and the infrastructure-level RepoService required at
application startup.

These builders are invoked exclusively by composition roots (CLI, tests, future entry points)
to assemble a fully-initialized runtime environment. They must not be called from command
handlers, decorators, or domain logic.
"""

import logging
from pathlib import Path
from dataclasses import dataclass

from pydantic import BaseModel

from billcruncher.io import PathMode
from billcruncher.io.storage import FileRepo, DataRepo
from billcruncher.io.services import StateRootService, UserHomeService
from billcruncher.io.services import StateRootError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EnvConfig:
    """TODO"""

    state_root_path: Path
    user_home_path: Path
    user_home_name: str
    mode: PathMode


@dataclass(frozen=True)
class StorageConfig[DataModel: BaseModel]:
    """TODO"""

    model_cls: type[DataModel]
    file_repo_cls: type[FileRepo]
    data_repo_cls: type[DataRepo[DataModel]]


@dataclass(frozen=True)
class RuntimeConfig[DataModel: BaseModel]:
    """
    Declarative runtime policy used to construct the environment services (StateRootService,
    UserHomeService) and the infrastructure service (RepoService). It defines the parameters
    and class-level dependencies required to assemble a complete runtime environment.

    This configuration is supplied exclusively by composition roots (CLI, tests, future entry
    points).
    """

    env: EnvConfig
    file_repo_cls: type[FileRepo]
    data_repo_cls: type[DataRepo[DataModel]]
    file_ext: str
    model_cls: type[DataModel]


def build_state_root_service(env: EnvConfig) -> StateRootService:
    """
    Construct and validate the StateRootService for the current runtime.

    This builder initializes the StateRootService and enforces all filesystem invariants required
    for safe operation. Any failure to establish a valid state root is treated as a fatal startup
    error and terminates the process immediately.

    This function performs no fallback logic and must be invoked only by composition roots (CLI,
    tests, future entry points).
    """

    try:
        state_root_service = StateRootService(
            root=env.state_root_path,
            mode=env.mode,
        )
    except StateRootError as err:
        raise SystemExit(str(err)) from err
    except Exception as exc:
        raise SystemExit(str(exc)) from exc

    return state_root_service


def build_user_home_service(
    env: EnvConfig, state_root_service: StateRootService
) -> UserHomeService:
    """
    Construct the UserHomeService derived from the resolved state root.

    The returned UserHomeService encapsulates user-home defaults and configuration paths and is
    intended to be shared across all commands during a single CLI run. It performs no fallback
    logic and must be invoked only by composition roots (CLI, tests, future entry points).
    """

    home_service = UserHomeService(
        config_file=state_root_service.get_paths().config_file,
        mode=env.mode,
        default_dst=env.user_home_path,
        default_name=env.user_home_name,
    )

    return home_service

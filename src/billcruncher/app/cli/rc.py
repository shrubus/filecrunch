"""
Runtime environment construction for the BillCruncher CLI.

This module defines helpers responsible for constructing user-scoped
environment services (state root, user home) at application startup.
These helpers are intended to be invoked by the CLI composition root
and must not be called from command handlers or decorators.
"""

import logging
from pathlib import Path
from dataclasses import dataclass

from billcruncher.io import PathMode, StateRootService, StateRootError
from billcruncher.io import UserHomeService
from billcruncher.io import PdfBillRepo, JsonBillRepo
from billcruncher.core import BaseFields

from .state import resolve_state_root

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BillRepositories:
    """Runtime-scoped aggregate providing access to bill PDF and data repositories."""

    bill: PdfBillRepo
    data: JsonBillRepo[BaseFields]


def build_state_root() -> StateRootService:
    """
    Construct and validate the user-scoped state root service.

    This function resolves the canonical state root location, initializes
    the corresponding `StateRootService`, and enforces all filesystem
    invariants required for safe operation. Failures at this stage are
    considered fatal startup errors and terminate the process.
    """

    try:
        state_root_service = StateRootService(
            root=resolve_state_root(),
            mode=PathMode.READ,
        )
    except StateRootError as err:
        raise SystemExit(str(err)) from err
    except Exception as exc:
        raise SystemExit(str(exc)) from exc

    return state_root_service


def build_user_home_service(state_root_service: StateRootService) -> UserHomeService:
    """
    Construct the user home service derived from the resolved state root.

    The returned `UserHomeService` encapsulates user-home defaults and
    configuration paths and is intended to be shared across all commands
    during a single CLI run.
    """
    home_service = UserHomeService(
        config_file=state_root_service.path.config_file,
        default_dst=Path.home(),
        default_name="billcrunched",
    )

    return home_service


def build_bill_repositories(state_root_service: StateRootService) -> BillRepositories:
    """Initialize bill persistence repositories."""
    return BillRepositories(
        bill=PdfBillRepo(path=state_root_service.path.files),
        data=JsonBillRepo(path=state_root_service.path.data),
    )

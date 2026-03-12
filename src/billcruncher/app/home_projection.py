"""
Generic user home directory projection pipeline.
"""

import logging
from typing import Callable

from billcruncher.io import UserHomeService
from billcruncher.io.storage import BaseDataRepo, BaseFileRepo
from billcruncher.core.utils import FilesystemNameError

from .protocols import ProjectFile

logger = logging.getLogger(__name__)

type ProgressReport = Callable[[int], Callable[[int], None]] | None


def build_home_dir[T](
    home_service: UserHomeService,
    data_repo: BaseDataRepo[T],
    bill_repo: BaseFileRepo,
    project_file: ProjectFile[T],
    on_progress: ProgressReport = None,
) -> None:
    """
    Build or refresh a user-facing home directory from canonical bill data provided
    by the injected repositories. The user home directory is disposable and fully
    reconstructible.
    """

    bill_ids = data_repo.list_ids()

    progress_bar = None
    if on_progress:
        progress_bar = on_progress(len(bill_ids))

    for i, bill_id in enumerate(bill_ids, 1):
        try:
            if progress_bar:
                progress_bar(i)

            file_path = bill_repo.load(bill_id)
            record = data_repo.load(bill_id)
            if file_path is None or record is None:
                continue
            project_file(
                file_path=file_path,
                home_root=home_service.get_path(),
                record=record,
                mode=home_service.mode,
            )

        except FilesystemNameError as exc:
            logger.error("Skipping file %s: %s", bill_id, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected error building the user home directory: %s", exc)
            continue

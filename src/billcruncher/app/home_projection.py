"""
Generic user home directory projection pipeline.
"""

import logging
from typing import Callable

from pydantic import BaseModel

from billcruncher.io.services import UserHomeService
from billcruncher.io.storage import FileRepo, DataRepo
from billcruncher.core import FilesystemNameError

from .protocols import ProjectFile

logger = logging.getLogger(__name__)

type ProgressReport = Callable[[int], Callable[[int], None]] | None


def build_home_dir[T: BaseModel](  # pylint: disable=R0913, R0917
    home_service: UserHomeService,
    file_repo: FileRepo,
    data_repo: DataRepo,
    model_cls: type[T],
    project_file: ProjectFile[T],
    on_progress: ProgressReport = None,
) -> None:
    """
    Build or refresh a user-facing home directory from canonical file data provided
    by the injected repositories. The user home directory is disposable and fully
    reconstructible.
    """

    file_ids = data_repo.ids()

    progress_bar = None
    if on_progress:
        progress_bar = on_progress(len(file_ids))

    for i, file_id in enumerate(file_ids, 1):
        try:
            if progress_bar:
                progress_bar(i)

            file_path = file_repo.load(file_id)
            record = data_repo.load(file_id, model_cls)
            if file_path is None or record is None:
                continue
            project_file(
                file_path=file_path,
                home_root=home_service.get_path(),
                record=record,
                mode=home_service.mode,
            )

        except FilesystemNameError as exc:
            logger.error("Skipping file %s: %s", file_id, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected error building the user home directory: %s", exc)
            continue

# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Generic user home directory projection pipeline.
"""

import logging
from typing import Callable

from pydantic import BaseModel

from filecrunch.io.services import UserHomeService
from filecrunch.io.storage import FileRepo, DataRepo
from filecrunch.core.path import FilesystemNameError

from .protocols import ProjectFile

logger = logging.getLogger(__name__)

type ProgressReport = Callable[[int], Callable[[int], None]] | None


def build_home_dir[DataModel: BaseModel](  # pylint: disable=R0913, R0917
    home_service: UserHomeService,
    file_repo: FileRepo,
    data_repo: DataRepo[DataModel],
    project_file: ProjectFile[DataModel],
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
            record = data_repo.load(file_id)
            if file_path is None or record is None:
                continue
            project_file(
                file_path=file_path,
                home_root=home_service.get_path(),
                record=record,
            )

        except FilesystemNameError as exc:
            logger.error("Skipping file %s: %s", file_id, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected error building the user home directory: %s", exc)
            continue

"""
User home directory projection pipeline.

This module orchestrates the construction or refresh of a user-facing workspace
derived from canonical bill data stored in the state root directory. It resolves
the appropriate user home directory location, initializes the required repositories,
and materializes all known bills into a clean, human-readable directory structure.
"""

from pathlib import Path
import logging
from typing import Callable

from billcruncher.io import write_bill_to_user_home_dir
from billcruncher.io.db import PdfBillRepo, BaseBillRepo

from billcruncher.core.models.schema import BaseFields
from billcruncher.core.utils import FilesystemNameError


logger = logging.getLogger(__name__)

type ProgressReport = Callable[[int], Callable[[int], None]] | None


def build_user_home_dir(
    db_repo: BaseBillRepo[BaseFields],
    pdf_repo: PdfBillRepo,
    home_root: Path,
    on_progress: ProgressReport = None,
) -> Path:
    """
    Build or refresh a user-facing home directory from canonical bill data provided
    by the injected repositories. The user home directory is disposable and fully
    reconstructible. Returns the resolved user home directory path.
    """

    bill_ids = db_repo.list_ids()

    progress_bar = None
    if on_progress:
        progress_bar = on_progress(len(bill_ids))

    for i, bill_id in enumerate(bill_ids, 1):
        try:
            if progress_bar:
                progress_bar(i)

            file = pdf_repo.load(bill_id)
            bill_info = db_repo.load(bill_id)
            if file is None or bill_info is None:
                continue
            write_bill_to_user_home_dir(file, home_root, bill_info)

        except FilesystemNameError as exc:
            logger.error("Skipping bill %s: %s", bill_id, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception(
                "Unexpected error building the user home directory: %s", exc
            )
            continue

    return home_root

# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""File parsing pipeline functions."""

from pathlib import Path
import logging
from typing import Callable, cast

from pydantic import BaseModel

from filecrunch.exceptions import UsageError
from filecrunch.core.text import TextNormalizationError
from filecrunch.core.hash import hash_file_content
from filecrunch.core.input import InputReadingError
from filecrunch.io.storage import FileRepo, DataRepo
from filecrunch.parse import BaseParser, ParsingError, parse_file

logger = logging.getLogger(__name__)


class IngestionSourceError(UsageError):
    """Raised when ingestion source directory is invalid."""


def _process_file[DataModel: BaseModel](  # pylint: disable=R0913, R0917
    file_path: Path,
    file_repo: FileRepo,
    data_repo: DataRepo[DataModel],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
) -> BaseModel:
    """
    Parse a file using an injected parser.

    If a data record exists, it is loaded unless `reparse=True`, in which case
    the file is re-parsed and the cache is overwritten.
    """

    file_id = hash_file_content(file_path)

    record: DataModel | None = data_repo.load(file_id)
    if record is None or reparse:
        record = cast(DataModel, parse_file(parser_registry, file_path))
        data_repo.dump(file_id, data=record)

    if not file_repo.exists(file_id):
        file_repo.dump(file_id, path=file_path)

    return record


def process_files[DataModel: BaseModel](  # pylint: disable=R0913, R0914, R0917
    src: Path,
    file_ext: str | None,
    file_repo: FileRepo,
    data_repo: DataRepo[DataModel],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
    on_progress: Callable[[int], Callable[[int], None]] | None = None,
) -> list[BaseModel]:
    """Parse all matching files under ``src`` recursively and return their records."""

    if not src.is_dir():
        raise IngestionSourceError(f"Invalid directory: {src.absolute()}")

    records = []

    reg_expr = "*" if not file_ext else f"*.{file_ext}"
    files = [f for f in src.rglob(reg_expr, case_sensitive=False) if f.is_file()]

    progress_bar = None
    if on_progress:
        progress_bar = on_progress(len(files))

    for i, file_path in enumerate(files, 1):
        relative_path = str(file_path.relative_to(src))
        try:
            if progress_bar:
                progress_bar(i)
            record = _process_file(
                file_path=file_path,
                file_repo=file_repo,
                data_repo=data_repo,
                parser_registry=parser_registry,
                reparse=reparse,
            )
        except ParsingError as exc:
            logger.error("Failed parsing file %s: %s", relative_path, exc)
            continue
        except InputReadingError as exc:
            logger.error("Failed reading file %s: %s", relative_path, exc)
            continue
        except TextNormalizationError as exc:
            logger.error("Text normalization failed %s: %s", relative_path, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-exception-caught
            exc.add_note(f"Unexpected error parsing {relative_path}")
            raise

        # record info
        records.append(record)

    return records

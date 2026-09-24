"""File parsing pipeline functions."""

from pathlib import Path
import logging
from typing import Callable

from pydantic import BaseModel

from billcruncher.core import TextNormalizationError
from billcruncher.io.services import RepoService
from billcruncher.parse import BaseParser, ParsingException

logger = logging.getLogger(__name__)


def _process_file[T: BaseModel](  # pylint: disable=R0913, R0917
    file_path: Path,
    src: Path,
    repo_service: RepoService[T],
    build_id: Callable[[Path], str],
    parse_file: Callable[[list[type[BaseParser]], Path, Path], T],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
) -> T:
    """
    Parse a file using and injected parser.

    If a data record exists, it is loaded unless `reparse=True`, in which case
    the file is re-parsed and the cache is overwritten.
    """

    file_id = build_id(file_path)

    data_repo = repo_service.data
    file_repo = repo_service.file

    record = data_repo.load(file_id)
    if record is None or reparse:
        record = parse_file(parser_registry, file_path, src)
        data_repo.dump(file_id, data=record)

    if not file_repo.exists(file_id):
        file_repo.dump(file_id, data=file_path)

    return record


def process_files[T: BaseModel](  # pylint: disable=R0913, R0914, R0917
    src: Path,
    repo_service: RepoService[T],
    build_id: Callable[[Path], str],
    parse_file: Callable[[list[type[BaseParser]], Path, Path], T],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
    on_progress: Callable[[int], Callable[[int], None]] | None = None,
) -> list[T]:
    """
    Parse all files in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not src.is_dir():
        raise ValueError(f"Invalid directory: {src.absolute()}")

    records = []
    file_repo = repo_service.file
    files = list(src.rglob(f"*.{file_repo.extension}", case_sensitive=False))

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
                src=src,
                repo_service=repo_service,
                build_id=build_id,
                parse_file=parse_file,
                parser_registry=parser_registry,
                reparse=reparse,
            )
        except ParsingException as exc:
            logger.error("Failed parsing file %s", exc)
            continue
        except TextNormalizationError as exc:
            logger.error("Text normalization failed %s: %s", relative_path, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-exception-caught
            logger.exception("Unexpected error parsing %s: %s", relative_path, exc)
            raise

        # record info
        records.append(record)

    return records

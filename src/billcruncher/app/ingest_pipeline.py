"""File parsing pipeline functions."""

from pathlib import Path
import logging
from typing import Callable

from pydantic import BaseModel

from billcruncher.core import TextNormalizationError
from billcruncher.io.storage import FileRepo, DataRepo
from billcruncher.parse import BaseParser, ParsingException

logger = logging.getLogger(__name__)


def _process_file(  # pylint: disable=R0913, R0917
    file_path: Path,
    src: Path,
    file_repo: FileRepo,
    data_repo: DataRepo,
    model_cls: type[BaseModel],
    build_id: Callable[[Path], str],
    parse_file: Callable[[list[type[BaseParser]], Path, Path], BaseModel],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
) -> BaseModel:
    """
    Parse a file using and injected parser.

    If a data record exists, it is loaded unless `reparse=True`, in which case
    the file is re-parsed and the cache is overwritten.
    """

    file_id = build_id(file_path)

    record = data_repo.load(file_id, model_cls)
    if record is None or reparse:
        record = parse_file(parser_registry, file_path, src)
        data_repo.dump(file_id, data=record)

    if not file_repo.exists(file_id):
        file_repo.dump(file_id, data=file_path)

    return record


def process_files(  # pylint: disable=R0913, R0914, R0917
    src: Path,
    file_ext: str,
    file_repo: FileRepo,
    data_repo: DataRepo,
    model_cls: type[BaseModel],
    build_id: Callable[[Path], str],
    parse_file: Callable[[list[type[BaseParser]], Path, Path], BaseModel],
    parser_registry: list[type[BaseParser]],
    reparse: bool = False,
    on_progress: Callable[[int], Callable[[int], None]] | None = None,
) -> list[BaseModel]:
    """
    Parse all files in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not src.is_dir():
        raise ValueError(f"Invalid directory: {src.absolute()}")

    records = []
    files = list(src.rglob(f"*.{file_ext}", case_sensitive=False))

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
                file_repo=file_repo,
                data_repo=data_repo,
                model_cls=model_cls,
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

"""Bill parsing pipeline functions."""

from pathlib import Path
import logging
from dataclasses import asdict
from typing import Callable

import pandas as pd

from billcruncher.io import PdfBillRepo, JsonBillRepo
from billcruncher.core.utils import hash_pdf, TextNormalizationError
from billcruncher.core.models import BaseFields
from billcruncher.parse import parse_bill, ParsingException

logger = logging.getLogger(__name__)


def _process_bill(
    pdf_path: Path,
    src: Path,
    json_repo: JsonBillRepo[BaseFields],
    pdf_repo: PdfBillRepo,
    reparse: bool = False,
) -> BaseFields:
    """
    Parse a bill PDF file using the supplier-specific layout parser.

    If a cached JSON exists, it is loaded unless `reparse=True`, in which case
    the PDF is re-parsed and the cache is overwritten.
    """

    bill_id = hash_pdf(pdf_path)

    bill_info = json_repo.load(bill_id)
    if bill_info is None or reparse:
        bill_info = parse_bill(pdf_path, src)
        json_repo.dump(bill_id, data=bill_info)

    if not pdf_repo.exists(bill_id):
        pdf_repo.dump(bill_id, data=pdf_path)

    return bill_info


def process_bills(
    src: Path,
    json_repo: JsonBillRepo[BaseFields],
    pdf_repo: PdfBillRepo,
    reparse: bool = False,
    on_progress: Callable[[int], Callable[[int], None]] | None = None,
) -> pd.DataFrame:
    """
    Parse all bills in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not src.is_dir():
        raise ValueError(f"Invalid directory: {src.absolute()}")

    bills = []
    files = list(src.rglob("*.pdf", case_sensitive=False))

    progress_bar = None
    if on_progress:
        progress_bar = on_progress(len(files))

    for i, file in enumerate(files, 1):
        relative_path = str(file.relative_to(src))
        try:
            if progress_bar:
                progress_bar(i)
            bill_info = _process_bill(file, src, json_repo, pdf_repo, reparse)
        except ParsingException as exc:
            logger.error("Failed parsing pdf %s", exc)
            continue
        except TextNormalizationError as exc:
            logger.error("Text normalization failed %s: %s", relative_path, exc)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected error parsing %s: %s", relative_path, exc)
            continue

        # record info
        bills.append(bill_info)

    return pd.DataFrame([asdict(b) for b in bills])

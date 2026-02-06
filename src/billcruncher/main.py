"""Functions to parse bills pdf files"""

from pathlib import Path
import logging
import json
from dataclasses import asdict

import pandas as pd

from billcruncher.config import (
    PROJ_ROOT,
    LOG_PARSER_FILE,
    DATA_RAW,
    DATA_DB,
    DATA_PROCESSED,
)

from billcruncher.parse import BaseFields, BillParserFactory, MissingLayoutException
from billcruncher.core import hash_pdf, TextNormalizationError

from billcruncher.io import extract_pdf_text, PdfReadingError
from billcruncher.io import dump_to_json, load_from_json
from billcruncher.io import copy_bill_to_supplier_dir


logger = logging.getLogger("billcruncher")
file_handler = logging.FileHandler(LOG_PARSER_FILE)
file_handler.setLevel(logging.DEBUG)
logger.addHandler(file_handler)


def parse_bill(pdf_path: Path, force: bool = False) -> BaseFields:
    """
    Parse a bill PDF file using the supplier-specific layout parser.

    If a cached JSON exists, it is loaded unless `force=True`, in which case
    the PDF is re-parsed and the cache is overwritten.
    """
    bill_hash = hash_pdf(pdf_path)
    bill_json = DATA_DB / f"{bill_hash}.json"

    if not force and bill_json.exists():
        try:
            return load_from_json(bill_json)
        except json.JSONDecodeError:
            logger.error("Corrupted JSON cache for %s, re-parsing", bill_json)

    pdf_text = extract_pdf_text(pdf_path)
    parser = BillParserFactory.get_parser(
        pdf_text, str(pdf_path.relative_to(PROJ_ROOT))
    )

    bill_info = parser.parse()

    processed_path = copy_bill_to_supplier_dir(pdf_path, DATA_PROCESSED, bill_info)
    dump_to_json(
        bill_hash=bill_hash,
        raw_pdf=pdf_path,
        processed_pdf=processed_path,
        bill_json=bill_json,
        bill_info=bill_info,
    )
    return bill_info


def process_bills(src: Path = DATA_RAW, force: bool = False) -> pd.DataFrame:
    """
    Parse all bills in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not src.is_dir():
        raise ValueError(f"Invalid directory: {src.absolute()}")

    bills = []
    for file in src.rglob("*.pdf", case_sensitive=False):
        relative_path = str(file.relative_to(PROJ_ROOT))
        # parse
        try:
            bill_info = parse_bill(file, force)
        except MissingLayoutException:
            logger.error("No layout for bill %s", relative_path)
            continue
        except PdfReadingError as exc:
            logger.error("PDF extraction failed %s: %s", relative_path, exc)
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

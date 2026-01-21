"""Functions to parse bills pdf files"""

from pathlib import Path
import logging

import pandas as pd

from billcruncher.parse.factory import BillParserFactory, MissingLayoutException
from billcruncher.io.extract import extract_pdf_text, ExtractionError
from billcruncher.io.organize import copy_bill_to_supplier_dir

PROJ_ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = PROJ_ROOT / "bills" / "raw"
DATA_PROCESSED = PROJ_ROOT / "bills" / "processed"

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(f"{PROJ_ROOT}/logs/parser.log")
# file_handler.setLevel(logging.WARN)
logger.addHandler(file_handler)


def parse_bills(src: Path = DATA_RAW, dst: Path = DATA_PROCESSED) -> pd.DataFrame:
    """
    Parse all bills in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not src.is_dir():
        raise ValueError(f"Invalid directory: {src.absolute()}")
    dst.mkdir(parents=True, exist_ok=True)

    bills = []
    for file in src.rglob("*.pdf"):
        pdf_text = extract_pdf_text(file)
        try:
            parser = BillParserFactory.get_parser(pdf_text)
        except MissingLayoutException:
            logger.error("No layout for bill %s", file.absolute())
            continue
        except ExtractionError as e:
            logger.error("PDF extraction failed %s: %s", file.absolute(), e)
            continue
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected error parsing %s: %s", file, exc)
            continue

        # record info
        bill_info = parser.parse(pdf_text)
        bills.append(bill_info)

        # organize files
        copy_bill_to_supplier_dir(file, dst, bill_info)

    return pd.DataFrame(bills)

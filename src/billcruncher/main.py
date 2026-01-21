"""Functions to parse bills pdf files"""

from pathlib import Path
import logging

import pandas as pd

from billcruncher.parse.factory import BillParserFactory, MissingLayoutException
from billcruncher.io.extract import extract_pdf_text, ExtractionError

PROJ_ROOT = Path(__file__).resolve().parents[2]

logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(f"{PROJ_ROOT}/logs/parser.log")
# file_handler.setLevel(logging.WARN)
logger.addHandler(file_handler)


def parse_bills(dir_path: Path) -> pd.DataFrame:
    """
    Parse all bills in input directory and subdirectories recursively,
    extracting data encoded in regex patterns dictionary
    """
    if not dir_path.is_dir():
        raise ValueError(f"Invalid directory: {dir_path.absolute()}")

    bills = []
    for file in dir_path.rglob("*.pdf"):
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

        bill = parser.parse(pdf_text)
        bills.append(bill)

    return pd.DataFrame(bills)

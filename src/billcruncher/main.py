"""Functions to parse bills pdf files"""

from pathlib import Path

import pandas as pd

from billcruncher.parse.factory import BillParserFactory, MissingLayoutException
from billcruncher.utils.pdf import extract_pdf_text


def parse_bills(dir_path: Path) -> pd.DataFrame:
    """
    Parse all bills in input directory and subdirectories recursively,
    extracting data encoding in regex patterns dictionary
    """
    if not dir_path.is_dir():
        raise ValueError(f"Invalid directory: {dir_path.absolute()}")

    bills = []
    for file in dir_path.rglob("*.pdf"):
        pdf_text = extract_pdf_text(file)
        try:
            parser = BillParserFactory.get_parser(pdf_text)
        except MissingLayoutException:
            continue

        bill = parser.parse(pdf_text)
        bills.append(bill)

    return pd.DataFrame(bills)

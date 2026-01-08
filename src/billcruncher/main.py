"""Functions to parse bills pdf files"""

from pathlib import Path

import pandas as pd

from billcruncher.parse.factory import BillParserFactory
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
        parser = BillParserFactory.get_parser(pdf_text)
        bill = parser.parse(pdf_text)
        bills.append(bill)

    return pd.DataFrame(bills)


def clean_bill_data(bills: pd.DataFrame) -> pd.DataFrame:
    """Transforms data extracted from bills into suitable formats"""
    df = bills.copy()
    for col in ["period_start", "period_end"]:
        df[col] = pd.to_datetime(df[col].str.replace(".", "-"), dayfirst=True)
    df["billing_total"] = df["billing_total"].str.replace(",", ".").astype(float)
    return df.set_index(["period_start"]).sort_index()

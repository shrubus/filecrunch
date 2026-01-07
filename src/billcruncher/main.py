"""Collection of functions to parse pdf bills. Currently only works for"""

import re
from pathlib import Path

import pandas as pd
import pdfplumber


###################################################################################################


PATTERNS = {
    "account_number": r"N.º de Conta Contrato: (\d+)",
    "period_start": r"Período de Faturação: ([\d-]+)",
    "period_end": r"Período de Faturação: [\d-]+ a ([\d-]+)",
    "billing_total": r"Valor total a Pagar \(€\): (\d+,\d+)",
}


###################################################################################################


def extract_pdf_text(pdf_path: Path) -> str:
    """Extracts all text from bill pdf into a single string"""

    if not pdf_path.is_file() or pdf_path.suffix != ".pdf":
        return ""
    with pdfplumber.open(pdf_path) as pdf:
        text = [page.extract_text() or "" for page in pdf.pages]
    return "\n".join(text)


def parse_pattern(pattern: str, /, text: str) -> str | None:
    """Parses bill text and extracts data according to input pattern"""
    match = re.search(pattern, text)
    return match.group(1) if match else None


###################################################################################################


def is_valid_bill(text: str, filepath: Path, /, criteria: str) -> bool:
    """Return True is criteria string is found in file (e.g. supplier name)"""
    if criteria.lower() not in text.lower():
        print(f"{criteria} not in bill. SKIPPING FILE: {filepath}")
        return False
    return True


def parse_bill(text: str, /, patterns: dict[str, str]) -> dict[str, str | None]:
    """Parses bill to extract all relevant data encoded in the input patterns dictionary"""
    return {
        feature: parse_pattern(pattern, text=text)
        for feature, pattern in patterns.items()
    }


###################################################################################################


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
        if not is_valid_bill(pdf_text, file, "Indaqua"):
            continue
        if not is_valid_bill(pdf_text, file, "Abastecimento de água"):
            continue
        bill = parse_bill(pdf_text, patterns=PATTERNS)
        bills.append(bill)

    return pd.DataFrame(bills)


def clean_bill_data(bills: pd.DataFrame) -> pd.DataFrame:
    """Transforms data extracted from bills into suitable formats"""
    df = bills.copy()
    df["period_start"] = pd.to_datetime(df["period_start"], dayfirst=True)
    df["period_end"] = pd.to_datetime(df["period_end"], dayfirst=True)
    df["billing_total"] = df["billing_total"].str.replace(",", ".").astype(float)
    df = df.set_index(["period_start"]).sort_index()
    return df

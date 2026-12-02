# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Portuguese-specific regex primitives and converters.
These are low-level building blocks used by parsing strategies.
"""

import re
import pandas as pd

from ..exceptions import DateConverterError, NumberConverterError

PT_MONTH = {
    "jan": "01",
    "fev": "02",
    "mar": "03",
    "abr": "04",
    "mai": "05",
    "jun": "06",
    "jul": "07",
    "ago": "08",
    "set": "09",
    "out": "10",
    "nov": "11",
    "dez": "12",
}


# ------------------------------------------------------------
# Regex primitives
# ------------------------------------------------------------

# Matches dates like: "01/02/2024" "01-02-2024" "31.12.2020"
RE_DDMMYYYY = r"\d{2}[-/.]\d{2}[-/.]\d{4}"

# Matches dates like: "2024/03/31/" "2024-03-31" "2020.02.28"
RE_YYYYMMDD = r"\d{4}[-/.]\d{2}[-/.]\d{2}"

# Matches dates like: "12 Janeiro 2024", "12-Jan-2024", "12/Jan/2024"
RE_DD_MONTH_YYYY = (
    r"\d{1,2}\s*"
    r"[-/\s]\s*"
    r"(?:de\s+)?"
    r"[A-Za-z]{3,9}\s*"
    r"(?:de\s+)?"
    r"[-/\s]\s*"
    r"\d{2,4}"
)

# Matches: similar to RE_DD_MONTH_YYYY but without YYYY
RE_DD_MONTH = r"\d{1,2}\s*[-/\s]\s*(?:de\s+)?[A-Za-z]{3,9}"


# Matches floats like: "1.234,56" "1234,56" "12,3" "-1.234,56" "0,00" "123"
RE_NUMBER = (
    r"-?\s?"  # optional minus
    r"(?:\d{1,3}(?:[ .]\d{3})*|\d+)"  # integer part (optional thousand separators: space or dot)
    r"(?:,\d+)?"  # optional decimal part (comma separator)
)

# Matches floats like: "1,234.56" "1234.56" "12.3" "-1,234.56" "0.00" "123"
RE_NUMBER_DOT = (
    r"-?\s?"  # optional minus
    r"(?:\d{1,3}(?:[ ,]\d{3})*|\d+)"  # integer part (optional thousand separators: space or comma)
    r"(?:\.\d+)?"  # optional decimal part (dot separator)
)

# ------------------------------------------------------------
# Converters
# ------------------------------------------------------------


def to_float(value: str | None) -> float | None:
    """
    Convert Portuguese-formatted float strings into Python floats.
    """
    if value is None:
        return None
    cleaned = value.replace(" ", "").replace(".", "").replace(",", ".").strip()
    try:
        return float(cleaned)
    except Exception as exc:
        raise NumberConverterError(value) from exc


def to_float_dot(value: str) -> float:
    """
    Convert dot-formatted float strings into Python floats.

    Examples:
        "1,234.56" -> 1234.56
        "1234.56"  -> 1234.56
        "12.3"     -> 12.3
        "- 1,234"  -> -1234.0
    """
    cleaned = value.replace(" ", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except Exception as exc:
        raise NumberConverterError(value) from exc


def to_ddmmyyyy(value: str | None) -> pd.Timestamp | None:
    """
    Convert a Portuguese date string into a pandas Timestamp.
    Assumes day-first format.
    """
    if value is None:
        return None
    try:
        return pd.to_datetime(value, dayfirst=True, yearfirst=False)
    except Exception as exc:
        raise DateConverterError(value) from exc


def to_yyyymmdd(value: str | None) -> pd.Timestamp | None:
    """
    Convert a Portuguese date string into a pandas Timestamp.
    Assumes year-first format.
    """
    if value is None:
        return None
    try:
        return pd.to_datetime(value, dayfirst=False, yearfirst=True)
    except Exception as exc:
        raise DateConverterError(value) from exc


def to_dd_month_yyyy(value: str | None) -> pd.Timestamp | None:
    """
    Convert a Portuguese date string like:
      - '02-Fev-2024'
      - '02-Fevereiro-2024'
      - '02-Fevereirp-2024'
    into a pandas Timestamp.
    """

    if value is None:
        return None

    pattern = re.compile(
        r"(\d{1,2})\s*"
        r"[-/.\s]\s*"
        r"(?:de\s+)?"
        r"([A-Za-z]{3,9})\s*"
        r"(?:de\s+)?"
        r"[-/.\s]\s*"
        r"(\d{2,4})",
        re.IGNORECASE,
    )

    m = pattern.search(value)
    if m is None:
        raise DateConverterError(value)

    day, mon_pt, year = m.groups()

    try:
        mon = PT_MONTH[mon_pt[:3].lower()]
    except KeyError as exc:
        raise DateConverterError(value) from exc

    try:
        return pd.to_datetime(f"{day}-{mon}-{year}", format="%d-%m-%Y")
    except Exception as exc:
        raise DateConverterError(value) from exc

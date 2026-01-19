"""
Portuguese-specific regex primitives and converters.
These are low-level building blocks used by parsing strategies.
"""

import pandas as pd


# ------------------------------------------------------------
# Regex primitives
# ------------------------------------------------------------

# Matches dates like: "01/02/2024" "01-02-2024" "31.12.2020"
RE_DDMMYYYY = r"\d{2}[-/.]\d{2}[-/.]\d{4}"

# Matches dates like: "2024/03/31/" "2024-03-31" "2020.02.28"
RE_YYYYMMDD = r"\d{4}[-/.]\d{2}[-/.]\d{2}"


# Matches floats like: "1.234,56" "1234,56" "12,3" "-1.234,56" "0,00" "123"
RE_NUMBER = (
    r"-?\s?"  # optional minus
    r"(?:\d{1,3}(?:[ .]\d{3})*|\d+)"  # integer part (optional thousand separators: space or dot)
    r"(?:,\d+)?"  # optional decimal part (comma separator)
)

# ------------------------------------------------------------
# Converters
# ------------------------------------------------------------


def to_float(value: str) -> float:
    """
    Convert Portuguese-formatted float strings into Python floats.

    Examples:
        "1.234,56" -> 1234.56
        "1234,56"  -> 1234.56
        "12,3"     -> 12.3
        "- 1.234"  -> -1234.0
    """
    cleaned = value.replace(" ", "").replace(".", "").replace(",", ".").strip()
    return float(cleaned)


def to_ddmmyyyy(value: str) -> pd.Timestamp:
    """
    Convert a Portuguese date string into a pandas Timestamp.
    Assumes day-first format.
    """
    return pd.to_datetime(value, dayfirst=True, yearfirst=False)


def to_yyyymmdd(value: str) -> pd.Timestamp:
    """
    Convert a Portuguese date string into a pandas Timestamp.
    Assumes year-first format.
    """
    return pd.to_datetime(value, dayfirst=False, yearfirst=True)

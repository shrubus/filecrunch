"""
Portuguese-specific regex primitives and converters.
These are low-level building blocks used by parsing strategies.
"""

import pandas as pd


# ------------------------------------------------------------
# Regex primitives
# ------------------------------------------------------------

# Matches dates like: "01/02/2024" "1-2-24" "31.12.2020" "7/8/2021"
RE_DDMMYYYY = r"\d{2}[-/.]\d{2}[-/.]\d{4}"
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


def to_date(value: str) -> pd.Timestamp:
    """
    Convert a Portuguese date string into a pandas Timestamp.
    Assumes day-first format.
    """
    return pd.to_datetime(value, dayfirst=True, yearfirst=False)


if __name__ == "__main__":
    import re

    print("\n=== Testing RE_DATE ===")
    date_tests = [
        "01/02/2024",
        "1-2-24",
        "31.12.2020",
        "7/8/2021",
        "edge case",
        "2024/02/01",  # should NOT match
        "01/02",  # should NOT match
    ]

    for d in date_tests:
        matched = bool(re.fullmatch(RE_DDMMYYYY, d))
        print(f"{d:15} -> {matched}")

    print("\n=== Testing RE_NUMBER ===")
    number_tests = [
        "1.234,56",
        "1234,56",
        "12,3",
        "-1.234,56",
        "- 1.234",
        "0,00",
        "123",
        "1,234.56",  # should NOT match
        "12,",  # should NOT match
        "abc",  # should NOT match
    ]

    for n in number_tests:
        matched = bool(re.fullmatch(RE_NUMBER, n.strip()))
        print(f"{n:15} -> {matched}")

    print("\n=== Testing to_float ===")
    float_tests = [
        "1.234,56",
        "1234,56",
        "12,3",
        "-1.234",
        "- 1.234",
        "0,00",
        "999",
    ]

    for raw in float_tests:
        try:
            print(f"{raw:15} -> {to_float(raw)}")
        except Exception as e:  # pylint: disable=W0718
            print(f"{raw:15} -> ERROR: {e}")

    print("\n=== Testing to_date ===")
    date_conv_tests = [
        "01/02/2024",
        "1-2-24",
        "31.12.2020",
        "7/8/2021",
    ]

    for raw in date_conv_tests:
        try:
            print(f"{raw:15} -> {to_date(raw)}")
        except Exception as e:  # pylint: disable=W0718
            print(f"{raw:15} -> ERROR: {e}")

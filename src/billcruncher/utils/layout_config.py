"""Utilities to assist in configuring supplier bill layouts."""

import re
import subprocess
from pathlib import Path
from collections.abc import Generator

from billcruncher.main import process_bills, parse_bill
from billcruncher.parse.factory import MissingLayoutException
from billcruncher.io.extract import extract_pdf_text
from billcruncher.config import LOG_PARSER_FILE


def open_file_in_vscode(path: Path) -> None:
    """Open file in VS Code (WSL)."""

    with subprocess.Popen(["code", str(path.resolve())]):
        pass


def search_field_context(field_value: str, text: str, n_char: int = 30) -> list[str]:
    """Return text snippets around occurrences of a field value."""

    query_re = re.escape(field_value.lower())
    p = re.compile(rf".{{0,{n_char}}}{query_re}.{{0,{n_char}}}", re.DOTALL)
    return p.findall(text)


def refresh_parser_log(force: bool = False) -> None:
    """
    Clear the parser log and re-run bill processing.
    If `force=True`, all bills are re-parsed and cached data is overwritten.
    """

    if LOG_PARSER_FILE.exists():
        open_file_in_vscode(LOG_PARSER_FILE)
        with LOG_PARSER_FILE.open("w", encoding="utf8"):
            pass

    process_bills(force=force)


def find_no_layout_bill(supplier: str | None = None) -> Generator[tuple[Path, str]]:
    """Yield bills missing a layout, optionally filtered by supplier."""

    pat = re.compile(r"No layout for bill (.+?\.pdf)\n")
    with LOG_PARSER_FILE.open("r", encoding="utf8") as f:
        no_layout_bills = pat.findall(f.read())

    for bill_str in no_layout_bills:
        bill_path = Path(bill_str)
        try:
            parse_bill(bill_path)
        except MissingLayoutException:
            pdf_text = extract_pdf_text(bill_path)
            if supplier is None or supplier.lower() in pdf_text.lower():
                open_file_in_vscode(bill_path)
                yield bill_path, pdf_text

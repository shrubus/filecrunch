"""Utilities to assist in configuring supplier bill layouts."""

import re
import subprocess
from pathlib import Path
from collections.abc import Generator

from billcruncher.main import parse_bill
from billcruncher.parse.layout_selector import MissingLayoutException
from billcruncher.io.extract import extract_pdf_text
from billcruncher.config import DATA_RAW


def open_file_in_vscode(path: Path) -> None:
    """Open file in VS Code (WSL)."""

    with subprocess.Popen(["code", str(path.resolve())]):
        pass


def search_field_context(field_value: str, text: str, n_char: int = 30) -> list[str]:
    """Return text snippets around occurrences of a field value."""

    if not field_value or not text:
        return []

    query_re = re.escape(field_value.lower())
    p = re.compile(rf".{{0,{n_char}}}{query_re}.{{0,{n_char}}}", re.DOTALL)
    return p.findall(text)


def find_no_layout_bill(
    supplier: str | None = None, reparse: bool = False
) -> Generator[tuple[Path, str]]:
    """Yield bills missing a layout, optionally filtered by supplier."""

    for pdf_path in DATA_RAW.rglob("*.pdf"):
        try:
            parse_bill(pdf_path, force=reparse)
        except MissingLayoutException:
            pdf_text = extract_pdf_text(pdf_path)
            if supplier is None or supplier.lower() in pdf_text.lower():
                open_file_in_vscode(pdf_path)
                yield pdf_path, pdf_text

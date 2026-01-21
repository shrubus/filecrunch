"""Utility methods to configure new bill layouts"""

from pathlib import Path
from typing import Generator

from billcruncher.io.extract import extract_pdf_text
from billcruncher.parse.factory import BillParserFactory, MissingLayoutException


def config_bills(dir_path: Path) -> Generator[Path]:
    """
    Helper generator function to configure unseen bill layouts.
    Checks if layout exists for every pdf in input directory and subdirectories recursively,
    and returns path of the first file without
    """

    for file in dir_path.rglob("*.pdf"):
        pdf_text = extract_pdf_text(file)
        try:
            _ = BillParserFactory.get_parser(pdf_text)
        except MissingLayoutException:
            yield file

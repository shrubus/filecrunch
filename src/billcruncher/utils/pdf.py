"""Utilities to extract text, parse, and visualize bills' PDFs"""

from pathlib import Path
import subprocess
import unicodedata

import pdfplumber


def extract_pdf_text(pdf_path: str | Path) -> str:
    """
    Extracts all text from bill pdf into a single string.
    Returns lower case string.
    """

    pdf_path = Path(pdf_path)
    if not pdf_path.is_file() or pdf_path.suffix != ".pdf":
        return ""

    with pdfplumber.open(pdf_path) as pdf:
        txt = "\n".join(page.extract_text() or "" for page in pdf.pages).lower()

    normalized = "".join(
        c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn"
    )
    return normalized


def open_pdf(path: Path) -> None:
    """Open PDF in Windows from WSL)"""
    # Convert Linux path → Windows path
    win_path = (
        subprocess.check_output(["wslpath", "-w", str(path.resolve())]).decode().strip()
    )
    # Launch via Windows shell
    with subprocess.Popen(["cmd.exe", "/c", "start", "", win_path]):
        pass


def search_field_context(query: str | None, pdf_text: str, n_char: int) -> str | None:
    """Helper to find text envolving field to be extracted"""
    if query is None:
        return None

    try:
        idx = pdf_text.index(query)
    except ValueError:
        print("Not Found: type only field VALUE (exact numeric string, nothing else)")
        return None

    start = max(idx - n_char, 0)
    end = idx + len(query) + n_char
    return pdf_text[start:end]

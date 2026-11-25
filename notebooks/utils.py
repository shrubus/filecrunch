"""Utilities to assist in configuring supplier bill layouts."""

import re
import json
import subprocess
from typing import Any
from pathlib import Path
from collections.abc import Generator

from pydantic import BaseModel

from billcruncher.app.ingest_pipeline import _process_file
from billcruncher.parse import load_layouts
from billcruncher.parse.parser import MissingLayoutError
from billcruncher.parse.pdf_extract import extract_pdf_text, PdfReadingError
from billcruncher.domain.bills import layouts
from billcruncher.core.hash import gen_id
from billcruncher.core.text import is_word_in_text
from billcruncher.io.storage import FileRepo, DataRepo


def search_field_context(field_value: str, text: str, n_char: int = 30) -> list[str]:
    """Return text snippets around occurrences of a field value."""

    if not field_value or not text:
        return []

    query_re = re.escape(field_value.lower())
    p = re.compile(rf".{{0,{n_char}}}{query_re}.{{0,{n_char}}}", re.DOTALL)
    return p.findall(text)


def open_file_in_vscode(path: Path) -> None:
    """Open file in VS Code (WSL)."""

    with subprocess.Popen(["code", str(path.resolve())]):
        pass


def load_not_bills(env_data_root: Path) -> set[str]:
    """Load the set of file paths previously marked as not utility bills."""
    not_bills_file = env_data_root / "not_bills.json"
    env_data_root.mkdir(parents=True, exist_ok=True)
    if not not_bills_file.exists():
        not_bills_file.write_text("[]", encoding="utf8")
        return set()
    return set(json.loads(not_bills_file.read_text(encoding="utf8")))


def save_not_bills(not_bills: set[str], env_data_root: Path) -> None:
    """Persist the set of file paths marked as not utility bills."""
    not_bills_file = env_data_root / "not_bills.json"
    env_data_root.mkdir(parents=True, exist_ok=True)
    not_bills_file.write_text(json.dumps(sorted(not_bills), indent=2), encoding="utf8")


def prompt_is_bill(not_bills: set[str], pdf_path: Path, env_data_root: Path) -> bool:
    """Prompting user if bill should be saved in a list of PDF's that are not bills"""
    prompt = input("Is this PDF file a utility bill? (y/n)")
    if prompt.lower().startswith("n"):
        not_bills.add(str(pdf_path))
        save_not_bills(not_bills, env_data_root)
        print("Marked as not a bill")
        return False
    print()
    return True


def pprint_raw_data(raw_data: dict[str, Any]) -> None:
    """Pretty print raw data"""
    print(json.dumps(raw_data, indent=2))


def find_no_layout_bill[DataModel: BaseModel](  # pylint: disable=R0913, R0917
    src: Path,
    env_data_root: Path,
    file_repo: FileRepo,
    data_repo: DataRepo[DataModel],
    supplier: str | None = None,
    skip_suppliers: set[str] | None = None,
    reparse: bool = False,
) -> Generator[tuple[Path, str]]:
    """Yield bills missing a layout, optionally filtered by supplier."""

    not_bills = load_not_bills(env_data_root)

    if skip_suppliers is None:
        skip_suppliers = set()

    for pdf_path in src.rglob("*.pdf", case_sensitive=False):

        if str(pdf_path) in not_bills:
            continue

        # pass if already parsed
        bill_hash = gen_id(pdf_path)
        bill_json = env_data_root / f"{bill_hash}.json"
        if not reparse and bill_json.exists():
            continue

        # load pdf content
        try:
            pdf_text = extract_pdf_text(pdf_path)
        except PdfReadingError as exc:
            print(f"{exc.__class__.__name__}: {pdf_path.relative_to(src)}")
            open_file_in_vscode(pdf_path)
            prompt_is_bill(not_bills, pdf_path, env_data_root)
            continue

        # read only bills that belong to the passed supplier, if any
        if supplier and not is_word_in_text(supplier, pdf_text):
            continue

        # skip suppliers in list
        if any(is_word_in_text(s, pdf_text) for s in skip_suppliers):
            continue

        try:
            _process_file(
                file_path=pdf_path,
                file_repo=file_repo,
                data_repo=data_repo,
                build_id=gen_id,
                parser_registry=load_layouts(pkg=layouts),
                reparse=reparse,
            )

        except MissingLayoutError:

            open_file_in_vscode(pdf_path)
            if not prompt_is_bill(not_bills, pdf_path, env_data_root):
                continue
            yield pdf_path, pdf_text

        except Exception as exc:  # pylint: disable=broad-exception-caught
            print(f"{exc.__class__.__name__}: {exc} ({str(pdf_path)})")
            open_file_in_vscode(pdf_path)
            if not prompt_is_bill(not_bills, pdf_path, env_data_root):
                continue
            yield pdf_path, pdf_text
            continue

"""Utilities to manage bills' files"""

import shutil
from pathlib import Path

from billcruncher.parse.schema import BaseFields


def copy_bill_to_supplier_dir(file: Path, dst: Path, bill_info: BaseFields) -> Path:
    """Copy a bill into a supplier‑specific subdirectory inside the processed bills directory."""

    supplier_dirname = "_".join(bill_info.supplier.strip().split())

    supplier_dirpath = dst / supplier_dirname
    supplier_dirpath.mkdir(parents=True, exist_ok=True)

    target = supplier_dirpath / file.name
    shutil.copy2(file, target)

    return target

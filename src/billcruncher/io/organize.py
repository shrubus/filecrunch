"""Utilities to manage bills' files"""

import shutil
from pathlib import Path

from billcruncher.parse import BaseFields
from billcruncher.core.path import sanitize_filesystem_names
from billcruncher.core.hash import hash_pdf


def copy_bill_to_supplier_dir(file: Path, dst: Path, bill_info: BaseFields) -> Path:
    """Copy a bill into a supplier-specific subdirectory inside the processed bills directory."""

    supplier = sanitize_filesystem_names(bill_info.supplier, replace_spaces=True)
    acc_id = sanitize_filesystem_names(bill_info.acc_id, remove_spaces=True)
    year = bill_info.start.date().strftime("%Y")

    dirpath = dst / supplier / f"acc_{acc_id}" / year
    dirpath.mkdir(parents=True, exist_ok=True)

    date_start = bill_info.start.date().strftime("%Y%m%d")
    date_end = bill_info.end.date().strftime("%Y%m%d")
    file_id = hash_pdf(file)[:8]

    target = dirpath / f"{date_start}_{date_end}_{file_id}.pdf"
    shutil.copy2(file, target)

    return target

# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Projection of bill PDF files into a user home directory

This module handles writing processed bills into the
canonical workspace structure under that directory.
"""

from pathlib import Path
import shutil
import os

from pydantic import BaseModel

from filecrunch.core.hash import hash_file_content
from filecrunch.io.filesystem import project_directories, temporarily_writable
from filecrunch.core.path import sanitize_filesystem_name, FilesystemNameError

from .models import InvoiceModel


def project_file(*, file_path: Path, home_root: Path, record: BaseModel) -> Path:
    """
    Store a processed bill inside the user home directory.

    A supplier-, account-, and year-specific subdirectory is created under `dst`
    based on fields in `bill_info`. The bill is written into that subdirectory
    using the standard filename format: <start>_<end>_<hash>.pdf.

    Return the full path to the stored bill.
    """
    if not isinstance(record, InvoiceModel):
        raise TypeError(f"project_file expects InvoiceModel, got {type(record).__name__}")

    try:
        supplier = sanitize_filesystem_name(record.supplier, replace_spaces=True)
        acc_id = sanitize_filesystem_name(record.acc_id, remove_spaces=True)
    except FilesystemNameError as err:
        msg = (
            f"Invalid supplier '{record.supplier}' or account id '{record.acc_id}' "
            "for filesystem storage"
        )
        raise FilesystemNameError(msg) from err
    year = record.start.strftime("%Y")

    date_start = record.start.strftime("%Y%m%d")
    date_end = record.end.strftime("%Y%m%d")
    file_id = hash_file_content(file_path)[:8]

    dirpath = project_directories(Path(f"{supplier}/acc_{acc_id}/{year}"), into=home_root)

    target = dirpath / f"{date_start}_{date_end}_{file_id}.pdf"
    if target.exists():
        return target

    tmp = target.with_suffix(".tmp")
    with temporarily_writable(target.parent):
        shutil.copy2(file_path, tmp)
        os.replace(tmp, target)

    return target

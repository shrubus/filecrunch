# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Extraction of bundled domain sample data."""

from importlib.resources import files
from pathlib import Path
from types import ModuleType

from filecrunch.exceptions import UsageError

SAMPLE_DIR_PREFIX = "filecrunch-sample"
SAMPLE_GITIGNORE = "# created by filecrunch automatically\n*\n"


def load_data_sample(pkg: ModuleType | None, parent: Path, domain_name: str) -> Path:
    """Copy bundled sample files from ``pkg`` into a new directory under ``parent``."""

    if pkg is None:
        raise UsageError(f"No bundled sample data is available for domain {domain_name}")

    parent = parent.resolve()
    if not parent.is_dir():
        raise UsageError(f"Destination parent is not a directory: {parent}")

    target = parent / f"{SAMPLE_DIR_PREFIX}-{domain_name}"
    if target.exists():
        if not target.is_dir():
            raise UsageError(f"Target data sample path exists and is not a directory: {target}")
        if any(target.iterdir()):
            raise UsageError(f"Target data sample directory is not empty: {target}")

    target.mkdir(parents=True, exist_ok=True)

    copied = 0
    for item in files(pkg).iterdir():
        if not item.is_file() or item.name.startswith("."):
            continue
        if item.name.endswith((".py", ".pyc")):
            continue
        (target / item.name).write_bytes(item.read_bytes())
        copied += 1

    if copied == 0:
        raise UsageError(f"No bundled sample files were found for domain {domain_name}")

    (target / ".gitignore").write_text(SAMPLE_GITIGNORE, encoding="utf-8")
    return target

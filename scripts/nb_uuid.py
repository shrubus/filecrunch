# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Inspect and fix missing or malformed Jupyter notebook cell IDs

INSTALL as DEV CLI Application:

# pyproject.toml
packages = [ <other_packages>, {include = "scripts"}]
[tool.poetry.scripts]
nb-uuid = "scripts.git.nb_uuid:main"

# Requires:
nbformat

Usage:
nb-uuid inspect notebook.ipynb
nb-uuid fix notebook.ipynb

"""

import uuid
import sys
from pathlib import Path
from nbformat import read, write, NotebookNode


def is_valid_uuid(cid: str | None) -> bool:
    """Checks if cell ID is a valid uuid"""
    try:
        uuid.UUID(cid)
        return True
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def open_notebook(path: str) -> tuple[NotebookNode, Path]:
    """
    Open path and return notebook and path.
    Exit if file extension is wrong
    """
    nb_path = Path(path)
    if not nb_path.exists() or not nb_path.name.endswith(".ipynb"):
        print("Wrong file extension")
        sys.exit(1)
    with open(nb_path, encoding="utf8") as f:
        nb = read(f, as_version=4)
    return nb, nb_path


def fix(path: str) -> None:
    """Replace missing or malformed Jupyter notebook cell IDs"""

    nb, nb_path = open_notebook(path)
    for cell in nb.cells:
        cid = cell.get("id")
        if not is_valid_uuid(cid):
            cell["id"] = str(uuid.uuid4())

    with nb_path.open("w", encoding="utf8") as f:
        write(nb, f)


def inspect(path: str) -> None:
    """Inspect Jupyter notebook for missing or malformed cell IDs"""

    nb, nb_path = open_notebook(path)
    print(f"\nINSPECTING: {nb_path.name}\n")
    print(f"Invalid cell IDs\n{"=" * 20}")

    wrong_cids = [cid for cell in nb.cells if not is_valid_uuid(cid := cell.get("id"))]
    if wrong_cids:
        print(*[f"{n}: {cid}" for n, cid in enumerate(wrong_cids)], sep="\n")
    else:
        print("PASSED")
    print()


def main() -> None:
    """Function selector"""
    cmd = sys.argv[1]
    paths = sys.argv[2:]

    for path in paths:
        if cmd == "fix":
            fix(path)
        elif cmd == "inspect":
            inspect(path)
        else:
            print(f"Invalid command: {cmd}")
            sys.exit(1)


if __name__ == "__main__":
    main()

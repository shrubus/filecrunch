# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Apply the canonical FileCrunch license header to source files."""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

from .check import display_path, inspect_file, load_header, source_files


def write_atomic(path: Path, text: str) -> None:
    """Replace a file atomically while preserving its permission bits."""
    mode = stat.S_IMODE(path.stat().st_mode)
    descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temp_path = Path(temp_name)

    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.chmod(temp_path, mode)
        os.replace(temp_path, path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise


def main() -> int:
    """Apply the canonical header to every discovered source file."""
    header = load_header()
    states = [inspect_file(path, header) for path in source_files()]

    foreign = [state for state in states if state.status == "foreign"]
    if foreign:
        for state in foreign:
            print(f"FOREIGN   {display_path(state.path)}")
        print("\nRefusing to modify files with noncanonical copyright/license headers.")
        return 1

    changed = [state for state in states if state.status in {"missing", "malformed"}]
    for state in changed:
        if state.updated_text is None:
            raise RuntimeError(f"No updated text for {state.path}")
        write_atomic(state.path, state.updated_text)
        print(f"UPDATED   {display_path(state.path)}")

    if changed:
        print(f"\nUpdated {len(changed)} file(s).")
    else:
        print(f"License headers already OK: {len(states)} file(s).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

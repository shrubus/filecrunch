# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Check that source files carry the canonical FileCrunch license header."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

HEADER_PATH = Path(__file__).with_name("header.txt")
REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATTERNS = ("*.py", "*.sh")
ENCODING_PATTERN = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-_.a-zA-Z0-9]+")
HEADER_HINT_PATTERN = re.compile(
    r"SPDX-|\bcopyright\b|\blicen[cs]e\b|This file is part of",
    re.IGNORECASE,
)

HeaderStatus = Literal["ok", "missing", "malformed", "foreign"]


class LicenseHeaderError(RuntimeError):
    """Raised when a header or source file cannot be processed."""


@dataclass(frozen=True)
class FileState:
    """Representation of the file license validity"""

    path: Path
    status: HeaderStatus
    updated_text: str | None = None


def load_header(path: Path = HEADER_PATH) -> str:
    """Load the canonical license header."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        header = handle.read()

    if not header:
        raise LicenseHeaderError(f"{path} is empty")
    if any(not line.startswith("#") for line in header.splitlines()):
        raise LicenseHeaderError(f"{path} must contain only comment lines")

    return header


def source_files() -> list[Path]:
    """Return tracked and untracked non-ignored Python/shell source files."""
    result = subprocess.run(
        [
            "git",
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            *SOURCE_PATTERNS,
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )
    names = sorted(name for name in result.stdout.decode("utf-8").split("\0") if name)
    return [REPO_ROOT / name for name in names]


def read_text(path: Path) -> str:
    """Read a source file without newline translation."""
    with path.open("r", encoding="utf-8", newline="") as f:
        return f.read()


def split_prefix(text: str) -> tuple[str, str]:
    """Split off shebang, encoding cookie, and jupytext frontmatter."""
    lines = text.splitlines(keepends=True)
    index = 0

    if lines and lines[0].startswith("#!"):
        index = 1
    if index < len(lines) and ENCODING_PATTERN.match(lines[index]):
        index += 1

    if index < len(lines) and lines[index].strip() == "# ---":
        for closing_index in range(index + 1, len(lines)):
            if lines[closing_index].strip() == "# ---":
                index = closing_index + 1
                break

    return "".join(lines[:index]), "".join(lines[index:])


def compose(prefix: str, header: str, body: str) -> str:
    """Combine a file prefix, canonical header, and file body."""
    if body.startswith(header):
        body = body[len(header) :]
        if body.startswith("\n"):
            body = body[1:]

    separator = "" if not body or body.startswith("\n") else "\n"
    return prefix + header + separator + body


def has_header_lookalike(body: str) -> bool:
    """Return True when the leading comment block looks like a license header."""
    comments: list[str] = []

    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if not stripped.startswith("#"):
            break
        comments.append(line)

    return bool(HEADER_HINT_PATTERN.search("\n".join(comments)))


def inspect_file(path: Path, header: str) -> FileState:
    """Inspect one file and prepare updated text when needed."""
    text = read_text(path)
    prefix, body = split_prefix(text)

    if body.startswith(header):
        remainder = body[len(header) :]
        if not remainder or remainder.startswith("\n"):
            return FileState(path, "ok")
        return FileState(path, "malformed", compose(prefix, header, body))

    if has_header_lookalike(body):
        return FileState(path, "foreign")

    return FileState(path, "missing", compose(prefix, header, body))


def display_path(path: Path) -> str:
    """Return a repository-relative path when possible."""
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def main() -> int:
    """Run the read-only header check."""
    header = load_header()
    states = [inspect_file(path, header) for path in source_files()]
    problems = [state for state in states if state.status != "ok"]

    for state in problems:
        print(f"{state.status.upper():9} {display_path(state.path)}")

    if problems:
        print(f"\n{len(problems)} file(s) need attention.")
        return 1

    print(f"License headers OK: {len(states)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

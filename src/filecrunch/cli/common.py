# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Shared utilities for the FileCrunch CLI.
"""

import argparse  # pylint: disable=unused-import
from typing import Callable

from tqdm import tqdm

type SubParsersAction = "argparse._SubParsersAction[argparse.ArgumentParser]"


def make_progress_bar(total: int) -> Callable[[int], None]:
    """Return a tqdm-based progress callback that updates the bar to the given current index."""
    bar_format = "  {l_bar}{bar}| {n_fmt}/{total_fmt} [{remaining}]"
    tqdm_bar = tqdm(total=total, bar_format=bar_format, ncols=80)

    def progress_bar(current: int) -> None:
        tqdm_bar.n = current
        tqdm_bar.refresh()

    return progress_bar

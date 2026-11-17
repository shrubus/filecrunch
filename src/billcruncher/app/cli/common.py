"""
Shared utilities for the BillCruncher CLI.

Provides small helpers and conventions used across CLI commands to ensure
consistent argument handling, output behavior, and error reporting, without
embedding domain logic or mutating application state.
"""

import argparse
from typing import Callable

from tqdm import tqdm

from ..runtime import AppContext

type DomainType = "argparse._SubParsersAction[argparse.ArgumentParser]"
type CliAction[T] = Callable[[AppContext[T], argparse.Namespace], None]


def make_progress_bar(total: int) -> Callable[[int], None]:
    """Return a tqdm-based progress callback that updates the bar to the given current index."""
    bar_format = "  {l_bar}{bar}| {n_fmt}/{total_fmt} [{remaining}]"
    tqdm_bar = tqdm(total=total, bar_format=bar_format, ncols=80)

    def progress_bar(current: int) -> None:
        tqdm_bar.n = current
        tqdm_bar.refresh()

    return progress_bar

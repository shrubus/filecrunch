# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Logging utilities for configuring the FileCrunch application logger."""

from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("filecrunch")


def setup_logging(file: Path, debug: bool = False) -> None:
    """Attach a rotating file handler to `file` and configure log levels."""

    level = logging.DEBUG if debug else logging.INFO
    logger.setLevel(level)

    # Avoid duplicate handlers if setup_logging is called multiple times
    if logger.handlers:
        return

    formatter = logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")

    # Rotate at ~5MB, keep 3 backups
    handler = RotatingFileHandler(file, maxBytes=5_000_000, backupCount=3)
    handler.setLevel(level)
    handler.setFormatter(formatter)

    logger.addHandler(handler)

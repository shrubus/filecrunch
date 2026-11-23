"""Logging utilities for configuring the BillCruncher application logger."""

from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("billcruncher")


def setup_logging(file: Path, debug: bool = False) -> None:
    """Attach a rotating file handler under `log_dir` and configure log levels."""

    # Avoid duplicate handlers if setup_logging is called multiple times
    if logger.handlers:
        return

    formatter = logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")

    # Rotate at ~5MB, keep 3 backups
    handler = RotatingFileHandler(file, maxBytes=5_000_000, backupCount=3)
    handler.setLevel(logging.DEBUG if debug else logging.INFO)
    handler.setFormatter(formatter)

    logger.addHandler(handler)

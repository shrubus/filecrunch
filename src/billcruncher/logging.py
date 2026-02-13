"""Logging utilities for configuring the BillCruncher application logger."""

from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("billcruncher")


def setup_logging(log_dir: Path, filename: str, debug: bool = False) -> None:
    """Attach a rotating file handler under <state_root>/logs and configure log levels."""

    # Avoid duplicate handlers if setup_logging is called multiple times
    if logger.handlers:
        return

    log_file = log_dir / filename

    formatter = logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")

    # Rotate at ~5MB, keep 3 backups
    handler = RotatingFileHandler(log_file, maxBytes=5_000_000, backupCount=3)
    handler.setLevel(logging.DEBUG if debug else logging.INFO)
    handler.setFormatter(formatter)

    logger.addHandler(handler)

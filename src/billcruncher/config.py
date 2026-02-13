"""Configuration file"""

from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parents[2]

# billcruncher persistent internal state
STATE_ROOT = PROJ_ROOT / ".state"

# user-visible data files
DATA_DIR = PROJ_ROOT / "data"
DATA_SRC = DATA_DIR / "raw"
USER_DIR = DATA_DIR / "bills"
SAMPLE_DIR = DATA_DIR / "samples"

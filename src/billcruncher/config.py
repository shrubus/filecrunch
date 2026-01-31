"""Configuration file"""

from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = PROJ_ROOT / "bills" / "raw"
DATA_PROCESSED = PROJ_ROOT / "bills" / "processed"
DATA_DB = PROJ_ROOT / "bills" / "db"

LOG_DIR = PROJ_ROOT / "logs"
LOG_PARSER_FILE = PROJ_ROOT / "logs" / "parser.log"

NOT_BILLS = PROJ_ROOT / "bills" / ".state" / "not_bills.json"

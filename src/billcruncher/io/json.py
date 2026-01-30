"""Function to store/reconstruct parsed bill PDF data to/from JSON"""

import json
from pathlib import Path
from dataclasses import asdict

import pandas as pd

from billcruncher.parse.schema import BaseFields


def dump_to_json(
    *,
    bill_hash: str,
    raw_pdf: Path,
    processed_pdf: Path,
    bill_json: Path,
    bill_info: BaseFields,
) -> None:
    """Persist parsed bill information and metadata to JSON safely."""

    metadata = {
        "pdf_hash": bill_hash,
        "raw_path": str(raw_pdf),
        "processed_path": str(processed_pdf),
        "parsed_at": pd.Timestamp.now().isoformat(),
    }

    # Convert BaseFields dataclass to dict
    bill_dict = asdict(bill_info)
    bill_dict = {
        k: (v if not isinstance(v, pd.Timestamp) else v.isoformat())
        for k, v in bill_dict.items()
    }

    load = {"data": bill_dict, "metadata": metadata}

    bill_json.parent.mkdir(parents=True, exist_ok=True)
    with bill_json.open("w", encoding="utf-8") as fp:
        json.dump(load, fp, ensure_ascii=False, indent=2)


def load_from_json(bill_json: Path) -> BaseFields:
    """Load bill information and metadata from JSON"""
    with bill_json.open("r", encoding="utf-8") as fp:
        load = json.load(fp)

    return BaseFields.from_json(load["data"])

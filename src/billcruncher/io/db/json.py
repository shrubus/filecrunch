"""
JSON-backed bill storage backend.

Stores and retrieves bill metadata and parsed fields as JSON files under the
designated state root data directory.
"""

from pathlib import Path
import json
from dataclasses import asdict
from typing import cast, Any

import pandas as pd

from billcruncher.core.models import BaseFields

from ..fs_permissions import PathMode, temporarily_writable, initialize_dir
from .base import BaseBillRepo


class JsonBillRepo[T: BaseFields](BaseBillRepo[T]):
    """
    JSON-based implementation of BaseBillRepo.

    Each bill data is stored as a single JSON file named "<bill_id>.json" under
    the designated state_root data directory.
    """

    def __init__(
        self,
        path: Path,
        mode: PathMode = PathMode.READ,
        fields_type: type[T] | None = None,
    ):
        super().__init__(path, mode)
        self.db_root = initialize_dir(path / "json_db", mode)

        if fields_type is None:  # mypy ugliness
            fields_type = cast(type[T], BaseFields)
        self.fields_type: type[T] = fields_type

    def _path_for(self, bill_id: str) -> Path:
        """Return the filesystem path for the bill's JSON file."""
        return self.db_root / f"{bill_id}.json"

    def _normalize_fields(self, fields: T) -> dict[str, Any]:
        """Convert a fields object into a JSON-serializable dict."""
        raw = asdict(fields)
        return {
            key: (value.isoformat() if isinstance(value, pd.Timestamp) else value)
            for key, value in raw.items()
        }

    def dump(self, bill_id: str, data: T) -> None:
        """Write bill data and metadata to a JSON file."""

        metadata = {
            "pdf_hash": bill_id,
            "parsed_at": pd.Timestamp.now().isoformat(),
        }
        payload = {
            "data": self._normalize_fields(data),
            "metadata": metadata,
        }

        with temporarily_writable(self.db_root):
            json_path = self._path_for(bill_id)
            with json_path.open("w", encoding="utf-8") as fp:
                json.dump(payload, fp, ensure_ascii=False, indent=2)

    def load(self, bill_id: str) -> T | None:
        """Load bill information from JSON, returning None if missing."""
        json_path = self._path_for(bill_id)

        if not json_path.exists():
            return None

        with json_path.open("r", encoding="utf-8") as fp:
            payload = json.load(fp).get("data", {})

        return self.fields_type.from_json(payload)

    def exists(self, bill_id: str) -> bool:
        """Return True if the JSON file exists for bill_id."""
        return self._path_for(bill_id).exists()

    def list_ids(self) -> list[str]:
        """Return all bill_ids stored as JSON files."""
        if not self.db_root.exists():
            return []
        return [p.stem for p in self.db_root.glob("*.json")]

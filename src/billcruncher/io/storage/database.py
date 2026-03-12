"""
Specific database implementations of BaseDataRepo.
"""

from pathlib import Path
import json
from dataclasses import asdict
from typing import Any

import pandas as pd

from billcruncher.core.models import BaseFields

from ..fs_permissions import temporarily_writable
from .base import BaseDataRepo

FIELDS_REGISTRY: dict[str, type[BaseFields]] = {"BaseFields": BaseFields}


class JsonDataRepo(BaseDataRepo[BaseFields]):
    """
    /!\\ TEMPORARY /!\\
    
    JSON-based implementation of BaseBillRepo.
    """

    name = "json_db"

    def _path_for(self, file_id: str) -> Path:
        """Return the filesystem path for the bill's JSON file."""
        return self.path / f"{file_id}.json"

    def _normalize_fields(self, data: BaseFields) -> dict[str, Any]:
        """Convert a fields object into a JSON-serializable dict."""
        raw = asdict(data)
        return {
            key: (value.isoformat() if isinstance(value, pd.Timestamp) else value)
            for key, value in raw.items()
        }

    def _from_json(self, payload: dict[str, Any]) -> BaseFields:
        """Construct a BaseFields object from raw JSON field values."""
        data = payload["data"]
        metadata = payload["metadata"]
        fields_key = metadata["type"]
        try:
            fields_type = FIELDS_REGISTRY[fields_key]
        except KeyError as exc:
            raise ValueError(f"Unknown fields type: {fields_key}") from exc

        return fields_type(
            supplier=data["supplier"],
            acc_id=data["acc_id"],
            start=pd.Timestamp(data["start"]),
            end=pd.Timestamp(data["end"]),
            total=float(data["total"]),
            is_credit=bool(data["is_credit"]),
        )

    def dump(self, file_id: str, data: BaseFields) -> None:
        """Write bill data and metadata to a JSON file."""

        metadata = {
            "type": type(data).__name__,
            "pdf_hash": file_id,
            "parsed_at": pd.Timestamp.now().isoformat(),
        }
        payload = {
            "data": self._normalize_fields(data),
            "metadata": metadata,
        }

        with temporarily_writable(self.path):
            json_path = self._path_for(file_id)
            with json_path.open("w", encoding="utf-8") as fp:
                json.dump(payload, fp, ensure_ascii=False, indent=2)

    def load(self, file_id: str) -> BaseFields | None:
        """Load bill information from JSON, returning None if missing."""
        json_path = self._path_for(file_id)

        if not json_path.exists():
            return None

        with json_path.open("r", encoding="utf-8") as fp:
            payload = json.load(fp)

        return self._from_json(payload)

    def exists(self, file_id: str) -> bool:
        """Return True if the JSON file exists for bill_id."""
        return self._path_for(file_id).exists()

    def list_ids(self) -> list[str]:
        """Return all bill_ids stored as JSON files."""
        if not self.path.exists():
            return []
        return [p.stem for p in self.path.glob("*.json")]

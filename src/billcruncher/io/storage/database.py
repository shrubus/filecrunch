"""
Specific database implementations of BaseDataRepo.
"""

from pathlib import Path
import json

import pandas as pd

from billcruncher.core.models import BaseFields

from ..fs_permissions import temporarily_writable
from .base import BaseDataRepo


class JsonDataRepo[T: BaseFields](BaseDataRepo[T]):
    """
    /!\\ TEMPORARY /!\\
    
    JSON-based implementation of BaseBillRepo.
    """

    name = "json_db"

    def _path_for(self, file_id: str) -> Path:
        """Return the filesystem path for the bill's JSON file."""
        return self.path / f"{file_id}.json"

    def dump(self, file_id: str, data: T) -> None:
        """Write bill data and metadata to a JSON file."""

        metadata = {
            "type": type(data).__name__,
            "pdf_hash": file_id,
            "parsed_at": pd.Timestamp.now().isoformat(),
        }
        payload = {
            "data": self._model_cls.to_json(data),
            "metadata": metadata,
        }

        with temporarily_writable(self.path):
            json_path = self._path_for(file_id)
            with json_path.open("w", encoding="utf-8") as fp:
                json.dump(payload, fp, ensure_ascii=False, indent=2)

    def load(self, file_id: str) -> T | None:
        """Load bill information from JSON, returning None if missing."""
        json_path = self._path_for(file_id)

        if not json_path.exists():
            return None

        with json_path.open("r", encoding="utf-8") as fp:
            payload = json.load(fp)

        return self._model_cls.from_json(payload["data"])

    def exists(self, file_id: str) -> bool:
        """Return True if the JSON file exists for bill_id."""
        return self._path_for(file_id).exists()

    def list_ids(self) -> list[str]:
        """Return all bill_ids stored as JSON files."""
        if not self.path.exists():
            return []
        return [p.stem for p in self.path.glob("*.json")]

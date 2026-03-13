"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from dataclasses import dataclass, fields, asdict
from typing import get_origin, get_args, Self, Any
import types

import pandas as pd

from billcruncher import BillCruncherError


class MissingFieldException(BillCruncherError):
    """Exception raised if required fields are None"""


@dataclass
class BaseFields:
    """Schema definition for extracted base fields. All fields are required"""

    supplier: str
    acc_id: str
    start: pd.Timestamp
    end: pd.Timestamp
    total: float
    is_credit: bool

    def __post_init__(self) -> None:
        """
        Normalizes total for credit notes (should be negative).

        Enforce required fields based on type hints. A field is considered optional if its
        annotation includes None (T | None or Optional[T]). All non-optional fields must be
        populated; otherwise a MissingFieldException is raised.
        """
        self._normalize_credit_total()

        for f in fields(self):
            origin = get_origin(f.type)
            args = get_args(f.type)

            if origin is types.UnionType and type(None) in args:
                continue

            attr_value = getattr(self, f.name)
            if attr_value is None:
                raise MissingFieldException(f.name)

    def _normalize_credit_total(self) -> None:
        """Normalize credit notes to always have negative totals."""
        if self.is_credit:
            self.total = -abs(self.total) if self.total is not None else None

    @classmethod
    def to_json(cls, data: Self) -> dict[str, str | float | bool]:
        "Temporary: remove after building real database"
        return {
            key: value.isoformat() if isinstance(value, pd.Timestamp) else value
            for key, value in asdict(data).items()
        }

    @classmethod
    def from_json(cls, payload: dict[str, Any]) -> Self:
        "Temporary: remove after building real database"
        return cls(
            supplier=str(payload["supplier"]),
            acc_id=str(payload["acc_id"]),
            start=pd.Timestamp(payload["start"]),
            end=pd.Timestamp(payload["end"]),
            total=float(payload["total"]),
            is_credit=bool(payload["is_credit"]),
        )

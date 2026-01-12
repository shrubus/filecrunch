"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from dataclasses import dataclass, fields
from typing import get_origin, get_args
import types

# import pandas as pd


class MissingFieldException(BaseException):
    """Exception raised if required fields are None"""


@dataclass
class BaseFields:
    """Schema definition for extracted base fields. All fields are required"""

    account_number: str
    period_start: str  # pd.Timestamp
    period_end: str  # pd.Timestamp
    billing_total: str  # float

    def __post_init__(self):
        """
        Enforce required fields based on type hints.
        A field is considered optional if its annotation includes None (T | None or Optional[T]).
        All non-optional fields must be populated; otherwise a MissingFieldException is raised.
        """

        for f in fields(self):
            origin = get_origin(f.type)
            args = get_args(f.type)

            if origin is types.UnionType and type(None) in args:
                continue

            attr_value = getattr(self, f.name)
            if attr_value is None:
                raise MissingFieldException(f.name)

"""
Define output data models (schemas). The base model should define fields that are very general and
common across all suppliers. The supplier specific schemas should extend the base model.
"""

from dataclasses import dataclass

# import pandas as pd


@dataclass
class BaseFields:
    """Schema definition for extracted base fields."""

    account_number: any  # str
    period_start: any  # pd.Timestamp
    period_end: any  # pd.Timestamp
    billing_total: any  # float

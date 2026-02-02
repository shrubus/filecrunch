"""
Instructions:
    Replace "_Supplier" with <CapitalizedSupplierName>
    Change number and date converters if needed
    Complete regex patterns
    Change number and date regex patterns if need
    Remove the multiline string up to this point

Supplier-LAYOUT dependent parsing STRATEGIES.
"""

import pandas as pd

from billcruncher.parse.base import ConverterMap  # ,BaseBillParser
from billcruncher.parse.regex import pt


########################################################
#### STANDARD REGEX PATTERNS


########################################################
#### PARSING STRATEGIES


class _Supplier:  # pylint: disable=R0903
    """_Supplier general configuration"""

    supplier = "_Supplier"
    converters: ConverterMap = {float: pt.to_float, pd.Timestamp: pt.to_ddmmyyyy}


# class _SupplierInvoiceV1(_Supplier, BaseBillParser):
#     """Parser for _Supplier invoices"""

#     @property
#     def patterns(self) -> dict[str, str]:
#         return {
#             "acc_id": r"",
#             "start": rf"({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}",
#             "end": rf"{pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})",
#             "total": rf"({pt.RE_NUMBER})",
#         }


# class _SupplierCreditNoteV1(_Supplier, BaseBillParser):
#     """Parser for _Supplier credit notes"""

#     is_credit = True

#     @property
#     def patterns(self) -> dict[str, str]:
#         return {
#             "acc_id": r"",
#             "start": rf"({pt.RE_DDMMYYYY}) a {pt.RE_DDMMYYYY}",
#             "end": rf"{pt.RE_DDMMYYYY} a ({pt.RE_DDMMYYYY})",
#             "total": rf"({pt.RE_NUMBER})",
#         }

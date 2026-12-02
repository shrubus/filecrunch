# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.1
#   kernelspec:
#     display_name: .venv
#     language: python
#     name: python3
# ---
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

# %%
# %load_ext autoreload
# %autoreload 2

import pandas as pd
from matplotlib import pyplot as plt

from filecrunch.app.ingest_pipeline import process_files

# %%
# To re-parse all bills set reparse=True
bills: pd.DataFrame = process_files(reparse=False)

print("SUPPLIERS:")
print(*(f"\t{s}\n" for s in bills.supplier.unique()))

# %%
print("EXTRACTED: ")
(bills.count() / bills.shape[0]).map(lambda x: f"{x:.0%}")

# %%
bills.head()

# %%
bills.dtypes

# %%
bills.nunique()

# %%

bills.head()

# %%
bills.loc[bills.is_credit.astype(bool), ["total", "is_credit"]]

# %%
bills.groupby("supplier").size()

# %%
if not bills.empty:
    for (supplier, acc_id), data in bills.set_index(["supplier", "acc_id"]).groupby(
        level=["supplier", "acc_id"]
    ):
        data.sort_values(by="start").plot("start", "total")
        plt.suptitle(f"{supplier}: {acc_id}")

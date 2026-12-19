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

# pylint: disable=invalid-name

from pathlib import Path
from pprint import pp
from IPython.display import display

import filecrunch
from filecrunch.app.runtime import DomainPlugin, RuntimeConfig, bootstrap
from filecrunch.cli.state import (
    resolve_cli_config_root,
    resolve_cli_data_root,
    resolve_cli_state_root,
)
from filecrunch.domain.bills import InvoiceModel, InvoiceTable, layouts, project_file
from filecrunch.io import PathMode

from utils import find_no_layout_bill, search_field_context

rc = RuntimeConfig(
    app_name="filecrunch",
    env_data_root=resolve_cli_data_root(),
    env_config_root=resolve_cli_config_root(),
    env_state_root=resolve_cli_state_root(),
    user_home_path=Path.home(),
    user_home_name="filecrunch",
    mode=PathMode.READ,
)
domain_plugin = DomainPlugin(
    name="bills",
    model_cls=InvoiceModel,
    table_cls=InvoiceTable,
    file_ext="pdf",
    layouts_pkg=layouts,
    project_file=project_file,
)
ctx = bootstrap(rc, domain_plugin)

# %% [markdown]
# ### Layouts available

# %%
display([parser.__name__ for parser in ctx.parser_registry])

# %% [markdown]
# ### Create generator of bills without layout

# %%
src = Path(filecrunch.__file__).resolve().parents[2] / "data" / "raw"
suppliers = {
    "Indaqua",
    "Fidelidade",
    "Vodafone",
    "Digi",
    "EDP",
    "Lusitaniagas",
    "Nowo",
    "Repsol",
}

bill_gen = find_no_layout_bill(
    src=src,
    env_data_root=ctx.app_paths.data,
    file_repo=ctx.file_repo,
    data_repo=ctx.data_repo,
    supplier=None,
    reparse=False,
    skip_suppliers=None,
)

# %% [markdown]
# ### Config next bill

# %%
try:
    bill_path, bill_content = next(bill_gen)
except StopIteration:
    print("No remaining bills without layout")
    bill_content = None

# %%
if bill_content:
    try:
        from filecrunch.domain.bills.layouts import vodafone

        bill_parser = vodafone.VodafoneInvoiceV1(bill_content, bill_path)
        pp(bill_parser.parse())
        print(f"Parser is the correct bill layout: {bill_parser.is_match()}")
    except Exception as exc:  # pylint: disable = broad-exception-caught
        print(f"{exc.__class__.__name__}: {exc}")

# %%

if bill_content:
    acc_id = ""
    period = ""
    total = ""
    display(search_field_context(acc_id, text=bill_content, n_char=70))
    display(search_field_context(period, text=bill_content, n_char=20))
    display(search_field_context(total, text=bill_content, n_char=60))

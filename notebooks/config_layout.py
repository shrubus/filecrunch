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

# %%
# %load_ext autoreload 
# %autoreload 2

from billcruncher.utils.layout_config import find_no_layout_bill, search_field_context
from billcruncher.parse.registry import load_layouts

# %% [markdown]
# ### Layouts available

# %%
load_layouts()

# %% [markdown]
# ### Create generator of bills without layout

# %%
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

        from billcruncher.parse.layouts import repsol
        from pprint import pp 

        bill_parser = repsol.RepsolInvoiceV1(bill_content, bill_path)
        pp(bill_parser.parse())
        print(f"Parser is the correct bill layout: ({bill_parser.is_layout_of()}")

    except ImportError: 
        print("Create new layout")
    except Exception as e:
        print(f"{e.__class__.__name__}: {e}")

# %%
if bill_content: 
    acc_id = ""
    period = ""
    total = ""
    display(search_field_context(acc_id, text=bill_content, n_char=70))
    display(search_field_context(period, text=bill_content, n_char=20))
    display(search_field_context(total, text=bill_content, n_char=60))

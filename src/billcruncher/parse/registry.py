"""Module to construct a registry of all available bill layouts"""

import importlib
import pkgutil

from billcruncher.parse.base import BaseBillParser
from billcruncher.parse import layouts


def load_layouts() -> list[type[BaseBillParser]]:
    """Import all parser modules from layouts package and return all parser classes."""

    bill_parsers: list[type[BaseBillParser]] = []

    # auto-discover modules inside parse/layouts/
    for module_info in pkgutil.iter_modules(layouts.__path__):
        module = importlib.import_module(f"{layouts.__name__}.{module_info.name}")

        # collect parser classes
        for attr in module.__dict__.values():
            if (
                isinstance(attr, type)
                and issubclass(attr, BaseBillParser)
                and attr is not BaseBillParser
            ):
                bill_parsers.append(attr)

    return bill_parsers


# Load all parsers available for different bill layouts, when registry.py is imported
PARSER_REGISTRY = load_layouts()

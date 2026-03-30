"""Module to construct a registry of all available bill layouts"""

import importlib
import pkgutil
from types import ModuleType

from .base import BaseBillParser


def load_layouts(pkg: ModuleType) -> list[type[BaseBillParser]]:
    """Import all parser modules from layouts package and return all parser classes."""

    parser_registry: list[type[BaseBillParser]] = []

    # auto-discover modules inside parse/layouts/
    for module_info in pkgutil.iter_modules(pkg.__path__):
        module = importlib.import_module(f"{pkg.__name__}.{module_info.name}")

        # collect parser classes
        for attr in module.__dict__.values():
            if (
                isinstance(attr, type)
                and issubclass(attr, BaseBillParser)
                and attr is not BaseBillParser
            ):
                parser_registry.append(attr)

    return parser_registry

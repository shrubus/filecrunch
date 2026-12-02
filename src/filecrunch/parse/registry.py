# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""Module to construct a registry of all available file layouts"""

import importlib
import pkgutil
from types import ModuleType

from .base import BaseParser


def load_layouts(pkg: ModuleType) -> list[type[BaseParser]]:
    """Import all parser modules from layouts package and return all parser classes."""

    parser_registry: list[type[BaseParser]] = []

    # auto-discover layouts in package argument
    for module_info in pkgutil.iter_modules(pkg.__path__):
        module = importlib.import_module(f"{pkg.__name__}.{module_info.name}")

        # collect parser classes
        for attr in module.__dict__.values():
            if isinstance(attr, type) and issubclass(attr, BaseParser) and attr is not BaseParser:
                parser_registry.append(attr)

    return parser_registry

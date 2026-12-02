# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 Ricardo M. P. da Silva
#
# This file is part of FileCrunch.
# See the LICENSE file for the full license details.

"""
Entry point for running FileCrunch as a Python module.

This module allows the command `python -m filecrunch` to behave like the
CLI invocation by delegating execution to the CLI's main() function.
"""

from .cli.main import main

if __name__ == "__main__":
    main()

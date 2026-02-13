"""
Entry point for running BillCruncher as a Python module.

This module allows the command `python -m billcruncher` to behave like the
CLI invocation by delegating execution to the CLI's main() function.
"""

from .app.cli.main import main

if __name__ == "__main__":
    main()

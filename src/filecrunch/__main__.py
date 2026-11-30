"""
Entry point for running FileCrunch as a Python module.

This module allows the command `python -m filecrunch` to behave like the
CLI invocation by delegating execution to the CLI's main() function.
"""

from .cli.main import main

if __name__ == "__main__":
    main()

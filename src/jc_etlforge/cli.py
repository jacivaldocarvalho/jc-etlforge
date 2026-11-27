"""Command-line interface for jc-etlforge.

This module defines the ``jc-etlforge`` entry point. In Sprint 1 it only
exposes ``--version`` and a placeholder ``info`` command; pipeline execution
and plugin management arrive in later sprints.
"""

from __future__ import annotations

import click

from jc_etlforge import __version__


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="jc-etlforge")
def main() -> None:
    """jc-etlforge — a minimalist, plugin-driven ETL framework."""


@main.command()
def info() -> None:
    """Print basic environment and version information."""
    import platform
    import sys

    click.echo(f"jc-etlforge version: {__version__}")
    click.echo(f"Python: {sys.version.split()[0]}")
    click.echo(f"Platform: {platform.platform()}")


if __name__ == "__main__":  # pragma: no cover
    main()
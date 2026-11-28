"""Command-line interface for jc-etlforge.

Commands:
    info            Print version and environment info.
    run             Execute a pipeline from a YAML/JSON config.
    validate        Validate a pipeline config without executing it.
    plugins list    List transformers discovered via entry points.

Exit codes:
    0  Success.
    1  Unexpected error (not mapped).
    2  CLI usage error (bad argument) — set by click.
    3  ConfigurationError (bad config file, unknown component type).
    4  PipelineError (incomplete pipeline, unknown executor).
    5  PluginError (plugin failed to load or validate).
"""

from __future__ import annotations

import logging
import sys

import click

from jc_etlforge import __version__
from jc_etlforge.config import load_config
from jc_etlforge.core.exceptions import (
    ConfigurationError,
    ExecutionError,
    PipelineError,
    PluginError,
)
from jc_etlforge.core.pipeline import Pipeline
from jc_etlforge.plugins import list_plugins, load_plugins

EXIT_CONFIG = 3
EXIT_PIPELINE = 4
EXIT_PLUGIN = 5


def _setup_logging(verbose: bool, quiet: bool) -> None:
    level = logging.DEBUG if verbose else logging.ERROR if quiet else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="jc-etlforge")
def main() -> None:
    """jc-etlforge — a minimalist, plugin-driven ETL framework."""


@main.command()
def info() -> None:
    """Print basic environment and version information."""
    import platform

    click.echo(f"jc-etlforge version: {__version__}")
    click.echo(f"Python: {platform.python_version()}")
    click.echo(f"Platform: {platform.platform()}")


@main.command()
@click.argument("config_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--executor",
    type=click.Choice(["thread", "process"]),
    default="thread",
    show_default=True,
    help="Execution engine.",
)
@click.option(
    "--workers",
    type=int,
    default=1,
    show_default=True,
    help="Number of concurrent workers (1 = sequential).",
)
@click.option(
    "--retries",
    type=int,
    default=1,
    show_default=True,
    help="Total attempts per record when a transformer raises.",
)
@click.option(
    "--retry-backoff",
    type=float,
    default=0.1,
    show_default=True,
    help="Base backoff in seconds for retries.",
)
@click.option("--verbose", is_flag=True, help="Enable DEBUG logging.")
@click.option("--quiet", is_flag=True, help="Suppress INFO logging.")
def run(
    config_path: str,
    executor: str,
    workers: int,
    retries: int,
    retry_backoff: float,
    verbose: bool,
    quiet: bool,
) -> None:
    """Execute a pipeline described by CONFIG_PATH (YAML or JSON)."""
    _setup_logging(verbose, quiet)
    try:
        load_plugins()
        config = load_config(config_path)
        pipeline = Pipeline.from_config(config)
        pipeline.validate()
        with pipeline as ctx:
            pipeline.run(
                ctx,
                executor=executor,
                max_workers=workers,
                retries=retries,
                retry_backoff=retry_backoff,
            )
    except ConfigurationError as exc:
        click.echo(f"configuration error: {exc}", err=True)
        raise SystemExit(EXIT_CONFIG) from exc
    except PipelineError as exc:
        click.echo(f"pipeline error: {exc}", err=True)
        raise SystemExit(EXIT_PIPELINE) from exc
    except ExecutionError as exc:
        click.echo(f"execution error: {exc}", err=True)
        raise SystemExit(EXIT_PIPELINE) from exc
    except PluginError as exc:
        click.echo(f"plugin error: {exc}", err=True)
        raise SystemExit(EXIT_PLUGIN) from exc

    if not quiet:
        click.echo(f"pipeline {ctx.name!r} finished in {ctx.elapsed:.3f}s")
        for name, value in sorted(ctx.metrics.items()):
            click.echo(f"  {name}: {value}")


@main.command()
@click.argument("config_path", type=click.Path(exists=True, dir_okay=False))
@click.option("--verbose", is_flag=True, help="Enable DEBUG logging.")
@click.option("--quiet", is_flag=True, help="Suppress INFO logging.")
def validate(config_path: str, verbose: bool, quiet: bool) -> None:
    """Validate CONFIG_PATH without executing the pipeline."""
    _setup_logging(verbose, quiet)
    try:
        load_plugins()
        config = load_config(config_path)
        pipeline = Pipeline.from_config(config)
        pipeline.validate()
    except ConfigurationError as exc:
        click.echo(f"configuration error: {exc}", err=True)
        raise SystemExit(EXIT_CONFIG) from exc
    except PipelineError as exc:
        click.echo(f"pipeline error: {exc}", err=True)
        raise SystemExit(EXIT_PIPELINE) from exc
    except PluginError as exc:
        click.echo(f"plugin error: {exc}", err=True)
        raise SystemExit(EXIT_PLUGIN) from exc
    if not quiet:
        click.echo(f"config {config_path!r} is valid")


@main.group()
def plugins() -> None:
    """Manage and inspect plugins."""


@plugins.command("list")
@click.option("--verbose", is_flag=True, help="Enable DEBUG logging.")
@click.option("--quiet", is_flag=True, help="Suppress INFO logging.")
def plugins_list(verbose: bool, quiet: bool) -> None:
    """List transformers discovered via 'jc_etlforge.transformers'."""
    _setup_logging(verbose, quiet)
    try:
        load_plugins()
    except PluginError as exc:
        click.echo(f"plugin error: {exc}", err=True)
        raise SystemExit(EXIT_PLUGIN) from exc
    registry = list_plugins()
    if not registry:
        if not quiet:
            click.echo("No plugins registered.")
        return
    for name, cls in sorted(registry.items()):
        click.echo(f"{name}\t{cls.__module__}.{cls.__qualname__}")


if __name__ == "__main__":  # pragma: no cover
    main()

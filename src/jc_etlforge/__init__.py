"""jc-etlforge: a minimalist, plugin-driven ETL framework.

This package exposes the public API for building and running ETL pipelines
declaratively, with support for plugins, concurrency, and a CLI.
"""

from __future__ import annotations

from jc_etlforge.core import (
    Component,
    Pipeline,
    PipelineContext,
    Sink,
    Source,
    Transformer,
)

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "Component",
    "Pipeline",
    "PipelineContext",
    "Sink",
    "Source",
    "Transformer",
]
"""Core abstractions for jc-etlforge."""

from __future__ import annotations

from jc_etlforge.core.base import Component, Sink, Source, Transformer
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.exceptions import (
    ComponentError,
    ConfigurationError,
    EtlForgeError,
    PipelineError,
)
from jc_etlforge.core.pipeline import Pipeline

__all__ = [
    "Component",
    "ComponentError",
    "ConfigurationError",
    "EtlForgeError",
    "Pipeline",
    "PipelineContext",
    "PipelineError",
    "Sink",
    "Source",
    "Transformer",
]
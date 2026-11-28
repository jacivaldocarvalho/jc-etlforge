"""Core abstractions for jc-etlforge."""

from __future__ import annotations

from jc_etlforge.core.base import Component, Sink, Source, Transformer
from jc_etlforge.core.context import PipelineContext
from jc_etlforge.core.engine import (
    Executor,
    ProcessExecutor,
    ThreadedExecutor,
    with_retry,
)
from jc_etlforge.core.exceptions import (
    ComponentError,
    ConfigurationError,
    EtlForgeError,
    ExecutionError,
    PipelineError,
    PluginError,
    RetryExhaustedError,
)
from jc_etlforge.core.pipeline import Pipeline

__all__ = [
    "Component",
    "ComponentError",
    "ConfigurationError",
    "EtlForgeError",
    "ExecutionError",
    "Executor",
    "Pipeline",
    "PipelineContext",
    "PipelineError",
    "PluginError",
    "ProcessExecutor",
    "RetryExhaustedError",
    "Sink",
    "Source",
    "ThreadedExecutor",
    "Transformer",
    "with_retry",
]

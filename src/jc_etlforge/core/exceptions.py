"""Exception hierarchy for jc-etlforge.

All framework-specific errors derive from :class:`EtlForgeError` so callers
can catch a single base class without depending on internals.
"""

from __future__ import annotations


class EtlForgeError(Exception):
    """Base class for all jc-etlforge errors."""


class PipelineError(EtlForgeError):
    """Raised when a pipeline fails to build or execute."""


class ComponentError(EtlForgeError):
    """Raised when a Source, Transformer, or Sink fails."""


class ConfigurationError(EtlForgeError):
    """Raised when a pipeline configuration is invalid."""


class ExecutionError(EtlForgeError):
    """Raised when an execution engine fails (e.g. after retries)."""


class RetryExhaustedError(ExecutionError):
    """Raised when all retry attempts have failed.

    The original exception is available as ``__cause__``.
    """


class PluginError(EtlForgeError):
    """Raised when a plugin cannot be loaded, validated, or resolved."""

"""Shared execution context for pipelines.

The :class:`PipelineContext` is a context manager that carries configuration,
a logger, and a metrics bag through every component in a pipeline. It is the
single place where cross-cutting concerns live, keeping components small and
stateless where possible.
"""

from __future__ import annotations

import logging
import time
from collections import Counter
from dataclasses import dataclass, field
from types import TracebackType
from typing import Any


@dataclass
class PipelineContext:
    """State shared by all components of a pipeline run.

    Attributes:
        name: Human-readable pipeline name, used in logs and metrics.
        config: Arbitrary configuration mapping (e.g. loaded from YAML).
        logger: Logger used by components. Defaults to a module logger.
        metrics: Counter of named events (e.g. rows read, rows written).
        started_at: Monotonic timestamp captured on ``__enter__``.
    """

    name: str = "pipeline"
    config: dict[str, Any] = field(default_factory=dict)
    logger: logging.Logger = field(
        default_factory=lambda: logging.getLogger("jc_etlforge")
    )
    metrics: Counter[str] = field(default_factory=Counter)
    started_at: float | None = None

    def __enter__(self) -> PipelineContext:
        self.started_at = time.monotonic()
        self.logger.debug("context entered: %s", self.name)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        elapsed = self.elapsed
        if exc is not None:
            self.logger.error(
                "context exited with error after %.3fs: %s", elapsed, exc
            )
        else:
            self.logger.debug("context exited cleanly after %.3fs", elapsed)

    @property
    def elapsed(self) -> float:
        """Seconds elapsed since the context was entered."""
        if self.started_at is None:
            return 0.0
        return time.monotonic() - self.started_at

    def record(self, metric: str, value: int = 1) -> None:
        """Increment a named metric in the context."""
        self.metrics[metric] += value

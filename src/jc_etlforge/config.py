"""Configuration loading for the CLI.

Supports YAML (``.yaml``/``.yml``) and JSON (``.json``) files. The format
is chosen by extension so users don't need to pass a flag. Anything else
raises :class:`ConfigurationError` with a clear message.

This module is intentionally small: the shape of the pipeline config is
validated by :meth:`Pipeline.from_config`, not here. The loader only
handles I/O and parsing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from jc_etlforge.core.exceptions import ConfigurationError


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a pipeline config from a YAML or JSON file.

    Args:
        path: Path to the config file. Extension determines the parser.

    Returns:
        The parsed config as a dict.

    Raises:
        ConfigurationError: If the file is missing, unreadable, malformed,
            or has an unsupported extension.
    """
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigurationError(f"config file not found: {config_path}")

    suffix = config_path.suffix.lower()
    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigurationError(
            f"could not read config file {config_path}: {exc}"
        ) from exc

    if suffix in {".yaml", ".yml"}:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise ConfigurationError(
                f"invalid YAML in {config_path}: {exc}"
            ) from exc
    elif suffix == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConfigurationError(
                f"invalid JSON in {config_path}: {exc}"
            ) from exc
    else:
        raise ConfigurationError(
            f"unsupported config extension {suffix!r}; "
            f"expected .yaml, .yml, or .json"
        )

    if not isinstance(data, dict):
        raise ConfigurationError(
            f"config root must be a mapping, got {type(data).__name__}"
        )
    return data

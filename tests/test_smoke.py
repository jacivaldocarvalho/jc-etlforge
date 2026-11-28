"""Smoke tests: the package imports, exposes a version, and the CLI responds."""

from __future__ import annotations

from click.testing import CliRunner

import jc_etlforge
from jc_etlforge.cli import main


def test_version_is_exposed() -> None:
    assert isinstance(jc_etlforge.__version__, str)
    assert jc_etlforge.__version__.count(".") >= 1


def test_cli_version() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert jc_etlforge.__version__ in result.output


def test_cli_info() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["info"])
    assert result.exit_code == 0
    assert "jc-etlforge version" in result.output

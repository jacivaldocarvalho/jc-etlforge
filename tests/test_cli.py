"""Tests for the jc-etlforge CLI."""

from __future__ import annotations

import csv
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from jc_etlforge.cli import (
    EXIT_CONFIG,
    EXIT_PIPELINE,
    EXIT_PLUGIN,
    main,
)
from jc_etlforge.core.exceptions import PipelineError, PluginError

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# -- info ---------------------------------------------------------------


def test_info_reports_version_and_platform(runner: CliRunner) -> None:
    result = runner.invoke(main, ["info"])
    assert result.exit_code == 0
    assert "jc-etlforge version" in result.output
    assert "Python:" in result.output
    assert "Platform:" in result.output


# -- validate -----------------------------------------------------------


def test_validate_accepts_valid_yaml(runner: CliRunner) -> None:
    result = runner.invoke(main, ["validate", str(FIXTURES / "pipeline_valid.yaml")])
    assert result.exit_code == 0, result.output
    assert "is valid" in result.output


def test_validate_accepts_valid_json(runner: CliRunner) -> None:
    result = runner.invoke(main, ["validate", str(FIXTURES / "pipeline_valid.json")])
    assert result.exit_code == 0, result.output


def test_validate_rejects_unknown_component(runner: CliRunner) -> None:
    result = runner.invoke(main, ["validate", str(FIXTURES / "pipeline_invalid.yaml")])
    assert result.exit_code == EXIT_CONFIG
    assert "configuration error" in result.output


def test_validate_rejects_missing_file(runner: CliRunner) -> None:
    result = runner.invoke(main, ["validate", "/nonexistent/nope.yaml"])
    # click validates Path(exists=True) before our code, so exit code is 2.
    assert result.exit_code == 2


def test_validate_quiet_suppresses_success_message(
    runner: CliRunner,
) -> None:
    result = runner.invoke(main, ["validate", str(FIXTURES / "pipeline_valid.yaml"), "--quiet"])
    assert result.exit_code == 0
    assert "is valid" not in result.output


# -- run ----------------------------------------------------------------


def test_run_executes_pipeline_and_prints_metrics(runner: CliRunner, tmp_path: Path) -> None:
    out = tmp_path / "out.csv"
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        f"""
name: cli-run
source:
  type: JsonSource
  path: {FIXTURES / "in.json"}
sink:
  type: CsvSink
  path: {out}
  fields: [id, name, email]
""",
        encoding="utf-8",
    )

    result = runner.invoke(main, ["run", str(config)])
    assert result.exit_code == 0, result.output
    assert "finished in" in result.output
    assert "rows.read: 3" in result.output
    assert "rows.written: 3" in result.output

    with out.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 3


def test_run_supports_process_executor(runner: CliRunner, tmp_path: Path) -> None:
    out = tmp_path / "out.csv"
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        f"""
name: cli-process
source:
  type: JsonSource
  path: {FIXTURES / "in.json"}
sink:
  type: CsvSink
  path: {out}
  fields: [id, name, email]
""",
        encoding="utf-8",
    )

    result = runner.invoke(main, ["run", str(config), "--executor", "process", "--workers", "2"])
    assert result.exit_code == 0, result.output


def test_run_quiet_suppresses_metrics(runner: CliRunner, tmp_path: Path) -> None:
    out = tmp_path / "out.csv"
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        f"""
name: cli-quiet
source:
  type: JsonSource
  path: {FIXTURES / "in.json"}
sink:
  type: CsvSink
  path: {out}
  fields: [id, name, email]
""",
        encoding="utf-8",
    )

    result = runner.invoke(main, ["run", str(config), "--quiet"])
    assert result.exit_code == 0
    assert "finished in" not in result.output


def test_run_reports_config_error(runner: CliRunner) -> None:
    result = runner.invoke(main, ["run", str(FIXTURES / "pipeline_invalid.yaml")])
    assert result.exit_code == EXIT_CONFIG
    assert "configuration error" in result.output


def test_run_reports_pipeline_error(runner: CliRunner, tmp_path: Path) -> None:
    """Map PipelineError raised by Pipeline.run to exit code 4.

    We mock Pipeline.run because the CLI cannot otherwise produce a
    PipelineError: click.Choice blocks unknown executors, and
    Pipeline.from_config validates the composition. The point of this
    test is the exception -> exit-code mapping, not the error path
    itself (covered in test_pipeline.py).
    """
    out = tmp_path / "out.csv"
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        f"""
name: cli-pipeline-error
source:
  type: JsonSource
  path: {FIXTURES / "in.json"}
sink:
  type: CsvSink
  path: {out}
  fields: [id, name, email]
""",
        encoding="utf-8",
    )

    with patch(
        "jc_etlforge.cli.Pipeline.run",
        side_effect=PipelineError("simulated pipeline failure"),
    ):
        result = runner.invoke(main, ["run", str(config)])

    assert result.exit_code == EXIT_PIPELINE
    assert "pipeline error" in result.output


# -- plugins ------------------------------------------------------------


def test_plugins_list_when_empty(runner: CliRunner) -> None:
    from jc_etlforge.plugins import clear_registry

    clear_registry()
    try:
        result = runner.invoke(main, ["plugins", "list"])
        assert result.exit_code == 0
        assert "No plugins registered." in result.output
    finally:
        clear_registry()


def test_plugins_list_with_registered_plugin(runner: CliRunner) -> None:
    from jc_etlforge.plugins import clear_registry, register_plugin
    from tests.helpers import DummyTransformer

    clear_registry()
    register_plugin("dummy", DummyTransformer)
    try:
        result = runner.invoke(main, ["plugins", "list"])
        assert result.exit_code == 0
        assert "dummy" in result.output
    finally:
        clear_registry()


def test_plugins_list_reports_plugin_error(runner: CliRunner) -> None:
    """Map PluginError raised by load_plugins to exit code 5."""
    with patch(
        "jc_etlforge.cli.load_plugins",
        side_effect=PluginError("simulated plugin failure"),
    ):
        result = runner.invoke(main, ["plugins", "list"])

    assert result.exit_code == EXIT_PLUGIN
    assert "plugin error" in result.output


def test_run_resolves_entry_point_plugins(runner: CliRunner, tmp_path: Path, monkeypatch) -> None:
    """`run` must call load_plugins() so entry-point plugins resolve.

    Without this, a pipeline using a plugin transformer fails with
    "unknown transformer type '<name>'" even when the plugin is
    installed and `plugins list` shows it.
    """
    from jc_etlforge.core.base import Transformer
    from jc_etlforge.plugins import clear_registry, register_plugin

    class _Dummy(Transformer):
        def process(self, record, context):
            return record

    clear_registry()
    try:

        def fake_load_plugins(*args, **kwargs):
            register_plugin("dummy", _Dummy)

        monkeypatch.setattr("jc_etlforge.cli.load_plugins", fake_load_plugins)

        out = tmp_path / "out.csv"
        config = tmp_path / "pipeline.yaml"
        config.write_text(
            f"""
name: plugin-run
source:
  type: JsonSource
  path: {FIXTURES / "in.json"}
transformers:
  - type: dummy
sink:
  type: CsvSink
  path: {out}
  fields: [id, name, email]
""",
            encoding="utf-8",
        )

        result = runner.invoke(main, ["run", str(config)])
        assert result.exit_code == 0, result.output
        assert out.exists()
    finally:
        clear_registry()

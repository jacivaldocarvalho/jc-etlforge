# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.7.1] — 2026-11-28

### Fixed

- `jc-etlforge run` and `jc-etlforge validate` now call `load_plugins()`
  before `Pipeline.from_config()`. Previously, a pipeline using an
  entry-point plugin failed with `unknown transformer type '<name>'`
  even when the plugin was installed and `jc-etlforge plugins list`
  showed it. The registry was only populated by the `plugins list`
  command; `run` and `validate` never triggered discovery.
- `run` now maps `ExecutionError` (including `RetryExhaustedError`) to
  exit code 4 instead of letting it escape as an unmapped exception.
- `validate` now maps `PluginError` to exit code 5.

### Tests

- Added `test_run_resolves_entry_point_plugins`, which fails if `run`
  does not call `load_plugins()` before `from_config()`.

## [0.7.0]

### Added

- Installable example plugins for title casing and type conversion.

## [0.6.0] - 2026-11-27

### Added

- YAML and JSON pipeline configuration, `run` and `validate` commands, and `plugins list`.

### Fixed

- Plugin test entry points now return classes as real entry points do.

## [0.5.0] - 2026-11-27

### Added

- Transformer discovery through entry points and declarative `Pipeline.from_config`.
- Plugin and configuration exceptions.

## [0.4.0] - 2026-11-27

### Added

- Thread and process executors, retries with backoff, and execution exceptions.

## [0.3.0] - 2026-11-27

### Added

- JSON, CSV, and positional file sources and sinks; regex, rename, and filter transformers.

## [0.2.0] - 2026-11-27

### Added

- Source, transformer, sink, context, and pipeline abstractions.

### Changed

- Minimum supported Python version raised to 3.10.
- Packaging switched to the SPDX MIT license expression.

## [0.1.0] - 2026-11-27

### Added

- Project packaging, CLI skeleton, basic CI, and smoke tests.

[Unreleased]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.7.0...HEAD
[0.7.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/jacivaldocarvalho/jc-etlforge/releases/tag/v0.1.0
[0.7.1]: https://github.com/jacivaldocarvalho/jc-etlforge/compare/v0.7.0...v0.7.1

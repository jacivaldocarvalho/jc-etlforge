# 0005 — Config format and exit codes

- **Status:** Accepted
- **Date:** 2026-11-27
- **Deciders:** project maintainer

## Context

The CLI needs to:

1. Accept pipeline definitions from a file (so they can be versioned and
   reviewed).
2. Signal success and failure in a way that shell scripts and CI can
   branch on.

Two questions: *which format?* and *which exit codes?*

## Decision

### Config format

Support **YAML and JSON**, chosen by file extension:

- `.yaml` / `.yml` → `yaml.safe_load`
- `.json` → `json.loads`
- anything else → `ConfigurationError`

`yaml.safe_load` (not `yaml.load`) is mandatory: `load` executes
arbitrary code from untrusted input.

The root must be a mapping. Structural validation (required keys,
component types) is delegated to `Pipeline.from_config`, not to the
loader.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Unmapped exception (should not happen; bug) |
| 2 | CLI usage error (reserved by `click`) |
| 3 | `ConfigurationError` (bad config file, unknown component) |
| 4 | `PipelineError` / `ExecutionError` (pipeline failed) |
| 5 | `PluginError` (plugin failed to load or validate) |

Domain codes start at 3 because 1 and 2 are already claimed by
"unknown error" and "usage error".

## Consequences

### Positive

- YAML is the most readable format for nested config; JSON is the
  easiest to generate programmatically. Supporting both costs ~10 lines.
- Distinct exit codes let scripts distinguish "fix your config" (3)
  from "the pipeline broke" (4) from "a plugin is missing" (5).
- `yaml.safe_load` eliminates a well-known RCE vector.

### Negative

- `click` reserves 2 for usage errors. Users who expect "all domain
  errors are 1" will be surprised. Documented in `cli.py` and here.
- Extension-based dispatch is magic. A `.yaml` file containing JSON
  works (YAML is a superset); a `.json` file containing YAML does not.
  This is acceptable: the extension is a contract.
- Paths inside the config are resolved relative to the **current
  working directory**, not the config file. This is a known sharp edge;
  a future ADR may change it.

### Neutral

- No format auto-detection. Extension is the contract.
- No schema file (JSON Schema, Pydantic). The config shape is small
  enough that hand-written validation in `from_config` is clearer.

## Alternatives considered

- **YAML only.** Rejected: JSON is the natural output of many tools
  (jq, APIs, notebooks).
- **JSON only.** Rejected: YAML is much more readable for nested
  config, which is the common case.
- **TOML.** Rejected: `pyproject.toml` already uses TOML; adding it to
  pipeline config would confuse the two.
- **Exit code 1 for all domain errors.** Rejected: scripts cannot
  distinguish "my config is wrong" from "the pipeline failed".
- **Exit codes 10, 20, 30.** Rejected: unnecessarily far from the
  conventional 0–5 range; some shells and CI systems treat large codes
  specially.

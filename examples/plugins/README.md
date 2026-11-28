# Example transformers

`titlecase` shows a simple string edit; `cast` shows configurable type conversion and error handling. Both return a new record.

```bash
pip install -e examples/plugins/jc_etlforge_example_plugin
jc-etlforge plugins list
```

Expected entries:

```text
cast      jc_etlforge_example_plugin.CastTransformer
titlecase jc_etlforge_example_plugin.TitleCaseTransformer
```

```yaml
source: {type: JsonSource, path: data/in.json}
transformers:
  - {type: cast, field: age, to: int, on_error: "null"}
  - {type: titlecase, field: name, missing: skip}
sink: {type: JsonSink, path: data/out.json}
```

## Write your own

1. Create an independent Python package with a `pyproject.toml`.
2. Subclass `Transformer` and implement `process(record, context)`.
3. Register the class under `[project.entry-points."jc_etlforge.transformers"]`.
4. Install the package and check `jc-etlforge plugins list`.

# `backends/neuralyzer/` — Neuralyzer CLI Backend (`schema_version: 2`)

This package integrates the native cross-platform **Neuralyzer** CLI (`DataManagerPipelineRunner`) with Snakemake and/or DVC workflows without duplicating JSON rendering logic in Python.

## Directory Layout

```text
backends/neuralyzer/
├── runner.py                           # Native CLI wrappers (--var, --validate, --describe-io, .env discovery)
└── templates/
    ├── example_pipeline.json           # Starter schema_version: 2 + native Parquet template
    └── pipelines/
        └── example_curvature.json      # Reusable TransformsV2 sub-pipeline
```

## Binary Discovery (`.env` Default)

`resolve_neuralyzer_runner()` locates `DataManagerPipelineRunner` in strict precedence order:

1. Explicit `--neuralyzer-runner` CLI argument
2. `NEURALYZER_RUNNER` shell environment variable (or `uv run --env-file .env`)
3. `NEURALYZER_RUNNER` entry in git-ignored repo-root `.env` (managed by `uv run python scripts/setup_env.py`)
4. `DataManagerPipelineRunner` or `DataManagerPipelineRunner.exe` on `PATH`

## Key Capabilities

- **Native CLI Variables & Provenance:** Pass session overrides directly via `--var key=value`, `--params-file`, `--output-dir`, and `--emit-resolved-json` (which embeds `neuralyzer_version`, `git_sha`, and baked relative paths so the emitted JSON re-runs standalone).
- **Zero-I/O Static Validation (`--validate --json`):** Every top-level template under `templates/` declares `"schema_version": 2`. Validate checked-in templates in milliseconds without needing experimental data via `validate_neuralyzer_pipeline(..., allow_unbound_vars=True)`.
- **Single-Source-of-Truth I/O (`--describe-io`):** Query `describe_neuralyzer_io()` or the LRU-cached `cached_describe_neuralyzer_io()` in Snakemake rules and DVC dependency-sync tests so Neuralyzer itself reports all data inputs, nested `pipelines/*.json` sub-pipelines, and outputs.
- **Native Parquet Saves:** Prefer `"format": "parquet"` (`"compression": "Snappy"`) with relative `saves[].path` resolved against `--output-dir` to avoid intermediate CSV truncation and parsing overhead.

## Testing

```bash
# Always-on unit tests (never require the binary)
uv run pytest tests/backends/neuralyzer

# Include live binary --validate & --describe-io tests when NEURALYZER_RUNNER is configured
uv run pytest tests/backends/neuralyzer -m neuralyzer_e2e
```

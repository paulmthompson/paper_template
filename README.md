# `paper_template`

Reusable **Copier** template and **centralized architecture handbook** for my scientific publication repositories (`uv`, Snakemake, optional DVC, Neuralyzer CLI, 3-layer Matplotlib figures, and strict `ruff` / `ty` / `pytest` hygiene).

## Quick Start

### Bootstrap a New Paper Repository

Because `uv` is installed, you do not need to install Copier globally — run it directly via `uvx`:

```bash
# From GitHub (recommended once tagged, e.g. v0.1.0)
uvx copier copy --trust gh:paulmthompson/paper_template ./my_paper_repo
```

For local prototyping against an uncommitted working tree:

```bash
uvx copier copy --trust --vcs-ref=HEAD /home/wanglab/Programs/paper_template ./my_paper_repo
```

> **Note:** `--trust` is required so Copier can run post-copy setup tasks (`uv sync`, `scripts/setup_env.py`, and optional `dvc init` + `build_params.py`). Machine-local data paths and `.env` tool locations are prompted by `scripts/setup_env.py` (with visible typing, Tab-completion, and quote/space cleanup) rather than Copier, so they are never masked as passwords or committed to `.copier-answers.yml`.

### Pull Template Updates into an Existing Repository

When shared infrastructure improves in `paper_template` (for example `tests/conftest.py`, `figures/styles/figure_style.py`, `scripts/setup_env.py`, or section `README.md` guides), update any generated repo with:

```bash
cd my_paper_repo
uvx copier update --trust --defaults
```

*(Omit `--defaults` if you want to re-run the questionnaire and change a saved toggle, such as enabling DVC or Neuralyzer later.)*

Project-owned starter files (`README.md`, `dvc.yaml`, `data/sessions.csv`) are listed in `_skip_if_exists` so updates do not clobber your manuscript work.

---

## Centralized Architecture Handbook (`docs/`)

The `docs/` directory at the root of this repository is a Quarto (`.qmd`) website handbook organized by audience—starting with accessible conceptual guides and separating out external tool backends and technical developer notes:

| Section | Document | Scope |
| :--- | :--- | :--- |
| **Overview** | [docs/architecture_overview.qmd](docs/architecture_overview.qmd) | Plain-language overview of raw vs. collaborative data, experiment spreadsheets, local result caching, workflow automation, and Figure-Driven Development |
| **Overview** | [docs/figure_architecture.qmd](docs/figure_architecture.qmd) | Three-layer figure separation (`figures/` → `workflow/figures/components/` → `workflow/figures/<fig_id>/`), modular `figure_options.yaml`, and **diagnostics overlays** |
| **Backends** | [docs/backends/index.qmd](docs/backends/index.qmd) | Composable external backends overview and shared five-part contract |
| **Backends** | [docs/backends/neuralyzer.qmd](docs/backends/neuralyzer.qmd) | Neuralyzer CLI (`DataManagerPipelineRunner`) V2 `commands`, JSON templates, and cached table post-processing |
| **Backends** | [docs/backends/r.qmd](docs/backends/r.qmd) | Base R backend (`Rscript` discovery, Python↔R Parquet handoff, `testthat`) |
| **Backends** | [docs/backends/stan.qmd](docs/backends/stan.qmd) | Stan Strategy Pattern (`stan_registry.yaml`, `model_strategy.R`, single-compile Snakemake rules, cached PSIS-LOO diagnostics; builds on R) |
| **Backends** | [docs/backends/moose.qmd](docs/backends/moose.qmd) | MOOSE C++/MPI simulations (`moose.smk`, physical unit hygiene, TestHarness `gold/` baselines) |
| **Developer Notes** | [docs/developer_notes/workflow_orchestration.qmd](docs/developer_notes/workflow_orchestration.qmd) | Snakemake-only vs. DVC + Snakemake trade-offs, Snakemake 9 rerun triggers, Parquet caching, and `build_params.py` |
| **Developer Notes** | [docs/developer_notes/cross_platform_tips.qmd](docs/developer_notes/cross_platform_tips.qmd) | Windows 8,191-char CLI limit (`--manifest` / `path_manifest.py`), directory junctions vs. symlinks, WSL Arial font registration |
| **Developer Notes** | [docs/developer_notes/conda_isolation.qmd](docs/developer_notes/conda_isolation.qmd) | Subshell conda-environment isolation (`scripts/in_<env>_env.sh`) for conda-bound tools |
| **Developer Notes** | [docs/developer_notes/testing_and_quality.qmd](docs/developer_notes/testing_and_quality.qmd) | `uv`, `ruff`, `ty`, `snakefmt`, and the `tests/conftest.py` temp-only write guard |

To render the handbook to a browsable HTML website locally with Quarto:

```bash
quarto render docs
```

### Continuous Integration & GitHub Pages

- **Template CI ([.github/workflows/test-template.yml](.github/workflows/test-template.yml)):** Runs on `ubuntu-latest` and `windows-latest` across `minimal`, `default`, and `full` Copier profiles via [.github/scripts/verify_template.py](.github/scripts/verify_template.py) (`ruff`, `ty`, `pytest`, `snakefmt`, `snakemake`, `dvc`, symlink/junction checks, and secret-leak checks).
- **Quarto Website ([.github/workflows/docs.yml](.github/workflows/docs.yml)):** Builds `docs/` on every PR and deploys to GitHub Pages on pushes to `main`. Enable once in GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.

---

## What Generated Repositories Receive

- **Core (always):**
  - `pyproject.toml` (`uv`, Python `>=3.13`, Snakemake `>=9`, `ruff` with line-length 100 & NumPy docstrings, `ty`, `pytest`, `snakefmt`)
  - `.gitignore` & `AGENTS.md` (tailored to enabled toggles)
  - `Snakefile` + `workflow/profiles/default/config.yaml`
  - `<core_package>/path_manifest.py` (Windows 8191-char CLI-limit-safe line manifests)
  - `figures/styles/figure_style.py` (`FigureStyleOptions`, `DiagnosticsOverlayOptions`, WSL Arial registration, `pdf.fonttype = 42`, log-tick & placeholder helpers)
  - Optional runnable 3-layer example (`example_signal` + `example_figure` with `style`, `diagnostics`, `examples`, `plot_defaults`, `layout`)
  - `tests/conftest.py` (session-wide temp-only write guard via `sys.addaudithook` + PyArrow write guard + Matplotlib `Agg` teardown)
  - Interleaved section `README.md` guides (`data/`, `figures/`, `workflow/`, `tests/`, and `dvc_pipeline/` when enabled)
- **Phase 1 Optional Toggles:**
  - `use_external_symlinks` (`data/external/{local,gdrive}` + cross-platform `scripts/setup_env.py`)
  - `use_dvc` (`dvc.yaml`, starter `data/sessions.csv`, `dvc_pipeline/build_params.py`)
  - `use_neuralyzer` (`backends/neuralyzer/runner.py` with native `--var`/`--validate`/`--describe-io`, `"schema_version": 2` Parquet starter template, and zero-binary + `@pytest.mark.neuralyzer_e2e` tests)
- **Phase 2 Planned Backends** *(documented in `docs/` now)*:
  - Composable `backends/` toggles for `r`, `stan` (depends on `r`), `moose`, and generic conda-isolated tool wrappers.

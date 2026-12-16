"""Thin wrappers for invoking ``DataManagerPipelineRunner`` with native CLI flags.

Supports ``schema_version: 2`` templates, native ``--var`` / ``--params-file`` /
``--output-dir`` / ``--emit-resolved-json`` execution, zero-I/O ``--validate --json``,
and ``--describe-io`` manifest introspection for Snakemake and DVC workflows.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
_RUNNER_NAMES = ("DataManagerPipelineRunner", "DataManagerPipelineRunner.exe")
_DEFAULT_DOTENV_PATH = Path(__file__).resolve().parents[2] / ".env"


@dataclass(frozen=True)
class NeuralyzerValidationResult:
    """Structured result from ``DataManagerPipelineRunner --validate --json``."""

    valid: bool
    schema_version: int
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    missing_vars: tuple[str, ...]
    returncode: int


@dataclass(frozen=True)
class NeuralyzerIODescription:
    """Machine-readable I/O manifest returned by ``DataManagerPipelineRunner --describe-io``."""

    neuralyzer_version: str
    git_sha: str
    schema_version: int
    valid: bool
    inputs: tuple[Path, ...]
    outputs: tuple[Path, ...]
    missing_vars: tuple[str, ...]
    dynamic_io: bool
    dynamic_patterns: tuple[str, ...]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


def _read_dotenv_var(key: str, dotenv_path: Path = _DEFAULT_DOTENV_PATH) -> str | None:
    """Read a single ``KEY=VALUE`` entry from a machine-local ``.env`` file."""
    if not dotenv_path.is_file():
        return None
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        found_key, _, raw_val = line.partition("=")
        if found_key.strip() != key:
            continue
        val = raw_val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        return val or None
    return None


def resolve_neuralyzer_runner(
    runner: str | Path | None = None,
    *,
    dotenv_path: Path = _DEFAULT_DOTENV_PATH,
) -> Path:
    """Resolve the native cross-platform ``DataManagerPipelineRunner`` executable.

    Resolution order:
    1. Explicit ``runner`` argument (``--neuralyzer-runner``).
    2. ``NEURALYZER_RUNNER`` environment variable (shell or ``uv run --env-file .env``).
    3. ``NEURALYZER_RUNNER`` entry in repo-root ``.env`` (managed by ``scripts/setup_env.py``).
    4. ``DataManagerPipelineRunner`` or ``DataManagerPipelineRunner.exe`` on ``PATH``.
    """
    candidates: list[str | Path] = []
    if runner is not None:
        candidates.append(runner)
    env_runner = os.environ.get("NEURALYZER_RUNNER")
    if env_runner:
        candidates.append(env_runner)
    dotenv_runner = _read_dotenv_var("NEURALYZER_RUNNER", dotenv_path=dotenv_path)
    if dotenv_runner:
        candidates.append(dotenv_runner)

    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            return path
        msg = f"Neuralyzer runner does not exist: {path}"
        raise FileNotFoundError(msg)

    for name in _RUNNER_NAMES:
        from_path = shutil.which(name)
        if from_path is not None:
            return Path(from_path)

    msg = (
        "Could not find DataManagerPipelineRunner on PATH. "
        "Set NEURALYZER_RUNNER in .env (via scripts/setup_env.py), in your environment, "
        "or pass --neuralyzer-runner."
    )
    raise FileNotFoundError(msg)


def get_neuralyzer_version(
    runner: str | Path | None = None,
    *,
    dotenv_path: Path = _DEFAULT_DOTENV_PATH,
) -> dict[str, str]:
    """Query ``DataManagerPipelineRunner --version --json`` for provenance metadata."""
    resolved = resolve_neuralyzer_runner(runner, dotenv_path=dotenv_path)
    proc = subprocess.run(
        [str(resolved), "--version", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    if not isinstance(payload, dict):
        msg = "Expected JSON object from --version --json"
        raise ValueError(msg)
    return {str(k): str(v) for k, v in payload.items()}


def _append_var_flags(cmd: list[str], variables: Mapping[str, str | int | float] | None) -> None:
    """Append repeatable ``--var key=value`` flags in deterministic key order."""
    if not variables:
        return
    for key, value in variables.items():
        cmd.extend(["--var", f"{key}={value}"])


def build_runner_command(
    runner: Path,
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path,
    emit_resolved_json: str | Path | None = None,
    params_file: str | Path | None = None,
    allow_unbound_vars: bool = False,
) -> list[str]:
    """Assemble ``DataManagerPipelineRunner`` execution CLI arguments."""
    cmd = [
        str(runner),
        "--pipeline",
        str(Path(template_path)),
        "--output-dir",
        str(Path(output_dir).resolve()),
    ]
    if params_file is not None:
        cmd.extend(["--params-file", str(Path(params_file).resolve())])
    if emit_resolved_json is not None:
        cmd.extend(["--emit-resolved-json", str(Path(emit_resolved_json).resolve())])
    if allow_unbound_vars:
        cmd.append("--allow-unbound-vars")
    _append_var_flags(cmd, variables)
    return cmd


def run_neuralyzer_pipeline(
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path,
    emit_resolved_json: str | Path | None = None,
    params_file: str | Path | None = None,
    allow_unbound_vars: bool = False,
    runner: str | Path | None = None,
    dotenv_path: Path = _DEFAULT_DOTENV_PATH,
    dry_run: bool = False,
) -> list[str]:
    """Execute (or return the planned argv for) a Neuralyzer pipeline template."""
    runner_path = (
        Path(runner)
        if dry_run and runner is not None
        else Path("DataManagerPipelineRunner")
        if dry_run
        else resolve_neuralyzer_runner(runner, dotenv_path=dotenv_path)
    )
    cmd = build_runner_command(
        runner_path,
        template_path,
        variables,
        output_dir=output_dir,
        emit_resolved_json=emit_resolved_json,
        params_file=params_file,
        allow_unbound_vars=allow_unbound_vars,
    )
    if not dry_run:
        subprocess.run(cmd, check=True)
    return cmd


def build_validate_command(
    runner: Path,
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path | None = None,
    allow_unbound_vars: bool = False,
) -> list[str]:
    """Assemble ``DataManagerPipelineRunner --validate --json`` CLI arguments."""
    cmd = [
        str(runner),
        "--validate",
        "--json",
        "--pipeline",
        str(Path(template_path)),
    ]
    if output_dir is not None:
        cmd.extend(["--output-dir", str(Path(output_dir).resolve())])
    if allow_unbound_vars:
        cmd.append("--allow-unbound-vars")
    _append_var_flags(cmd, variables)
    return cmd


def validate_neuralyzer_pipeline(
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path | None = None,
    runner: str | Path | None = None,
    dotenv_path: Path = _DEFAULT_DOTENV_PATH,
    allow_unbound_vars: bool = False,
    check: bool = True,
) -> NeuralyzerValidationResult:
    """Run zero-I/O static validation via ``DataManagerPipelineRunner --validate --json``."""
    resolved = resolve_neuralyzer_runner(runner, dotenv_path=dotenv_path)
    cmd = build_validate_command(
        resolved,
        template_path,
        variables,
        output_dir=output_dir,
        allow_unbound_vars=allow_unbound_vars,
    )
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if not proc.stdout.strip():
        msg = (
            f"DataManagerPipelineRunner --validate --json produced empty stdout "
            f"(exit={proc.returncode}, stderr={proc.stderr.strip()!r})"
        )
        raise ValueError(msg)
    payload = json.loads(proc.stdout)
    if not isinstance(payload, dict):
        msg = "Expected JSON object from --validate --json"
        raise ValueError(msg)

    result = NeuralyzerValidationResult(
        valid=bool(payload.get("valid", False)),
        schema_version=int(payload.get("schema_version", 1)),
        errors=tuple(str(e) for e in payload.get("errors", [])),
        warnings=tuple(str(w) for w in payload.get("warnings", [])),
        missing_vars=tuple(str(v) for v in payload.get("missing_vars", [])),
        returncode=proc.returncode,
    )
    if check and (proc.returncode != 0 or not result.valid):
        details = "; ".join(result.errors) or f"missing_vars={list(result.missing_vars)}"
        msg = (
            f"Neuralyzer --validate failed for {template_path} (exit={proc.returncode}): {details}"
        )
        raise ValueError(msg)
    return result


def build_describe_io_command(
    runner: Path,
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path,
    allow_unbound_vars: bool = False,
) -> list[str]:
    """Assemble ``DataManagerPipelineRunner --describe-io`` CLI arguments."""
    cmd = [
        str(runner),
        "--describe-io",
        "--pipeline",
        str(Path(template_path)),
        "--output-dir",
        str(Path(output_dir).resolve()),
    ]
    if allow_unbound_vars:
        cmd.append("--allow-unbound-vars")
    _append_var_flags(cmd, variables)
    return cmd


def describe_neuralyzer_io(
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path,
    runner: str | Path | None = None,
    dotenv_path: Path = _DEFAULT_DOTENV_PATH,
    allow_unbound_vars: bool = False,
    check: bool = True,
) -> NeuralyzerIODescription:
    """Query ``DataManagerPipelineRunner --describe-io`` and parse its JSON manifest."""
    resolved = resolve_neuralyzer_runner(runner, dotenv_path=dotenv_path)
    cmd = build_describe_io_command(
        resolved,
        template_path,
        variables,
        output_dir=output_dir,
        allow_unbound_vars=allow_unbound_vars,
    )
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if not proc.stdout.strip():
        msg = (
            f"DataManagerPipelineRunner --describe-io produced empty stdout "
            f"(exit={proc.returncode}, stderr={proc.stderr.strip()!r})"
        )
        raise ValueError(msg)
    payload = json.loads(proc.stdout)
    if not isinstance(payload, dict):
        msg = "Expected JSON object from --describe-io"
        raise ValueError(msg)

    desc = NeuralyzerIODescription(
        neuralyzer_version=str(payload.get("neuralyzer_version", "")),
        git_sha=str(payload.get("git_sha", "")),
        schema_version=int(payload.get("schema_version", 1)),
        valid=bool(payload.get("valid", False)),
        inputs=tuple(Path(str(p)) for p in payload.get("inputs", [])),
        outputs=tuple(Path(str(p)) for p in payload.get("outputs", [])),
        missing_vars=tuple(str(v) for v in payload.get("missing_vars", [])),
        dynamic_io=bool(payload.get("dynamic_io", False)),
        dynamic_patterns=tuple(str(p) for p in payload.get("dynamic_patterns", [])),
        errors=tuple(str(e) for e in payload.get("errors", [])),
        warnings=tuple(str(w) for w in payload.get("warnings", [])),
    )
    if check and (proc.returncode != 0 or not desc.valid):
        details = "; ".join(desc.errors) or f"missing_vars={list(desc.missing_vars)}"
        msg = (
            f"Neuralyzer --describe-io failed for {template_path} "
            f"(exit={proc.returncode}): {details}"
        )
        raise ValueError(msg)
    return desc


@lru_cache(maxsize=256)
def _cached_describe_io_keyed(
    template_str: str,
    vars_items: tuple[tuple[str, str], ...],
    output_dir_str: str,
    runner_str: str | None,
) -> NeuralyzerIODescription:
    return describe_neuralyzer_io(
        Path(template_str),
        dict(vars_items),
        output_dir=Path(output_dir_str),
        runner=runner_str,
    )


def cached_describe_neuralyzer_io(
    template_path: str | Path,
    variables: Mapping[str, str | int | float] | None = None,
    *,
    output_dir: str | Path,
    runner: str | Path | None = None,
) -> NeuralyzerIODescription:
    """Return an LRU-cached ``--describe-io`` manifest for Snakemake rule helpers.

    Caches manifests per ``(template, sorted_vars, output_dir, runner)`` tuple so
    Snakemake ``input:`` and ``output:`` functions only invoke Neuralyzer once per
    rule instance.
    """
    sorted_vars = tuple(sorted((str(k), str(v)) for k, v in (variables or {}).items()))
    return _cached_describe_io_keyed(
        str(Path(template_path).resolve()),
        sorted_vars,
        str(Path(output_dir).resolve()),
        str(Path(runner).resolve()) if runner is not None else None,
    )


def clear_describe_io_cache() -> None:
    """Clear the cache used by :func:`cached_describe_neuralyzer_io`."""
    _cached_describe_io_keyed.cache_clear()

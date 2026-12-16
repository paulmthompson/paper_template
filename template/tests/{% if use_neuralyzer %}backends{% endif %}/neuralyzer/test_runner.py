"""Zero-binary unit tests for ``backends.neuralyzer.runner``."""

from __future__ import annotations

from pathlib import Path

import pytest

from backends.neuralyzer.runner import (
    DEFAULT_TEMPLATE_DIR,
    NeuralyzerIODescription,
    build_describe_io_command,
    build_runner_command,
    build_validate_command,
    cached_describe_neuralyzer_io,
    clear_describe_io_cache,
    resolve_neuralyzer_runner,
    run_neuralyzer_pipeline,
)


def test_build_runner_validate_and_describe_io_commands(tmp_path: Path) -> None:
    runner = tmp_path / "DataManagerPipelineRunner"
    template = DEFAULT_TEMPLATE_DIR / "example_pipeline.json"
    out_dir = tmp_path / "out"
    emitted = out_dir / "rendered_pipeline.json"
    variables = {"repo_root": "/repo", "experiment": "EXP1", "animal": "M001", "session": "0718_1"}

    run_cmd = build_runner_command(
        runner,
        template,
        variables,
        output_dir=out_dir,
        emit_resolved_json=emitted,
    )
    assert run_cmd[:5] == [
        str(runner),
        "--pipeline",
        str(template),
        "--output-dir",
        str(out_dir.resolve()),
    ]
    assert "--emit-resolved-json" in run_cmd
    assert "session=0718_1" in run_cmd

    dry_cmd = run_neuralyzer_pipeline(template, variables, output_dir=out_dir, dry_run=True)
    assert dry_cmd[0] == "DataManagerPipelineRunner"
    assert "--var" in dry_cmd

    val_cmd = build_validate_command(runner, template, allow_unbound_vars=True)
    assert val_cmd[:4] == [str(runner), "--validate", "--json", "--pipeline"]
    assert "--allow-unbound-vars" in val_cmd

    io_cmd = build_describe_io_command(runner, template, variables, output_dir=out_dir)
    assert io_cmd[:4] == [str(runner), "--describe-io", "--pipeline", str(template)]


def test_resolve_neuralyzer_runner_precedence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    explicit_runner = tmp_path / "explicit_runner"
    env_runner = tmp_path / "env_runner"
    dotenv_runner = tmp_path / "dotenv_runner"
    for candidate in (explicit_runner, env_runner, dotenv_runner):
        candidate.write_text("#!/bin/sh\n", encoding="utf-8")

    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text(f'NEURALYZER_RUNNER="{dotenv_runner}"\n', encoding="utf-8")

    monkeypatch.delenv("NEURALYZER_RUNNER", raising=False)
    monkeypatch.setattr("backends.neuralyzer.runner.shutil.which", lambda _name: None)

    assert resolve_neuralyzer_runner(explicit_runner, dotenv_path=dotenv_file) == explicit_runner

    monkeypatch.setenv("NEURALYZER_RUNNER", str(env_runner))
    assert resolve_neuralyzer_runner(dotenv_path=dotenv_file) == env_runner

    monkeypatch.delenv("NEURALYZER_RUNNER")
    assert resolve_neuralyzer_runner(dotenv_path=dotenv_file) == dotenv_runner

    with pytest.raises(FileNotFoundError, match="DataManagerPipelineRunner"):
        resolve_neuralyzer_runner(dotenv_path=tmp_path / "missing.env")


def test_cached_describe_neuralyzer_io_deduplicates_calls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_describe_io_cache()
    calls = 0

    def _fake_describe(
        template_path: Path,
        variables: dict[str, str],
        *,
        output_dir: Path,
        runner: str | None = None,
    ) -> NeuralyzerIODescription:
        nonlocal calls
        _ = (template_path, variables, runner)
        calls += 1
        return NeuralyzerIODescription(
            neuralyzer_version="0.5.0",
            git_sha="deadbeef",
            schema_version=2,
            valid=True,
            inputs=(tmp_path / "in.csv",),
            outputs=(output_dir / "curvature.parquet",),
            missing_vars=(),
            dynamic_io=False,
            dynamic_patterns=(),
            errors=(),
            warnings=(),
        )

    monkeypatch.setattr("backends.neuralyzer.runner.describe_neuralyzer_io", _fake_describe)
    template = DEFAULT_TEMPLATE_DIR / "example_pipeline.json"
    out_dir = tmp_path / "out"

    first = cached_describe_neuralyzer_io(
        template,
        {"b": "2", "a": "1"},
        output_dir=out_dir,
    )
    second = cached_describe_neuralyzer_io(
        template,
        {"a": "1", "b": "2"},
        output_dir=out_dir,
    )
    assert first == second
    assert calls == 1
    clear_describe_io_cache()

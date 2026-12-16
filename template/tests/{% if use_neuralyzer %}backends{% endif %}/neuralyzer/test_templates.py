"""Schema and optional live-binary validation tests for Neuralyzer templates."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backends.neuralyzer.runner import (
    DEFAULT_TEMPLATE_DIR,
    describe_neuralyzer_io,
    resolve_neuralyzer_runner,
    validate_neuralyzer_pipeline,
)

_TOP_LEVEL_TEMPLATES = sorted(DEFAULT_TEMPLATE_DIR.glob("*.json"))


def _require_neuralyzer_runner() -> Path:
    """Return resolved runner path or skip when binary is unavailable."""
    try:
        return resolve_neuralyzer_runner()
    except FileNotFoundError as exc:
        pytest.skip(str(exc))


def test_all_checked_in_templates_declare_schema_version_two() -> None:
    assert _TOP_LEVEL_TEMPLATES, f"No templates found under {DEFAULT_TEMPLATE_DIR}"
    for template_path in _TOP_LEVEL_TEMPLATES:
        data = json.loads(template_path.read_text(encoding="utf-8"))
        assert data.get("schema_version") == 2, (
            f"{template_path.name} must declare schema_version == 2"
        )


@pytest.mark.neuralyzer_e2e
@pytest.mark.parametrize(
    "template_path",
    _TOP_LEVEL_TEMPLATES,
    ids=[p.name for p in _TOP_LEVEL_TEMPLATES],
)
def test_checked_in_templates_validate_with_allow_unbound_vars(template_path: Path) -> None:
    runner = _require_neuralyzer_runner()
    result = validate_neuralyzer_pipeline(
        template_path,
        runner=runner,
        allow_unbound_vars=True,
    )
    assert result.valid is True
    assert result.schema_version == 2
    assert result.errors == ()


@pytest.mark.neuralyzer_e2e
def test_example_pipeline_validates_and_describes_io_zero_io(tmp_path: Path) -> None:
    runner = _require_neuralyzer_runner()
    template = DEFAULT_TEMPLATE_DIR / "example_pipeline.json"
    out_dir = tmp_path / "nonexistent_out"
    variables = {
        "repo_root": (tmp_path / "nonexistent_repo").as_posix(),
        "experiment": "DEMO",
        "animal": "M001",
        "session": "0718_1",
    }

    desc = describe_neuralyzer_io(
        template,
        variables,
        output_dir=out_dir,
        runner=runner,
    )
    assert desc.valid is True
    assert desc.schema_version == 2
    assert desc.missing_vars == ()
    assert not out_dir.exists(), "--describe-io must not create output_dir"
    assert any(p.name == "example_curvature.json" for p in desc.inputs)
    assert any(p.name == "curvature.parquet" for p in desc.outputs)

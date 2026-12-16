"""Unit tests for DVC ledger-to-params.yaml generation."""

from __future__ import annotations

from pathlib import Path

import yaml

from dvc_pipeline.build_params import sessions_from_ledger, write_params_yaml


def test_sessions_from_ledger_filters_include_and_sorts(tmp_path: Path) -> None:
    ledger = tmp_path / "sessions.csv"
    ledger.write_text(
        "Experiment,Animal,Session,Pipeline_Status\n"
        "EXP1,M002,0718_1,Include\n"
        "EXP1,M001,0102_3,Include\n"
        "EXP1,M003,0901_1,Exclude\n",
        encoding="utf-8",
    )

    sessions = sessions_from_ledger(ledger)
    assert sessions == [
        {"experiment": "EXP1", "animal": "M001", "session": "0102_3"},
        {"experiment": "EXP1", "animal": "M002", "session": "0718_1"},
    ]


def test_write_params_yaml_quotes_digit_ids_and_preserves_extra_keys(tmp_path: Path) -> None:
    ledger = tmp_path / "sessions.csv"
    ledger.write_text(
        "Experiment,Animal,Session,Pipeline_Status\nEXP1,M001,0718_1,Include\n",
        encoding="utf-8",
    )
    params_path = tmp_path / "params.yaml"
    params_path.write_text("custom_override: keep_me\n", encoding="utf-8")

    write_params_yaml(ledger_path=ledger, output_path=params_path)

    raw_text = params_path.read_text(encoding="utf-8")
    assert "'0718_1'" in raw_text

    parsed = yaml.safe_load(raw_text)
    assert parsed["custom_override"] == "keep_me"
    assert parsed["sessions"] == [{"experiment": "EXP1", "animal": "M001", "session": "0718_1"}]

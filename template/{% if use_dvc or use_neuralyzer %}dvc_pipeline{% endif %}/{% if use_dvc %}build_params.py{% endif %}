"""Build ``params.yaml`` for DVC and Snakemake from checked-in session ledgers."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

# Keys regenerated from checked-in ledgers; any other top-level keys in an
# existing ``params.yaml`` (for example machine-local tool overrides) are preserved.
_PRODUCED_PARAM_KEYS = frozenset({"sessions"})


def safe_string_representer(dumper: yaml.SafeDumper, data: str) -> yaml.ScalarNode:
    """Quote strings that start with a digit (e.g., ``0718_1``).

    Prevents YAML parsers from stripping leading zeros or interpreting
    underscore-separated digits as numeric literals.
    """
    style = "'" if data and data[0].isdigit() else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


class _SafeQuotedDumper(yaml.SafeDumper):
    """YAML SafeDumper subclass quoting digit-leading string scalars."""


_SafeQuotedDumper.add_representer(str, safe_string_representer)


def sessions_from_ledger(ledger_path: Path) -> list[dict[str, str]]:
    """Load included session rows from a checked-in CSV ledger.

    Parameters
    ----------
    ledger_path
        Path to a CSV containing ``Experiment``, ``Animal``, ``Session``, and
        ``Pipeline_Status`` columns.

    Returns
    -------
    list[dict[str, str]]
        Sorted deduplicated session records with ``Pipeline_Status == "Include"``.
    """
    if not ledger_path.is_file():
        return []

    df = pd.read_csv(
        ledger_path,
        dtype={
            "Experiment": str,
            "Animal": str,
            "Session": str,
            "Pipeline_Status": str,
        },
    )
    required = {"Experiment", "Animal", "Session", "Pipeline_Status"}
    missing = required - set(df.columns)
    if missing:
        msg = f"Ledger {ledger_path} is missing required columns: {sorted(missing)}"
        raise ValueError(msg)

    status = df["Pipeline_Status"].fillna("").astype(str).str.strip()
    valid = df.loc[status == "Include", ["Experiment", "Animal", "Session"]].copy()
    if valid.empty:
        return []

    normalized = (
        valid.assign(
            experiment=lambda d: d["Experiment"].fillna("").astype(str).str.strip(),
            animal=lambda d: d["Animal"].fillna("").astype(str).str.strip(),
            session=lambda d: d["Session"].fillna("").astype(str).str.strip(),
        )[["experiment", "animal", "session"]]
        .drop_duplicates()
        .sort_values(["experiment", "animal", "session"])
        .reset_index(drop=True)
    )
    return [
        {
            "experiment": str(row["experiment"]),
            "animal": str(row["animal"]),
            "session": str(row["session"]),
        }
        for row in normalized.to_dict(orient="records")
    ]


def write_params_yaml(
    *,
    ledger_path: Path = Path("data/sessions.csv"),
    output_path: Path = Path("params.yaml"),
) -> dict[str, Any]:
    """Generate ``params.yaml`` while preserving non-ledger top-level keys.

    Parameters
    ----------
    ledger_path
        Checked-in CSV ledger path.
    output_path
        Destination ``params.yaml`` path.

    Returns
    -------
    dict[str, Any]
        Full mapping written to ``output_path``.
    """
    params_dict: dict[str, Any] = {
        "sessions": sessions_from_ledger(ledger_path),
    }
    if output_path.exists():
        existing = yaml.safe_load(output_path.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            params_dict.update({k: v for k, v in existing.items() if k not in _PRODUCED_PARAM_KEYS})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as stream:
        yaml.dump(
            params_dict,
            stream,
            Dumper=_SafeQuotedDumper,
            default_flow_style=False,
            sort_keys=False,
        )
    return params_dict


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for ``build_params.py``."""
    parser = argparse.ArgumentParser(description="Build params.yaml from data/sessions.csv.")
    parser.add_argument(
        "--ledger",
        type=Path,
        default=Path("data/sessions.csv"),
        help="Input ledger CSV path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("params.yaml"),
        help="Output params.yaml path.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """CLI entry point for building ``params.yaml``."""
    args = build_parser().parse_args(argv)
    write_params_yaml(ledger_path=args.ledger, output_path=args.output)


if __name__ == "__main__":
    main()

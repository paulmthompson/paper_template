"""Cross-platform CI harness verifying Copier template profiles on Linux & Windows."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]

_PROFILES: dict[str, dict[str, str]] = {
    "minimal": {
        "project_name": "minimal_paper",
        "project_slug": "minimal-paper",
        "core_package": "neuro_core",
        "use_external_symlinks": "false",
        "use_dvc": "false",
        "use_neuralyzer": "false",
        "include_example_figure": "false",
    },
    "default": {
        "project_name": "default_paper",
        "project_slug": "default-paper",
        "core_package": "neuro_core",
        "use_external_symlinks": "true",
        "use_dvc": "false",
        "use_neuralyzer": "false",
        "include_example_figure": "true",
    },
    "full": {
        "project_name": "full_paper",
        "project_slug": "full-paper",
        "core_package": "custom_core",
        "use_external_symlinks": "true",
        "use_dvc": "true",
        "use_neuralyzer": "true",
        "include_example_figure": "true",
    },
}


def _run(cmd: list[str], *, cwd: Path) -> None:
    """Run a command, echoing argv clearly for CI logs."""
    print(f"\n==> [{cwd.name}] {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def verify_profile(profile_name: str) -> None:
    """Render one Copier profile into a temp dir and run all repository checks."""
    profile = dict(_PROFILES[profile_name])
    with tempfile.TemporaryDirectory(prefix=f"paper_template_{profile_name}_") as tmp:
        tmp_path = Path(tmp)
        dst = tmp_path / profile["project_name"]
        dst.mkdir()

        # Initialize Git so DVC (when enabled) exercises standard Git-backed mode.
        _run(["git", "init"], cwd=dst)
        _run(["git", "config", "user.name", "CI Bot"], cwd=dst)
        _run(["git", "config", "user.email", "ci@example.com"], cwd=dst)

        data_args: list[str] = []
        for key, value in profile.items():
            data_args.extend(["--data", f"{key}={value}"])

        fake_local: Path | None = None
        fake_gdrive: Path | None = None
        fake_runner: Path | None = None
        if profile_name == "full":
            fake_local = tmp_path / "external_local"
            fake_gdrive = tmp_path / "external_gdrive"
            fake_runner = tmp_path / "DataManagerPipelineRunner"
            fake_local.mkdir()
            fake_gdrive.mkdir()
            (fake_local / "marker_local.txt").write_text("ok\n", encoding="utf-8")
            (fake_gdrive / "marker_gdrive.txt").write_text("ok\n", encoding="utf-8")
            fake_runner.write_text("#!/bin/sh\n", encoding="utf-8")
            data_args.extend(["--data", f"local_data_dir={fake_local}"])
            data_args.extend(["--data", f"gdrive_data_dir={fake_gdrive}"])
            data_args.extend(["--data", f"neuralyzer_runner={fake_runner}"])
        else:
            if profile["use_external_symlinks"] == "true":
                data_args.extend(["--data", "local_data_dir=", "--data", "gdrive_data_dir="])
            if profile["use_neuralyzer"] == "true":
                data_args.extend(["--data", "neuralyzer_runner="])

        data_args.extend(["--data", "run_setup_tasks=true"])

        _run(
            [
                "uvx",
                "copier",
                "copy",
                "--trust",
                "--vcs-ref=HEAD",
                "--defaults",
                "--overwrite",
                *data_args,
                str(_REPO_ROOT),
                str(dst),
            ],
            cwd=_REPO_ROOT,
        )

        # Verify machine-local secret fields were never written to .copier-answers.yml
        answers_text = (dst / ".copier-answers.yml").read_text(encoding="utf-8")
        for forbidden_key in (
            "local_data_dir",
            "gdrive_data_dir",
            "neuralyzer_runner",
            "run_setup_tasks",
        ):
            if forbidden_key in answers_text:
                msg = f"Secret key {forbidden_key!r} leaked into .copier-answers.yml"
                raise AssertionError(msg)

        # Verify symlinks / Windows junctions and .env tool path resolve when supplied
        if fake_local is not None and fake_gdrive is not None:
            local_marker = dst / "data" / "external" / "local" / "marker_local.txt"
            gdrive_marker = dst / "data" / "external" / "gdrive" / "marker_gdrive.txt"
            if not local_marker.is_file() or not gdrive_marker.is_file():
                msg = "External data symlinks/junctions did not resolve to target markers"
                raise AssertionError(msg)
        if fake_runner is not None:
            dotenv_path = dst / ".env"
            if not dotenv_path.is_file() or "NEURALYZER_RUNNER=" not in dotenv_path.read_text(
                encoding="utf-8"
            ):
                msg = "Expected NEURALYZER_RUNNER to be written into .env"
                raise AssertionError(msg)
            _run(
                [
                    "uv",
                    "run",
                    "python",
                    "-c",
                    (
                        "from pathlib import Path; "
                        "from dvc_pipeline.neuralyzer_json import resolve_neuralyzer_runner; "
                        f"assert resolve_neuralyzer_runner().resolve() == Path({str(fake_runner)!r}).resolve()"
                    ),
                ],
                cwd=dst,
            )

        # Run full repository verification suite
        _run(["uv", "run", "ruff", "check"], cwd=dst)
        _run(["uv", "run", "ruff", "format", "--check"], cwd=dst)
        _run(["uv", "run", "ty", "check"], cwd=dst)
        _run(["uv", "run", "pytest", "-v"], cwd=dst)
        _run(["uv", "run", "snakefmt", "--check", "Snakefile", "workflow/"], cwd=dst)
        _run(["uv", "run", "snakemake", "--cores", "1"], cwd=dst)

        if profile["include_example_figure"] == "true":
            for rel_pdf in (
                "results/figures/components/example_signal.pdf",
                "results/figures/example_figure/example_figure.pdf",
            ):
                pdf_path = dst / rel_pdf
                if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
                    msg = f"Expected generated PDF is missing or empty: {pdf_path}"
                    raise AssertionError(msg)

        if profile["use_dvc"] == "true":
            if not (dst / "params.yaml").is_file():
                msg = "Expected params.yaml to be generated by build_params.py"
                raise AssertionError(msg)
            _run(["uv", "run", "dvc", "status"], cwd=dst)

        print(f"\nProfile '{profile_name}' passed all checks!", flush=True)


def main(argv: list[str] | None = None) -> None:
    """CLI entry point for template CI verification."""
    parser = argparse.ArgumentParser(description="Verify Copier template profiles.")
    parser.add_argument(
        "--profile",
        choices=sorted(_PROFILES),
        required=True,
        help="Template profile to render and test.",
    )
    args = parser.parse_args(argv)
    verify_profile(args.profile)


if __name__ == "__main__":
    main(sys.argv[1:])

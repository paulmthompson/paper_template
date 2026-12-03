"""Newline-delimited path manifests for Snakemake (Windows argv limits)."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path


def load_paths_from_line_manifest(manifest_path: str | Path) -> list[Path]:
    """Read one filesystem path per non-empty line from a UTF-8 manifest file.

    Parameters
    ----------
    manifest_path
        UTF-8 text file produced by Snakemake ``run:`` blocks when input
        lists are too long for Windows command lines (8,191-character limit).

    Returns
    -------
    list[pathlib.Path]
        Paths in file order (blank lines skipped).
    """
    lines = Path(manifest_path).read_text(encoding="utf-8").splitlines()
    return [Path(line.strip()) for line in lines if line.strip()]


def write_paths_to_line_manifest(
    paths: Iterable[str | Path],
    manifest_path: str | Path,
) -> Path:
    """Write filesystem paths one per line to a UTF-8 manifest file.

    Parameters
    ----------
    paths
        Ordered sequence of paths to serialize.
    manifest_path
        Destination manifest file path (parent directories created if needed).

    Returns
    -------
    pathlib.Path
        Written manifest path.
    """
    dest = Path(manifest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(str(Path(path)) for path in paths)
    if content:
        content += "\n"
    dest.write_text(content, encoding="utf-8")
    return dest

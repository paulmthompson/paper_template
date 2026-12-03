"""Shared pytest configuration and temp-only filesystem write guard."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", tempfile.mkdtemp(prefix="pytest_mpl_"))

import matplotlib

matplotlib.use("Agg")

import pytest

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_SINGLE_PATH_WRITE_EVENTS = frozenset(
    {
        "os.mkdir",
        "os.remove",
        "os.unlink",
        "os.rmdir",
        "os.truncate",
        "shutil.rmtree",
    }
)
_DUAL_PATH_MOVE_EVENTS = frozenset(
    {
        "os.rename",
        "os.replace",
        "shutil.move",
    }
)
_DEST_PATH_COPY_EVENTS = frozenset(
    {
        "shutil.copyfile",
        "shutil.copytree",
    }
)
_NULL_DEVICE_NAMES = frozenset({"nul", "con", "prn", "aux"})

_ENFORCE_TEMP_ONLY_WRITES = False
_HOOK_INSTALLED = False
_PYARROW_PATCHED = False
_REENTRANT = threading.local()


def _norm_path(path: Path) -> Path:
    """Resolve ``path`` without requiring existence and normalize case."""
    resolved = path.resolve(strict=False)
    return Path(os.path.normcase(str(resolved)))


_TEMP_ROOT = _norm_path(Path(tempfile.gettempdir()))
_ALLOWED_WRITE_ROOTS: list[Path] = [
    _TEMP_ROOT,
]
_PYTEST_ROOTPATH: Path | None = None
_DEVNULL_NORM = os.path.normcase(os.path.abspath(os.devnull))


def _register_allowed_root(path: Path) -> None:
    """Allow test writes beneath ``path`` if not already registered."""
    norm = _norm_path(path)
    if norm not in _ALLOWED_WRITE_ROOTS:
        _ALLOWED_WRITE_ROOTS.append(norm)


def _is_allowed_write_target(raw_path: str) -> bool:
    """Return ``True`` when ``raw_path`` lies in an allowed temp/cache dir."""
    lower_raw = raw_path.lower()
    if lower_raw.startswith("\\\\.\\") and lower_raw[4:] in _NULL_DEVICE_NAMES:
        return True
    if os.path.normcase(os.path.abspath(raw_path)) == _DEVNULL_NORM:
        return True

    norm = _norm_path(Path(raw_path))
    if norm.name in _NULL_DEVICE_NAMES:
        return True
    if "__pycache__" in norm.parts:
        return True
    if _PYTEST_ROOTPATH is not None and norm.is_relative_to(_PYTEST_ROOTPATH):
        rel = norm.relative_to(_PYTEST_ROOTPATH)
        if not rel.parts:
            return False
        if rel.parts[0] == ".pytest_cache" or rel.parts[0].startswith("pytest-cache-files-"):
            return True
        return any(
            norm.is_relative_to(root)
            for root in _ALLOWED_WRITE_ROOTS
            if root != _TEMP_ROOT and root.is_relative_to(_PYTEST_ROOTPATH)
        )
    return any(norm.is_relative_to(root) for root in _ALLOWED_WRITE_ROOTS)


def _assert_writable_test_path(target: object, operation: str) -> None:
    """Raise ``PermissionError`` if ``target`` resolves outside temp roots."""
    if not _ENFORCE_TEMP_ONLY_WRITES:
        return
    if not isinstance(target, (str, bytes, os.PathLike)):
        return
    if getattr(_REENTRANT, "active", False):
        return
    _REENTRANT.active = True
    try:
        raw = os.fsdecode(target)
        if not _is_allowed_write_target(raw):
            resolved = Path(raw).resolve(strict=False)
            msg = (
                f"Blocked test filesystem write ({operation}) outside "
                f"temporary directories: {resolved}"
            )
            raise PermissionError(msg)
    finally:
        _REENTRANT.active = False


def _audit_filesystem_writes(event: str, args: tuple[object, ...]) -> None:
    """CPython runtime audit hook blocking non-temp writes before syscalls."""
    if not _ENFORCE_TEMP_ONLY_WRITES:
        return

    if event == "open":
        path_arg = args[0] if len(args) > 0 else None
        mode = args[1] if len(args) > 1 else "r"
        flags = args[2] if len(args) > 2 else 0
        is_write = (isinstance(mode, str) and any(ch in mode for ch in ("w", "a", "x", "+"))) or (
            isinstance(flags, int) and bool(flags & _WRITE_FLAGS)
        )
        if is_write:
            _assert_writable_test_path(path_arg, event)
    elif event in _SINGLE_PATH_WRITE_EVENTS and len(args) > 0:
        _assert_writable_test_path(args[0], event)
    elif event in _DUAL_PATH_MOVE_EVENTS:
        if len(args) > 0:
            _assert_writable_test_path(args[0], f"{event}[src]")
        if len(args) > 1:
            _assert_writable_test_path(args[1], f"{event}[dst]")
    elif event in _DEST_PATH_COPY_EVENTS and len(args) > 1:
        _assert_writable_test_path(args[1], f"{event}[dst]")


def _patch_pyarrow_writers_once() -> None:
    """Guard C++ PyArrow writers that bypass Python ``open`` audit events."""
    global _PYARROW_PATCHED
    if _PYARROW_PATCHED:
        return
    _PYARROW_PATCHED = True

    try:
        pq: Any = importlib.import_module("pyarrow.parquet")
    except ImportError:
        pq = None

    if pq is not None:
        orig_write_table = pq.write_table
        orig_writer_init = pq.ParquetWriter.__init__

        def _guarded_write_table(
            table: Any,
            where: Any,
            *args: Any,
            **kwargs: Any,
        ) -> Any:
            _assert_writable_test_path(where, "pyarrow.parquet.write_table")
            return orig_write_table(table, where, *args, **kwargs)

        def _guarded_writer_init(
            self: Any,
            where: Any,
            *args: Any,
            **kwargs: Any,
        ) -> None:
            _assert_writable_test_path(where, "pyarrow.parquet.ParquetWriter")
            orig_writer_init(self, where, *args, **kwargs)

        pq.write_table = _guarded_write_table
        pq.ParquetWriter.__init__ = _guarded_writer_init

    try:
        feather: Any = importlib.import_module("pyarrow.feather")
    except ImportError:
        feather = None

    if feather is not None:
        orig_write_feather = feather.write_feather

        def _guarded_write_feather(
            df: Any,
            dest: Any,
            *args: Any,
            **kwargs: Any,
        ) -> Any:
            _assert_writable_test_path(dest, "pyarrow.feather.write_feather")
            return orig_write_feather(df, dest, *args, **kwargs)

        feather.write_feather = _guarded_write_feather


def _install_audit_hook_once() -> None:
    """Register the process-wide CPython audit hook once."""
    global _HOOK_INSTALLED
    if not _HOOK_INSTALLED:
        sys.addaudithook(_audit_filesystem_writes)
        _HOOK_INSTALLED = True


def pytest_configure(config: pytest.Config) -> None:
    """Register allowed cache/temp roots and install write guards."""
    global _PYTEST_ROOTPATH
    _PYTEST_ROOTPATH = _norm_path(Path(config.rootpath))
    _register_allowed_root(Path(config.rootpath) / ".pytest_cache")
    basetemp = getattr(config.option, "basetemp", None)
    if basetemp is not None:
        _register_allowed_root(Path(basetemp))
    _patch_pyarrow_writers_once()
    _install_audit_hook_once()


def pytest_sessionstart(session: pytest.Session) -> None:
    """Enable temp-only filesystem write enforcement for the test session."""
    global _ENFORCE_TEMP_ONLY_WRITES
    _ = session
    _ENFORCE_TEMP_ONLY_WRITES = True


def pytest_sessionfinish(
    session: pytest.Session,
    exitstatus: int,
) -> None:
    """Disable write enforcement after test teardown completes."""
    global _ENFORCE_TEMP_ONLY_WRITES
    _ = (session, exitstatus)
    _ENFORCE_TEMP_ONLY_WRITES = False


@pytest.fixture(scope="session", autouse=True)
def _allow_pytest_basetemp(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """Ensure custom ``--basetemp`` directories remain writable."""
    _register_allowed_root(tmp_path_factory.getbasetemp())


@pytest.fixture(autouse=True)
def _close_matplotlib_figures() -> Iterator[None]:
    """Close any open Matplotlib figures after each test."""
    yield
    plt_mod = sys.modules.get("matplotlib.pyplot")
    if plt_mod is not None:
        plt_mod.close("all")

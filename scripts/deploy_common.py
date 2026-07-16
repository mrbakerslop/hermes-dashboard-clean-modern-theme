#!/usr/bin/env python3
"""Shared validation and atomic-copy helpers for theme deployment scripts."""
from __future__ import annotations

from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VALIDATE_SCRIPT = ROOT / "scripts" / "validate.py"


def run_validation() -> None:
    subprocess.run([sys.executable, str(VALIDATE_SCRIPT)], cwd=ROOT, check=True)


def file_status(src: Path, dst: Path) -> str:
    if not dst.exists():
        return "create"
    return "unchanged" if src.read_bytes() == dst.read_bytes() else "update"


def atomic_copy(src: Path, dst: Path) -> str:
    status = file_status(src, dst)
    if status == "unchanged":
        return status
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.", dir=dst.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        shutil.copy2(src, tmp)
        with tmp.open("rb") as handle:
            os.fsync(handle.fileno())
        os.replace(tmp, dst)
        try:
            directory_fd = os.open(dst.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        except OSError:
            directory_fd = None
        if directory_fd is not None:
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return status

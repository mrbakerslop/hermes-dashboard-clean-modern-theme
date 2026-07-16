#!/usr/bin/env python3
"""Atomically deploy validated Modern Clean production themes."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from deploy_common import ROOT, atomic_copy, file_status, run_validation

DIST = ROOT / "dist"
ENV_TARGET = "HERMES_DASHBOARD_THEME_DIR"
PRODUCTION_FILES = ("modern-clean-light.yaml", "modern-clean-dark.yaml")


def resolve_target(value: str | None) -> Path:
    target = value or os.environ.get(ENV_TARGET)
    if not target:
        raise SystemExit(f"Missing target directory. Pass --target-dir or set {ENV_TARGET}.")
    path = Path(target).expanduser()
    if not path.exists():
        raise SystemExit(f"Theme directory does not exist: {path}")
    if not path.is_dir():
        raise SystemExit(f"Target is not a directory: {path}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", help="Hermes Dashboard theme directory")
    parser.add_argument("--dry-run", action="store_true", help="validate and show create/update/unchanged status")
    parser.add_argument(
        "--confirm-production",
        action="store_true",
        help="required for a real production deployment; confirms external approval is present",
    )
    args = parser.parse_args()
    if not args.dry_run and not args.confirm_production:
        raise SystemExit("Refusing production deployment without --confirm-production")

    target_dir = resolve_target(args.target_dir)
    run_validation()
    themes = [DIST / name for name in PRODUCTION_FILES]
    missing = [str(path) for path in themes if not path.is_file()]
    if missing:
        raise SystemExit(f"Missing built theme(s): {', '.join(missing)}")

    for src in themes:
        dst = target_dir / src.name
        status = file_status(src, dst)
        if args.dry_run:
            print(f"DRY-RUN {status}: {src} -> {dst}")
        else:
            applied = atomic_copy(src, dst)
            print(f"{applied}: {src} -> {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

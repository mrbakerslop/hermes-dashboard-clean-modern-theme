#!/usr/bin/env python3
"""Atomically deploy validated preview copies of Modern Clean themes."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import tempfile

import yaml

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


def preview_label(label: str | None, stem: str) -> str:
    base = label or stem.replace("-", " ").title()
    return base if "preview" in base.lower() else f"{base} Preview"


def add_visual_preview_marker(css: str, variant: str) -> str:
    upper = variant.upper()
    candidates = (
        (rf"MODERN CLEAN\a ({upper})", rf"MODERN CLEAN\a ({upper}·P)"),
        (rf"MODERN CLEAN\A({upper})", rf"MODERN CLEAN\A({upper}·P)"),
    )
    for production, preview in candidates:
        if production in css:
            return css.replace(production, preview)
    raise ValueError(f"Missing selected-theme label marker for {variant}")


def make_preview(src: Path, tmpdir: Path, target_dir: Path) -> tuple[Path, Path, str, str]:
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{src}: expected YAML mapping")
    variant = "dark" if src.stem.endswith("-dark") else "light"
    original_name = str(data.get("name") or src.stem)
    preview_name = f"{original_name}-preview"
    data["name"] = preview_name
    data["label"] = preview_label(data.get("label"), src.stem)
    data["description"] = (
        (data.get("description") or "").rstrip()
        + "\n\nPreview copy deployed from the Modern Clean theme project; safe to remove."
    )
    data["customCSS"] = add_visual_preview_marker(str(data.get("customCSS") or ""), variant)

    out_name = f"{src.stem}-preview{src.suffix}"
    out = tmpdir / out_name
    out.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return out, target_dir / out_name, original_name, preview_name


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", help="Hermes Dashboard theme directory")
    parser.add_argument("--dry-run", action="store_true", help="validate and show create/update/unchanged status")
    parser.add_argument("--dark-only", action="store_true", help="deploy only dark preview (alias for --only dark)")
    parser.add_argument("--only", choices=["light", "dark"], help="deploy only one variant preview")
    args = parser.parse_args()
    if args.dark_only:
        if args.only:
            raise SystemExit("--dark-only cannot be used with --only")
        args.only = "dark"

    target_dir = resolve_target(args.target_dir)
    run_validation()
    themes = [DIST / name for name in PRODUCTION_FILES]
    if args.only:
        themes = [path for path in themes if path.stem.endswith(f"-{args.only}")]
    missing = [str(path) for path in themes if not path.is_file()]
    if missing:
        raise SystemExit(f"Missing built theme(s): {', '.join(missing)}")

    with tempfile.TemporaryDirectory() as directory:
        tmpdir = Path(directory)
        for src in themes:
            preview_src, dst, original_name, preview_name = make_preview(src, tmpdir, target_dir)
            status = file_status(preview_src, dst)
            if args.dry_run:
                print(f"DRY-RUN {status}: {src.name} ({original_name}) -> {dst.name} ({preview_name})")
            else:
                applied = atomic_copy(preview_src, dst)
                print(f"{applied}: {dst} ({preview_name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

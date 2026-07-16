#!/usr/bin/env python3
"""Release-blocking validation for Modern Clean source and dist artifacts."""
from __future__ import annotations

from pathlib import Path
import importlib.util
import math
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
VARIANTS_DIR = ROOT / "variants"
DIST_DIR = ROOT / "dist"
SHARED_THEME = ROOT / "shared" / "tokens.yaml"
BUILD_SCRIPT = ROOT / "scripts" / "build.py"
REQUIRED_TOP_LEVEL = {"name", "label", "palette", "typography", "layout"}
EXPECTED_VARIANTS = {"light", "dark"}
LEGACY_PATHS = (
    ROOT / "shared" / "chrome-overrides.css",
    ROOT / "shared" / "critical-invariants.css",
    ROOT / "shared" / "plugin-overrides" / "modern-clean-light-yellow-badges.css",
)


def load_build_module():
    spec = importlib.util.spec_from_file_location("modern_clean_build", BUILD_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {BUILD_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load_build_module()


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected mapping in {path}, got {type(data).__name__}")
    return data


def relative(path: Path) -> str:
    return str(path.relative_to(ROOT))


def require_needles(text: str, source: str, needles: list[str]) -> list[str]:
    missing = [needle for needle in needles if needle not in text]
    return [f"{source}: missing semantic invariant(s): {', '.join(missing)}"] if missing else []


def hex_rgb(value: str) -> tuple[float, float, float]:
    match = re.fullmatch(r"#([0-9a-fA-F]{6})", value)
    if not match:
        raise ValueError(f"Expected six-digit hex colour, got {value!r}")
    raw = match.group(1)
    values = [int(raw[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return values[0], values[1], values[2]


def relative_luminance(value: str) -> float:
    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in hex_rgb(value))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: str, background: str) -> float:
    high, low = sorted((relative_luminance(foreground), relative_luminance(background)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def validate_contrast(data: dict, variant: dict, source: str) -> list[str]:
    errors: list[str] = []
    background = data["palette"]["background"]["hex"]
    overrides = data.get("colorOverrides") or {}
    css_tokens = variant.get("cssTokens") or {}
    checks = [
        ("mutedForeground text", overrides.get("mutedForeground"), background, 4.5),
        ("destructive text", overrides.get("destructiveForeground"), overrides.get("destructive"), 4.5),
        ("input boundary", overrides.get("input"), background, 3.0),
        ("ring boundary", overrides.get("ring"), background, 3.0),
        ("warning text", overrides.get("warning"), background, 4.5),
        ("custom focus ring", css_tokens.get("focus_ring"), background, 3.0),
    ]
    for label, foreground, bg, minimum in checks:
        if not isinstance(foreground, str) or not isinstance(bg, str):
            errors.append(f"{source}: missing colours for {label} contrast check")
            continue
        try:
            ratio = contrast_ratio(foreground, bg)
        except ValueError as exc:
            errors.append(f"{source}: {label}: {exc}")
            continue
        if ratio + 1e-9 < minimum:
            errors.append(
                f"{source}: {label} contrast {ratio:.2f}:1 is below {minimum:.1f}:1 "
                f"({foreground} on {bg})"
            )
    return errors


def validate_architecture(variant_paths: list[Path]) -> list[str]:
    errors: list[str] = []
    template = build.CSS_TEMPLATE.read_text(encoding="utf-8")
    if template.count(build.PLUGIN_MARKER) != 1:
        errors.append(f"{relative(build.CSS_TEMPLATE)}: expected exactly one plugin marker")
    if "[class*=\"bg-card\n" in template or template.rstrip().endswith('[class*="bg-card'):
        errors.append(f"{relative(build.CSS_TEMPLATE)}: contains the historical malformed bg-card tail")

    stale_theme_css = sorted((ROOT / "themes").glob("*/*.css"))
    for path in stale_theme_css:
        errors.append(f"{relative(path)}: duplicated per-variant CSS is forbidden; use the shared template")
    for path in LEGACY_PATHS:
        if path.exists():
            errors.append(f"{relative(path)}: stale legacy CSS must not coexist with the template pipeline")

    plugin_files = sorted((ROOT / "shared" / "plugin-overrides").glob("*.css"))
    if not plugin_files:
        errors.append("shared/plugin-overrides: no shared plugin CSS files found")

    variants = {path.stem: load_yaml(path) for path in variant_paths}
    if set(variants) != EXPECTED_VARIANTS:
        errors.append(f"variants: expected {sorted(EXPECTED_VARIANTS)}, got {sorted(variants)}")
        return errors

    token_sets: dict[str, set[str]] = {}
    for stem, variant in variants.items():
        if "customCSS" in variant:
            errors.append(f"variants/{stem}.yaml: dead variant-level customCSS is forbidden")
        tokens = variant.get("cssTokens")
        if not isinstance(tokens, dict) or not tokens:
            errors.append(f"variants/{stem}.yaml: missing cssTokens")
            continue
        token_sets[stem] = set(tokens)
        for key, value in tokens.items():
            if not isinstance(value, str) or not value.strip():
                errors.append(f"variants/{stem}.yaml: cssTokens.{key} must be a non-empty string")
            elif any(char in value for char in "{};"):
                errors.append(f"variants/{stem}.yaml: cssTokens.{key} may not alter CSS structure")

    if len(token_sets) == 2 and token_sets["light"] != token_sets["dark"]:
        light_only = sorted(token_sets["light"] - token_sets["dark"])
        dark_only = sorted(token_sets["dark"] - token_sets["light"])
        errors.append(f"Light/Dark cssTokens differ; Light-only={light_only}, Dark-only={dark_only}")
    return errors


def validate_semantics(data: dict, variant: dict, rendered: str, source: str) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED_TOP_LEVEL - set(data))
    if missing:
        errors.append(f"{source}: missing top-level keys: {', '.join(missing)}")

    name = str(data.get("name", ""))
    stem = "dark" if "dark" in name else "light"
    label = "DARK" if stem == "dark" else "LIGHT"
    tokens = variant["cssTokens"]
    required = [
        "Modern Clean protected invariants",
        "Hermes Agent wordmark",
        "aside#app-sidebar:not(.lg\\:w-14){width:13rem!important}",
        "padding-top:.225rem!important",
        "padding-bottom:.225rem!important",
        f"MODERN CLEAN\\A({label})",
        "font-size: 0.64rem !important",
        ":focus-visible",
        f"outline:2px solid {tokens['focus_ring']}!important",
        "aria-disabled=\"true\"",
        "aria-current=\"page\"",
        "aria-selected=\"true\"",
        "prefers-reduced-motion:reduce",
        "forced-colors:active",
        "grid-template-columns: minmax(0,1fr) 3.05rem !important",
        "width:1.5rem!important;height:1.5rem!important",
        "Rectilinear Modern Clean geometry",
        "data-use-as-menu",
        "z-index:80!important",
        "Achievements plugin: responsive overlap guards",
        "Kanban plugin: responsive columns",
        "Cronalytics no-agent badges",
        ".hermes-kanban .hermes-kanban-priority",
        f"background:{tokens['priority_bg']}!important",
        "z-\\[200\\]",
        "z-\\[201\\]",
        "--series-input-token",
        "--series-output-token",
    ]
    errors.extend(require_needles(rendered, source, required))

    palette = data.get("palette") or {}
    foreground = palette.get("foreground") or {}
    if foreground.get("alpha") != 0:
        errors.append(f"{source}: palette.foreground.alpha must remain 0")
    backdrop = (data.get("componentStyles") or {}).get("backdrop") or {}
    if backdrop.get("bgBlendMode") != "normal":
        errors.append(f"{source}: componentStyles.backdrop.bgBlendMode must remain normal")
    if (data.get("layout") or {}).get("radius") != "0":
        errors.append(f"{source}: layout.radius must remain 0")
    if data.get("customCSS", "").isascii() is False:
        errors.append(f"{source}: customCSS must remain ASCII so character and byte caps agree")
    errors.extend(validate_contrast(data, variant, source))
    return errors


def main() -> int:
    variant_paths = sorted(VARIANTS_DIR.glob("*.yaml"))
    if not variant_paths:
        print("No variant YAML files found", file=sys.stderr)
        return 1

    errors = validate_architecture(variant_paths)
    shared = load_yaml(SHARED_THEME)
    sizes: list[tuple[str, int, int]] = []

    for path in variant_paths:
        source = relative(path)
        try:
            variant = load_yaml(path)
            composed, rendered = build.compose_variant(path, shared)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{source}: composition failed: {exc}")
            continue

        errors.extend(validate_semantics(composed, variant, rendered, source))
        css = composed.get("customCSS") or ""
        headroom = build.MAX_DASHBOARD_CSS - len(css)
        sizes.append((path.stem, len(css), headroom))
        if headroom < build.MIN_CSS_HEADROOM:
            errors.append(
                f"{source}: CSS headroom {headroom} is below reserve {build.MIN_CSS_HEADROOM}"
            )

        dist_path = DIST_DIR / build.dist_name_for(path)
        if not dist_path.exists():
            errors.append(f"{relative(dist_path)}: generated artifact is missing")
            continue
        try:
            dist_data = load_yaml(dist_path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{relative(dist_path)}: parse failed: {exc}")
            continue
        if dist_data != composed:
            errors.append(f"{relative(dist_path)}: artifact is stale; run scripts/build.py")
        if "cssTokens" in dist_data:
            errors.append(f"{relative(dist_path)}: private cssTokens leaked into the release artifact")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Validation passed: {len(variant_paths)} source variant(s), {len(variant_paths)} dist file(s)")
    for stem, size, headroom in sorted(sizes):
        print(f"- {stem}: {size} characters, {headroom} cap headroom")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

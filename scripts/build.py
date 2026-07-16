#!/usr/bin/env python3
"""Build deployable Modern Clean theme YAML files.

Both variants render from one shared structural CSS template. Variant YAML files
supply colour values only through ``cssTokens``; the build inserts shared plugin
overrides, validates CSS syntax, minifies the result, and enforces a reserve below
the Hermes Dashboard 32 KiB customCSS cap.
"""
from __future__ import annotations

from pathlib import Path
import copy
import os
import re
import tempfile

import lightningcss
import tinycss2
import yaml

ROOT = Path(__file__).resolve().parents[1]
VARIANTS_DIR = ROOT / "variants"
DIST_DIR = ROOT / "dist"
SHARED_THEME = ROOT / "shared" / "tokens.yaml"
CSS_TEMPLATE = ROOT / "shared" / "custom.template.css"
PLUGIN_DIR = ROOT / "shared" / "plugin-overrides"
PLUGIN_MARKER = "/*__MC_PLUGIN_OVERRIDES__*/"
MAX_DASHBOARD_CSS = 32 * 1024
MIN_CSS_HEADROOM = 2 * 1024
PLACEHOLDER_RE = re.compile(r"\{\{([a-z][a-z0-9_]*)\}\}")
VARIANT_TO_DIST = {
    "light.yaml": "modern-clean-light.yaml",
    "dark.yaml": "modern-clean-dark.yaml",
}


def dist_name_for(src: Path) -> str:
    return VARIANT_TO_DIST.get(src.name, f"modern-clean-{src.stem}.yaml")


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected mapping in {path}, got {type(data).__name__}")
    return data


def merge_dict(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge_dict(out[key], value)
        else:
            out[key] = value
    return out


def load_plugin_css() -> str:
    parts: list[str] = []
    for path in sorted(PLUGIN_DIR.glob("*.css")):
        css = path.read_text(encoding="utf-8").strip()
        if css:
            parts.append(css)
    return "\n\n".join(parts)


def _component_errors(tokens: list, source: str) -> list[str]:
    errors: list[str] = []
    for token in tokens:
        if getattr(token, "type", None) == "error":
            line = getattr(token, "source_line", "?")
            column = getattr(token, "source_column", "?")
            message = getattr(token, "message", "CSS parse error")
            errors.append(f"{source}:{line}:{column}: {message}")
        content = getattr(token, "content", None)
        if isinstance(content, list):
            errors.extend(_component_errors(content, source))
        arguments = getattr(token, "arguments", None)
        if isinstance(arguments, list):
            errors.extend(_component_errors(arguments, source))
    return errors


def _parse_error(item, source: str) -> str:
    return (
        f"{source}:{getattr(item, 'source_line', '?')}:"
        f"{getattr(item, 'source_column', '?')}: "
        f"{getattr(item, 'message', 'CSS parse error')}"
    )


def _declaration_errors(content: list, source: str) -> list[str]:
    errors: list[str] = []
    declarations = tinycss2.parse_declaration_list(
        content,
        skip_comments=True,
        skip_whitespace=True,
    )
    for declaration in declarations:
        if declaration.type == "error":
            errors.append(_parse_error(declaration, source))
        elif declaration.type == "declaration":
            errors.extend(_component_errors(declaration.value, source))
    return errors


def _rule_errors(rules: list, source: str) -> list[str]:
    errors: list[str] = []
    nested_rule_at_rules = {"media", "supports", "layer", "container", "keyframes", "-webkit-keyframes"}
    for rule in rules:
        if rule.type == "error":
            errors.append(_parse_error(rule, source))
            continue
        prelude = getattr(rule, "prelude", None)
        if isinstance(prelude, list):
            errors.extend(_component_errors(prelude, source))
        content = getattr(rule, "content", None)
        if not isinstance(content, list):
            continue
        if rule.type == "qualified-rule":
            errors.extend(_declaration_errors(content, source))
        elif rule.type == "at-rule" and rule.lower_at_keyword in nested_rule_at_rules:
            nested = tinycss2.parse_rule_list(content, skip_comments=True, skip_whitespace=True)
            errors.extend(_rule_errors(nested, source))
        elif rule.type == "at-rule":
            errors.extend(_declaration_errors(content, source))
    return errors


def css_syntax_errors(css: str, source: str) -> list[str]:
    rules = tinycss2.parse_stylesheet(css, skip_comments=False, skip_whitespace=True)
    return _rule_errors(rules, source)


def render_css(variant: dict, source: str) -> tuple[str, str]:
    tokens = variant.get("cssTokens")
    if not isinstance(tokens, dict) or not tokens:
        raise ValueError(f"{source}: missing non-empty cssTokens mapping")
    bad_values = sorted(k for k, v in tokens.items() if not isinstance(k, str) or not isinstance(v, str) or not v.strip())
    if bad_values:
        raise ValueError(f"{source}: cssTokens must contain non-empty strings: {', '.join(bad_values)}")
    structural_values = sorted(k for k, v in tokens.items() if any(char in v for char in "{};"))
    if structural_values:
        raise ValueError(
            f"{source}: cssTokens may not alter CSS structure: {', '.join(structural_values)}"
        )

    template = CSS_TEMPLATE.read_text(encoding="utf-8")
    if template.count(PLUGIN_MARKER) != 1:
        raise ValueError(f"{CSS_TEMPLATE}: expected exactly one plugin marker")
    rendered = template.replace(PLUGIN_MARKER, load_plugin_css())

    required = set(PLACEHOLDER_RE.findall(rendered))
    missing = sorted(required - set(tokens))
    if missing:
        raise ValueError(f"{source}: missing CSS token(s): {', '.join(missing)}")
    for key in sorted(required, key=len, reverse=True):
        rendered = rendered.replace("{{" + key + "}}", tokens[key])
    unresolved = sorted(set(PLACEHOLDER_RE.findall(rendered)))
    if unresolved:
        raise ValueError(f"{source}: unresolved CSS token(s): {', '.join(unresolved)}")

    source_errors = css_syntax_errors(rendered, f"{source} rendered CSS")
    if source_errors:
        raise ValueError("CSS syntax validation failed:\n" + "\n".join(source_errors))

    minified = lightningcss.process_stylesheet(
        rendered,
        filename=source,
        error_recovery=False,
        minify=True,
    ).strip()
    minified_errors = css_syntax_errors(minified, f"{source} minified CSS")
    if minified_errors:
        raise ValueError("Minified CSS syntax validation failed:\n" + "\n".join(minified_errors))

    headroom = MAX_DASHBOARD_CSS - len(minified)
    if headroom < MIN_CSS_HEADROOM:
        raise ValueError(
            f"{source}: CSS reserve too small: {len(minified)} characters leaves "
            f"{headroom}, minimum reserve is {MIN_CSS_HEADROOM}"
        )
    return rendered, minified


def compose_variant(src: Path, shared_theme: dict) -> tuple[dict, str]:
    variant = load_yaml(src)
    rendered, css = render_css(variant, str(src.relative_to(ROOT)))
    public_variant = {k: v for k, v in variant.items() if k != "cssTokens"}
    merged = merge_dict(shared_theme, public_variant)
    merged["customCSS"] = css
    return merged, rendered


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    shared_theme = load_yaml(SHARED_THEME)
    variants = sorted(VARIANTS_DIR.glob("*.yaml"))
    if not variants:
        raise SystemExit("No variants found")

    ordered = sorted(variants, key=lambda p: (0, p.stem) if p.stem == "light" else (1, p.name))
    builds: list[tuple[Path, str, int]] = []
    for src in ordered:
        merged, rendered = compose_variant(src, shared_theme)
        content = yaml.safe_dump(
            merged,
            sort_keys=False,
            default_flow_style=False,
            allow_unicode=True,
        )
        builds.append((DIST_DIR / dist_name_for(src), content, len(merged["customCSS"])))

    for dst, content, _ in builds:
        atomic_write(dst, content)

    print("Built:")
    for dst, _, _ in builds:
        print(f"- {dst.relative_to(ROOT)}")
    print("CSS size report:")
    for (dst, _, size), src in zip(builds, ordered):
        headroom = MAX_DASHBOARD_CSS - size
        print(f"- {src.stem}: {size} characters served, {headroom} cap headroom")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

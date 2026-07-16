# Modern Clean Theme

Modern Clean Light and Dark themes for the Hermes Agent Dashboard.

## Installation

For normal use, copy only the generated YAML files. You do **not** need the source template, scripts, notes, or workflow documents.

1. Download or copy these files from `dist/` or from the latest GitHub release assets:
   - `modern-clean-light.yaml`
   - `modern-clean-dark.yaml`
2. Place them in your Hermes Dashboard theme directory:
   ```bash
   mkdir -p "$HOME/.hermes/dashboard-themes"
   cp modern-clean-light.yaml modern-clean-dark.yaml "$HOME/.hermes/dashboard-themes/"
   ```
3. Refresh the Dashboard and select **Modern Clean (Light)** or **Modern Clean (Dark)**.

Theme users need only the generated YAML files. The template, variants, scripts, and notes are the maintainer workflow.

## Screenshots

### Light

![Modern Clean Light analytics page](assets/screenshots/light-analytics.jpg)

![Modern Clean Light models page](assets/screenshots/light-models.jpg)

![Modern Clean Light kanban page](assets/screenshots/light-kanban.jpg)

### Dark

![Modern Clean Dark analytics page](assets/screenshots/dark-analytics.jpg)

![Modern Clean Dark models page](assets/screenshots/dark-models.jpg)

![Modern Clean Dark kanban page](assets/screenshots/dark-kanban.jpg)

> The retained screenshots predate the current Hermes v0.18 dashboard and are reference images, not current release evidence. Re-capture both variants after a preview deployment before promotion.

## Source structure

```text
shared/custom.template.css            Canonical structural CSS for every variant
shared/tokens.yaml                    Shared Hermes theme metadata and Light tokens
shared/plugin-overrides/*.css         Shared plugin-scoped CSS inserted at build time
variants/light.yaml                   Light metadata and CSS colour map
variants/dark.yaml                    Dark metadata and CSS colour map
dist/*.yaml                           Generated, self-contained release artifacts
scripts/build.py                      Render, parse, minify, reserve-check, and build
scripts/validate.py                   Release-blocking semantic/contrast/parity validation
scripts/deploy_common.py              Shared validation and atomic-copy helpers
scripts/deploy-preview.py             Safe preview deployment
scripts/deploy.py                     Explicit production deployment
```

Both variants are rendered from the same template. Dark is not derived from Light; Light and Dark independently supply values for the same `cssTokens` keys. Token values may change colour only and may not inject selectors, declarations, or blocks.

## Quick start

```bash
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/validate.py
```

## CSS safety model

Hermes serves only the first 32 KiB of `customCSS`. The build therefore:

1. Inserts every non-empty `shared/plugin-overrides/*.css` fragment at the template marker.
2. Renders the shared template with one variant's `cssTokens` values.
3. Parses the rendered CSS and rejects malformed syntax.
4. Minifies it with Lightning CSS and parses the result again.
5. Rejects unresolved placeholders and structural token injection.
6. Rejects output with less than a 2 KiB reserve beneath the Dashboard cap.
7. Writes self-contained dist YAML atomically.

Validation also checks:

- exact dist freshness
- identical Light/Dark token-key structure
- foreground/backdrop/radius compatibility
- wordmark, sidebar, selector-label, status, button, badge, plugin, Models-menu, and backdrop guards
- focus, current, selected, disabled, reduced-motion, forced-colours, responsive-header, and minimum-target guards
- Light and Dark contrast thresholds
- absence of legacy duplicated or truncated CSS sources

## Editing themes

- Structural or selector change: edit `shared/custom.template.css`.
- Shared plugin layout change: edit a focused file under `shared/plugin-overrides/`.
- Light or Dark colour change: edit that variant's `cssTokens`, palette, `componentStyles`, or `colorOverrides`.
- Shared Hermes metadata change: edit `shared/tokens.yaml`.

Do not create per-variant structural CSS. The validator rejects `themes/*/*.css`, dead variant-level `customCSS`, stale legacy CSS files, mismatched token keys, and token values containing structural CSS characters.

## Gated deployment

Preview dry-run:

```bash
python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir> --dry-run
```

Preview deployment:

```bash
python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir>
```

Production dry-run:

```bash
python3 scripts/deploy.py --target-dir <dashboard-theme-dir> --dry-run
```

Approved production deployment:

```bash
python3 scripts/deploy.py --target-dir <dashboard-theme-dir> --confirm-production
```

Both deployment paths run validation first, report `create`, `update`, or `unchanged`, and use atomic replacement. Preview files receive separate theme IDs and a compact `·P` marker in the selected-theme label.

See `notes/deployment-workflow.md` for the full approval flow.

# Shared Modern Clean theme layer

This directory is the canonical structural source for every Modern Clean variant.

- `custom.template.css` — shared selectors, geometry, interaction states, accessibility rules, and token placeholders.
- `tokens.yaml` — shared Hermes typography, layout, component styles, and Light defaults.
- `plugin-overrides/*.css` — plugin-scoped fragments inserted at the template marker for every variant.

Light and Dark independently provide the same `cssTokens` keys under `variants/`. The build renders and minifies a complete self-contained CSS payload for each theme. Do not reintroduce duplicated per-variant CSS or a Dark-from-Light transformation.

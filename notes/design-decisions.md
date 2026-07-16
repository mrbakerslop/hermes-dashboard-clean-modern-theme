# Modern Clean design decisions

## Family rules

- Modern Clean is a theme family, not a pair of unrelated YAML files.
- Light and Dark render from one shared structural CSS template.
- Variants provide metadata, palette/backdrop/chart differences, and colour values for an identical `cssTokens` key set.
- Token values cannot inject structural CSS; selectors, geometry, typography, responsive behaviour, and accessibility remain identical.
- Shared plugin overrides build into every variant.

## Approved conventions

- Clean, plain surfaces: soft grey Light and genuinely dark Dark.
- Ubuntu for UI text; Ubuntu Mono for monospace/code.
- Uppercase dashboard chrome, controls, headings, and badges where appropriate.
- Square corners.
- Readable status/source/provider badges.
- Light warning orange `#7c2d12`.
- Sidebar navigation links use `.225rem` vertical padding.
- Selected theme label uses two lines: `Modern Clean` and `(Light)` or `(Dark)`; preview copies use a compact `·P` marker.
- Visible keyboard focus, current/selected/disabled states, reduced-motion support, and forced-colours fallbacks are release invariants.

## Safety boundary

Theme work belongs in this repository. Live Dashboard theme files are deployment targets. Hermes Agent core and plugin source are out of scope unless upstream product work is explicitly approved.

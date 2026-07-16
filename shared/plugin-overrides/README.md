# Plugin overrides

Plugin-specific Modern Clean rules belong here when they should apply to every variant.

Workflow:

1. Add one focused `.css` file per plugin or related group.
2. Keep selectors plugin-scoped and geometry identical across variants.
3. Use `{{css_token}}` placeholders for variant colours; define the same key in Light and Dark.
4. Run `python3 scripts/build.py` and `python3 scripts/validate.py`.
5. Preview both variants before promotion.

`scripts/build.py` loads every non-empty `.css` file in this directory in sorted filename order, inserts the combined content at `/*__MC_PLUGIN_OVERRIDES__*/`, renders variant tokens, parses and minifies the result, and ships it inside each dist YAML. Validation fails if the plugin marker, expected plugin guards, token parity, or generated artifacts drift.

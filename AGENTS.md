# AGENTS.md — Modern Clean Theme Project

## Scope

This repository is the source of truth for the Modern Clean Hermes Dashboard theme family.

Work here includes:

- One shared structural CSS template for Modern Clean Light and Dark.
- Independent per-variant colour maps with an identical token-key contract.
- Shared typography/layout/chrome rules.
- Shared plugin overrides that must apply to every variant.
- Build, validation, deployment, and visual QA scripts.

## Hard boundaries

- Do not edit Hermes Agent core/dashboard source for theme polish.
- Do not hand-edit live dashboard theme files as the source of truth. Deploy generated files from `dist/` instead.
- Do not store secrets in this repo.
- Do not commit generated cache files, local screenshots, credentials, or machine-specific runtime files.

## Local deployment target

Deployment scripts are intentionally generic. Pass the target theme directory explicitly or set:

```bash
export HERMES_DASHBOARD_THEME_DIR="$HOME/.hermes/dashboard-themes"
```

Then use:

```bash
python3 scripts/deploy-preview.py --dry-run
python3 scripts/deploy.py --dry-run
```

## Variant rules

- Structural changes belong in `shared/custom.template.css`.
- Variant files may contain metadata, palette/backdrop/chart differences, and colour values for the shared `cssTokens` key set; they may not inject CSS structure.
- Plugin overrides that should apply to all variants belong under `shared/plugin-overrides/` and may use shared token placeholders.
- Rebuild and validate all variants after changing shared files.

## Verification before reporting success

Run:

```bash
python3 scripts/build.py
python3 scripts/validate.py
python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir> --dry-run
```

`scripts/validate.py` is the release blocker. It must pass after every build because it checks parser-backed CSS syntax, the 32 KiB cap and 2 KiB reserve, one-template Light/Dark structural parity, safe colour-token values, exact dist freshness, contrast thresholds, foreground/backdrop/square-corner compatibility, interaction/accessibility states, theme-switcher labels, shared plugin guards, sidebar density, Kanban responsiveness, and Models menu clipping.

## Deployment gates

- Implementation work must not deploy to live dashboard theme targets.
- Preview deployment is allowed only through `scripts/deploy-preview.py`, which writes separately named `*-preview.yaml` theme files and `*-preview` theme IDs.
- Production deployment is allowed only through `scripts/deploy.py --confirm-production` after review and explicit approval.
- Keep implementation, review, preview deployment, visual acceptance, and production promotion as separate stages.

## Kanban + GitHub gates

- This repository is the source of truth; Git/GitHub is the review and history boundary.
- Kanban cards for implementation work must name the repo path, workspace mode, allowed files, out-of-scope files, validation commands, and reporting requirements.
- Use `dir:<repo-root>` for single-worker or review-only work.
- Use separate branches/worktrees for parallel implementation or experiments that may touch overlapping files.
- Link cards with parent dependencies when they touch the same source files or must run in order; do not rely on prose such as "wait for X".
- Specialist workers may prepare diffs and validation reports, but must not commit, push, open PRs, merge, publish releases, or production-deploy without explicit maintainer approval.
- Review cards must inspect git diff, confirm no Hermes Agent core changes, and confirm no live dashboard theme files were edited by implementation work.
- Production promotion cards must start blocked and remain blocked until the maintainer explicitly approves promotion.

See `notes/deployment-workflow.md` for the reusable release process and `notes/kanban-github-workflow.md` for the repo-backed Kanban card model.

Report:

- changed project files
- validation result
- deployment status or dry-run status
- dashboard discovery status, when checked
- whether a browser hard refresh is needed

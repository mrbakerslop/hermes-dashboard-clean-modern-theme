# Kanban + GitHub workflow

This repository is the durable source of truth for Modern Clean theme work. The Kanban board coordinates specialist execution; Git/GitHub provides history, review boundaries, and release traceability.

## Default card lifecycle

Use this gated chain for repo-backed work:

```text
backlog / triage
-> implementation branch or worktree
-> local validation
-> diff review
-> preview deployment
-> visual acceptance
-> commit / push / PR approval
-> production promotion
-> release verification
```

Keep stages as separate cards when they have different risk levels or approval requirements.

## Card requirements

Every implementation card must state:

- Repo path: `<repo-root>`.
- Workspace mode:
  - `dir:<repo-root>` for single-worker or review-only work.
  - `worktree` for parallel implementation or experiments that may touch overlapping files.
- Allowed files or directories.
- Files/directories explicitly out of scope.
- Whether the result is source-only, preview-only, or approved for production promotion.
- Required validation commands.
- Reporting requirements: changed files, validation result, deployment/dry-run status, and whether browser hard refresh is needed.

## Branch and worktree rules

- Use a normal feature branch when exactly one worker is editing the repo.
- Use separate worktrees/branches when multiple workers may edit concurrently.
- Do not run unrelated implementation cards in the same checkout at the same time.
- If two cards touch the same source files, link them with Kanban parent dependencies instead of relying on prose ordering.
- Review and deployment cards should normally use the main project checkout after the implementation diff has been integrated locally.

## GitHub approval gates

Specialist workers may prepare a diff and report validation results.

They must not do any of the following without explicit maintainer approval:

- create commits;
- push branches or tags;
- open, edit, merge, or close pull requests;
- publish releases;
- deploy production/live dashboard theme files.

When approval is granted, use conventional commit messages and include the validation result in the PR body or release note.

## Source-of-truth boundary

- Edit source under `variants/`, `shared/`, `scripts/`, `notes/`, or project docs.
- Treat `dist/` as generated deployable output. Keep it current when source changes.
- Treat live Dashboard theme files as deploy targets only.
- Never edit Hermes Agent core/dashboard source for theme polish from this project.
- Never commit secrets, local runtime files, cache files, or machine-specific state.

## Validation gates

Implementation cards must run:

```bash
python3 scripts/build.py
python3 scripts/validate.py
```

Review cards must also run:

```bash
python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir> --dry-run
```

Preview deployment cards may run:

```bash
python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir>
```

Production promotion cards must start blocked and remain blocked until explicit approval, then run:

```bash
python3 scripts/deploy.py --target-dir <dashboard-theme-dir> --dry-run
python3 scripts/deploy.py --target-dir <dashboard-theme-dir> --confirm-production
```

## Modern Clean invariants for Kanban specs

Repeat the relevant invariants in card bodies so specialists do not drift:

- Keep dashboard/theme/profile work out of Hermes Agent core.
- Edit one theme at a time unless the card explicitly targets shared rules.
- Light remains the accepted production base.
- Light and Dark render from one shared structural template and may differ only through their permitted colour maps; reject drift in spacing, layout, typography, behaviour, or active variant labels.
- Preserve soft grey/plain backgrounds, Ubuntu, Ubuntu Mono, square corners, all-caps UI chrome/buttons/badges, readable badges, and the darker Light warning orange `#7c2d12`.
- Preserve validation guards for parser-backed CSS syntax, cap reserve, Light/Dark structural parity, theme-switcher labels, sidebar behaviour, accessibility states, Kanban layout, Models menu clipping, and badge/button/header readability.

## Useful card template

```text
<title>

Repo: <repo-root>
Workspace: dir:<repo-root>
Branch/worktree: <normal branch | separate worktree required>
Stage: <implementation | review | preview deploy | visual acceptance | production promote>
Allowed scope: <files/directories>
Out of scope: Hermes Agent core; live dashboard theme files; unrelated variants; commits/pushes/PRs unless explicitly approved.

Task:
<concrete change>

Acceptance:
1. Run python3 scripts/build.py.
2. Run python3 scripts/validate.py.
3. If review stage, run python3 scripts/deploy-preview.py --target-dir <dashboard-theme-dir> --dry-run.
4. Confirm git diff is limited to the allowed scope.
5. Confirm no live dashboard theme files or Hermes core files were modified.

Report:
- changed files
- validation result
- deployment/dry-run status
- Git status summary
- refresh note, if relevant
```

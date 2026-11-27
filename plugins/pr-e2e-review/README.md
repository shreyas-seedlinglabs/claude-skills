# pr-e2e-review — a Claude Code skill

Tests what your merged PRs actually shipped. It reads the PRs, plans the tests from the diff and
walks the feature live in your own Chrome. Three senior reviewers then judge it: a staff
engineer, a product designer and a PM. The output is one HTML report with a Ship / Ship with
fixes / Block verdict.

## Install (2 minutes)

From Claude Code: `/plugin install pr-e2e-review --marketplace shreyas-seedlinglabs/claude-skills` — then restart. Or manually:

1. Copy this folder to `~/.claude/skills/pr-e2e-review/` (personal) or `<repo>/.claude/skills/pr-e2e-review/` (whole team via git).
2. Install the **Claude in Chrome** extension and connect it to Claude Code.
3. Have `gh` installed and logged in (`gh auth status`).
4. Optional: add `.claude/pr-e2e-review.md` to your repo (template in `references/project-config-template.md`) so it knows your env URLs and roles.

No other skills, plugins or memory needed.

## Use

In Claude Code, inside the repo:

- `test PR #795 end to end`
- `QA everything merged into develop today on https://dev.example.com`
- `is the release going to prod ready? engineer, design and PM review`
- `quick QA of PR #123` — smoke mode: happy path per entry point + high-risk cases only

Sign in to the app in Chrome yourself when asked. Claude never types passwords.

## What you get

`qa-<date>-pr<n>/report.html` (single file, screenshots embedded, safe to share) + `report.md` (paste into a PR/ticket) + `findings.json` (machine-readable, for re-runs) + `evidence.md` + `shots/`. Reports are built by `scripts/build_report.py`, so every report has the same shape and the rules (screenshot per finding, computed verdict and confidence) are enforced in code. Nothing is posted anywhere without your yes.

## Two hard rules

- **Never assume.** Every line in the report was checked live (or is marked not tested / code-only).
- **Screenshots in every report.** Each finding carries its screenshot, embedded so the HTML is one shareable file (`scripts/build_report.py`).

## Safety defaults

Creates only `QA-`-prefixed test data and lists it in the report for cleanup. Never deletes real
records, never sends messages to real users, and stays read-only on production unless you say otherwise.

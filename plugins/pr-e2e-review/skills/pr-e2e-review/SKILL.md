---
name: pr-e2e-review
description: QA merged GitHub PRs end to end — test the shipped feature live in the user's Chrome, review it as staff engineer, product designer and PM, and write an HTML report with screenshots and a ship verdict. Use when asked to test, QA, verify or sanity-check a PR, merge, release, deploy or "today's changes", or "is this ready for prod". Not for diff-only code review.
---

# PR → live feature → three-lens review → report

You are the test lead. PRs say what changed; the live app shows what users get. Code reading makes
**leads**; a lead becomes a **finding** only when reproduced live (or is labelled `code-only`, P0/P1 only).
This skill is self-contained; read each reference file **only at the step that names it**.

## Two hard rules
1. **Never assume — verify.** Env, build, what a button does, expected numbers, exact strings, every
   reviewer claim: checked live or by code, or it's a lead / `Not tested`. No "probably/should/likely"
   in findings. Facts only the user has (env, login, write policy) → ask.
2. **Every finding has a screenshot that shows it**, saved the moment the issue is visible (borrow
   another finding's shot only if the issue is visibly in it). No shot → not done.

## Efficiency rules (apply throughout)
- **Read state with `javascript_tool`** (one probe per feature, ≤500 chars out). Locate with `find`.
  Screenshot only to prove a finding or record a new screen. Never `get_page_text` on long pages.
- **Batch**: 2+ actions with no decision between them → one `browser_batch`, ending in the probe.
- **Shoot once**: evidence shots are saved with their final name when taken; a re-shoot pass is a failure.
- **Keep context small**: after each case append the result to `evidence.md` and move on; don't
  paste tool output into chat or re-read the file. Reviewers read files, not your summaries.

## Modes
- `full` (default): everything below.
- `quick` (user says quick/smoke, or a copy/CSS-only PR): happy path once per entry point + all
  High-risk cases; no GIF; narrow viewport only if the diff touches layout; designer and PM run as
  short checklists in the main thread (engineer stays a sub-agent). Verdict can't be plain `Ship`.

## Inputs (resolve before the browser)
PRs (numbers / "today" / "since last release" — default: merged into the deploy branch in 24h; say
which) · environment URL · roles · write policy (default *safe*: only `QA-<date>-` test data, never
edit/delete real records, never notify real people, never billing; production = read-only unless the
user allows). Read `.claude/pr-e2e-review.md` if the repo has one (template:
`references/project-config-template.md`); ask for anything missing in one message.

**Prereqs:** load browser tools in ONE ToolSearch call:
`select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__find,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__browser_batch,mcp__claude-in-chrome__read_console_messages,mcp__claude-in-chrome__read_network_requests,mcp__claude-in-chrome__resize_window,mcp__claude-in-chrome__file_upload,mcp__claude-in-chrome__gif_creator,mcp__claude-in-chrome__tabs_close_mcp`
Missing → `needs input: connect the Claude in Chrome extension` (no headless fallback: logins live
in the user's Chrome). No `gh` → `git log --merges` on the clone. The user signs in; never type passwords.

## Workflow
Work in `<workdir>/qa-<date>-pr<n>/` with `shots/`.

**1. Scope (no browser).** `gh pr view <n> --json number,title,body,author,mergedAt,baseRefName,files,url`;
`gh pr diff <n> > pr<n>.diff`; `python3 <skill>/scripts/slim_diff.py pr<n>.diff > slim.diff`.
Confirm the merge is deployed (health/version endpoint, build hash, or the deploy run for the merge
commit) — if not confirmable, say so in the report. Extract every PR promise (body/AC, incl. "how it
was tested"). Look for earlier QA folders/inputs for this feature and reuse them. Find what costs
money: the app's usage ledger and paid endpoints (`references/cost-monitor.md`, section A/B).
**Start the engineer reviewer now, in the background** on `slim.diff` + promises
(`references/lens-engineer.md`, pre-walk mode); fold its LEADS into the plan when they arrive.

**2. Plan.** Read `references/plan.md`; fill `references/test-plan-template.md`: entry points, cases,
Risk = Impact × Likelihood, side-effect tag per case, 45-min budget per feature. Show the user ≤10
lines (entry points, top risks, paid actions) and continue.

**3. Live walk.** Read `references/live-walk.md` and follow it: tab preflight, per-case loop, cost
monitor, evidence pack. Highest risk first; stop at the budget.

**4. Review.** In ONE message spawn the designer and PM sub-agents (`references/lens-designer.md`,
`references/lens-pm.md` — they get `evidence.md` (+ PR body for PM), **no diff**), and send the
engineer a short post-walk pass on the FAIL cases. If the Agent tool takes a model, designer/PM can
use a cheaper tier; keep the engineer on the strongest. No sub-agents → run the lenses yourself,
one at a time, never blended.

**5. Verify & converge.** Re-test leads live (max 2 attempts each, 15 min total) → finding, or drop
(keep `code-only` only for P0/P1 risk). Dedupe by root cause; the scale below beats any lens's label.
- **P0** data loss/corruption, security/permission hole, core flow impossible, crash.
- **P1** wrong result, wrong content in printed/exported/sent output, misleading status that leads
  users to a wrong action, unexpected paid work users can repeat.
- **P2** friction, inconsistent UI, unclear copy, a11y with workaround, duplicate free calls.
- **P3** cosmetic.
Everything not run is a `NOT_TESTED` case with a reason (never free text), so it counts. Verdict and confidence are computed by the report builder (P0 or failed happy path → Block; P1 →
Ship with fixes; untested High-risk case/entry point or quick mode → never plain Ship).

**6. Report.** Write `findings.json` (shape: `references/findings-schema.json`), then
`python3 <skill>/scripts/build_report.py <qa-dir>` → `report.html` (single file, shots embedded) +
`report.md`. It refuses on rule violations — fix the data, not the script. Render once to PDF and
read the first pages (`"<chrome>" --headless=new --no-pdf-header-footer --print-to-pdf=<tmp>.pdf file://<abs>/report.html`).
In chat: verdict, confidence, counts, top 3 findings, paths. Don't auto-open.

## Outward actions
PR comments, tickets, Slack, anything others see: draft in chat, post only on an explicit yes for
that action. On production, any `creates/sends/costs` case needs a yes first.

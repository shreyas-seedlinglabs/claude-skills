# Step 2 — the test plan

Fill `test-plan-template.md` in this order. Diff-reading patterns: `diff-to-tests.md`.

## a. Entry points
Every way the feature's state comes into being: create manually · import/upload · open/edit existing ·
reopen draft/resume · duplicate/clone/template · deep link/refresh. Find them in the diff and the UI.
Each row gets a case, or a reason ("no import path", "needs a role we lack"). These are scheduled in
the first pass — never discovered at the end.

## b. Cases
- Every PR promise (body/AC, incl. "how it was tested" claims — reproduce them).
- Happy path once per entry point.
- Every new diff branch: validation message, limit, guard, empty/error state.
- Boundaries per validated input: invalid-low, boundary, typical, cap, over-cap.
- Feature invariants: write 2–5 facts that must always agree (status indicator vs fields, totals sum,
  generated/printed output matches config) — check them in the probe after every mutating action.
- Roles: the lowest role that must be denied (or "roles not tested: X because …").
- Regression: one case on another screen per shared component/util the diff edited.
- Viewports: 1440 and the narrowest the window reaches (record px).
- Engineer pre-walk LEADS become cases.

## c. Risk and budget
Risk = Impact × Likelihood (H/M/L).
- Impact H: wrong saved data, wrong printed/exported/sent output, money/cost, security. M: blocked flow,
  misleading UI. L: cosmetic/copy.
- Likelihood H: new logic with no unit test. M: changed logic with tests. L: untouched/copy-only.
Read the PR's own tests first: unit-tested branches get one live smoke case; live time goes to
integration (setting → output), persisted state, server payloads and cost.
Run highest risk first; **45 min live per feature**. Out of time → remaining cases `NOT_TESTED`
reason `budget` — but never an HH case and never an entry point.

## d. Side-effect tag per case: `none | creates | sends | costs`
- `none` cases (validation, invalid input) assert by **reading state** — never press the primary action.
- Press Submit/Generate only in `creates/costs` cases, once per feature unless the user allows more.
- `sends` only with test-account recipients and a permitting write policy; else `NOT_TESTED` (would
  notify real people). On production every `creates/sends/costs` case needs the user's yes.

# Step 3 — live walk

## Tab preflight (before the first case)
1. `tabs_context_mcp`, then a **new tab**; never use the user's tabs.
2. Navigate; immediately `read_console_messages` and `read_network_requests` with `clear: true`
   (they record only from their first call).
3. One benign reload; if `read_network_requests` is still empty, write `network: unverified` in
   evidence.md and rely on the resource-log snippet (`cost-monitor.md` C).
4. Confirm the signed-in user/role with a `javascript_tool` read of the account chip.
5. Write the feature's **probe**: one `javascript_tool` snippet returning ≤500 chars — status/footer
   text, totals, visible error texts, key field values, the invariants from the plan, and
   `scrollWidth > innerWidth`. Example shape:
   `JSON.stringify({status: q('footer')?.innerText, errors:[...document.querySelectorAll('[role=alert],.error')].map(e=>e.innerText).slice(0,5), total: q('#total')?.value})`

## Per-case loop
1. Act — one `browser_batch` (clicks/types/waits) ending in the probe.
2. Judge from the probe. Need to find an element → `find` (or `read_page filter:"interactive"`
   scoped with `ref_id`). A screenshot is not a way to look around.
3. Shoot only if the case FAILs, shows a finding, or reaches a new screen: `computer` screenshot or
   `zoom` on the region, `save_to_disk: true`, **no `scale`**; copy the returned file to
   `shots/<caseID>-<slug>.jpg` right away. Frame the issue so the error and the contradicting signal
   are both visible. ~15 shots per feature is normal.
4. If the case is `creates/costs`, or anything unexpected fired: cost check (`cost-monitor.md`).
5. Append to evidence.md: `### <ID> <title> — PASS|FAIL|BLOCKED|NOT_TESTED · Risk · Tag · Entry`,
   steps, expected, actual (verbatim strings), shot file, and for FAILs the `diff:path:Lx-Ly` the
   behaviour comes from if you know it. Don't re-read the file.

For each new screen also write one `SCREEN` note (layout, what draws the eye, oddities, every string
verbatim, shot file) — the designer works from these instead of images. One `get_page_text` is
allowed per SCREEN note on a short page; on long pages read the element instead.

## Rules
- **Uploads:** `find` the `input[type=file]`, then `file_upload` with an absolute path. Never click
  "Choose file" (native picker).
- **Viewports:** `resize_window`; the OS clamps (macOS Chrome ≈500px). Record the width you got.
- **Dialogs:** don't trigger native alert/confirm/prompt; if one freezes the tab, ask the user to dismiss it.
- **Stop rules:** 2 failed attempts at one action → BLOCKED with what you tried. Budget reached →
  remaining non-HH cases `NOT_TESTED: budget`.
- **Recovery:** redirected to login → `needs input: sign in again as <role>`, then resume from the
  last case in evidence.md. Tool disconnect → retry once, then stop and report what you have.
- **GIF** (`gif_creator`) of the happy path in full mode only.
- End: `tabs_close_mcp` your tab. List every record created under "Test data" in evidence.md.

## evidence.md skeleton
`# Evidence — <env> — build <sha|unconfirmed> — network <verified|unverified>`
PRs + promises · feature cards · paid-endpoint list / ledger · plan table · case results · SCREEN
notes · console (CONSOLE-n) · network (NET-n) · cost ledger · test data.

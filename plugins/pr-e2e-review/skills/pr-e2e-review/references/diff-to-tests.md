# Turning a diff into test cases

Read the diff for *behaviour*, not style. Each pattern below becomes at least one test case.

| In the diff | Test case to write |
|---|---|
| New route/page/component | Reach it from the real entry point (menu, link), not just the URL. Deep-link + refresh it. |
| `if`/guard/early return | One case per branch; especially the "else" users hit by accident. |
| Validation (zod/yup/regex/`required`/`max`) | Submit empty, at limit, over limit, wrong type; read the exact message. |
| New error string | Trigger it. If you can't, it's a lead for the engineer lens. |
| Loading/empty/error component | Get the screen into that state (empty account, slow network via retries, bad input). |
| Feature flag / role check | Test with flag on and off if possible; test as a role that should be denied. |
| API change (new field, renamed param) | Watch the network call; confirm UI handles missing/null field. |
| Totals, counts, percentages, dates | Recompute by hand from what's on screen; check timezone and rounding. |
| Pagination/limits/caps | Go one past the cap. |
| Background job / async / polling | Wait it out; leave the page and come back; check it doesn't duplicate. |
| Shared util/component edited | Visit 1–2 other screens that use it (grep usages) — regression cases. |
| Migration / data backfill | Look at an old record created before the merge. |
| Copy-only change | Read it in context on screen; check it fits on narrow. |
| Deleted code | Confirm the old behaviour is really gone and nothing links to it. |

Find usages quickly: `git grep -n "<ComponentName>"` on the merge commit.
Find the merge commit: `gh pr view <n> --json mergeCommit -q .mergeCommit.oid`.

# Test plan — <feature name>

PRs: #… #…   Env: <url>   Roles: <…>   Write policy: safe | read-only | full   Budget: 45 min

## Entry points (every way this state comes into being)
| Entry point | Exists here? | Case(s) or reason |
|---|---|---|
| Create manually | yes/no | F1-T1 |
| Import / upload | yes/no | F1-T8 — or "no import path" |
| Open / edit existing | yes/no | … |
| Reopen draft / resume | yes/no | … |
| Duplicate / clone / template | yes/no | … |
| Deep link / refresh mid-flow | yes/no | … |

## PR's own tests
Unit-tested branches (one live smoke each): …
Not unit-tested (spend live time here): …

## Cases — run in Risk order (H×H first)
| ID | Source | Type | Role | Steps (short) | Expected | Impact | Likelihood | Risk | Side effect |
|---|---|---|---|---|---|---|---|---|---|
| F1-T1 | PR promise | Happy path | <role> | … | … | H | H | **HH** | creates, costs |
| F1-T2 | diff branch | Validation | <role> | … (read state; don't press Make) | exact message "…" | H | M | HM | none |
| F1-T3 | boundary | Edge input | <role> | value = cap+1 | … | M | M | MM | none |
| F1-T4 | role | Permission | <low role> | … | denied / hidden + server rejects | H | L | HL | none |
| F1-T5 | shared component | Regression | <role> | <other screen using it> | unchanged | M | M | MM | none |
| F1-T6 | layout | Viewport (narrowest reachable — record px) | <role> | main screen | usable, no overflow | L | M | LM | none |

Paid actions planned: <which cases, how many times> · Sends to people: <none / test accounts only>

Not testing (and why — environment/permission/policy, or `budget` after all High-risk cases ran): …

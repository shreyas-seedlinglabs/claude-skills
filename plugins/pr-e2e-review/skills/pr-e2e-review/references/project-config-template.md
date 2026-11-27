# Optional per-repo config — save as `.claude/pr-e2e-review.md` in your repo

The skill reads this if present, so it doesn't have to ask every run. Never put passwords here.

```markdown
## Environments
| Branch merged into | Deploys to | How to confirm the deployed build |
|---|---|---|
| develop | https://dev.example.com | GET https://api.dev.example.com/health → `commit` |
| staging | https://staging.example.com | page footer shows short SHA |
| main | https://app.example.com (PRODUCTION — read-only) | release tag |

## Roles to test as
- admin — sign in as your own admin test account
- member — …
- viewer — should be denied on admin screens

## Test data rules
- Use org/workspace "<sandbox name>"; prefix every created record `QA-<date>-`.
- Never send notifications/emails to real users; never touch billing.

## Paid / side-effect endpoints (the cost monitor uses this list instead of guessing)
| Endpoint | What it costs | Expected per action |
|---|---|---|
| POST /api/…/generate | LLM generation | 1 per "Generate" press |
| POST /api/…/parse | OCR + LLM parse of an upload | 1 per file |
| POST /api/notify | email/SMS | never in QA |

## Product words
Glossary of the terms end users know (so the designer/PM lenses flag internal jargon).
```

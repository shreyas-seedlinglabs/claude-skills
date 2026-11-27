# claude-skills

Claude Code plugins by shreyas-seedlinglabs.

## pr-e2e-review

QA a merged GitHub PR end to end. Claude reads the PR, plans tests from the diff (risk-first, every
entry point), tests the shipped feature live in your Chrome, gets a staff engineer, product designer
and PM review, tracks what the run spent on AI/paid calls, and builds a single-file HTML report with
screenshots and a ship verdict. It never posts anywhere without your yes.

### Install

One step (Claude Code 2.1.275+):

```
/plugin install pr-e2e-review --marketplace shreyas-seedlinglabs/claude-skills
```

Or in two steps:

```
/plugin marketplace add shreyas-seedlinglabs/claude-skills
/plugin install pr-e2e-review@shreyas-skills
```

Then restart Claude Code.

**You also need**
- The [Claude in Chrome](https://claude.ai/chrome) extension, signed in to claude.ai with the same account as Claude Code.
- GitHub CLI logged in (`gh auth status`).
- Python 3 (for the diff slimmer and report builder; standard library only).

### Use (inside your repo)

- `test PR #123 end to end`
- `quick QA of PR #123`
- `QA everything merged into develop today on https://dev.example.com`

Sign in to your app in Chrome when asked — Claude never types passwords. Optional per-repo settings
(environments, roles, paid endpoints): see `plugins/pr-e2e-review/skills/pr-e2e-review/references/project-config-template.md`.

### Update

```
/plugin marketplace update shreyas-skills
```

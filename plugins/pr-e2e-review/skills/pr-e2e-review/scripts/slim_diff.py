#!/usr/bin/env python3
"""Shrink a unified diff to what a reviewer needs.

Usage: python3 slim_diff.py pr123.diff [--max-lines 300] > slim.diff

Drops: tests/specs/fixtures/snapshots/cassettes, lockfiles, generated/minified/vendored files,
binaries, pure renames, and pure-deletion files (listed, not shown). Truncates any remaining file
section past --max-lines (hunk headers kept so the reader can grep the full diff by path).
Prints a summary table first: every file with +/- and kept/dropped reason.
"""
import re, sys

DROP = [
    (r"(^|/)(__tests__|tests?|spec|specs|__snapshots__|fixtures|cassettes|e2e)/|\.(test|spec)\.[a-z]+$|_test\.(py|go)$|(^|/)test_[^/]+\.py$|\.snap$", "test"),
    (r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|poetry\.lock|Cargo\.lock|go\.sum|uv\.lock|Gemfile\.lock|composer\.lock)$|requirements[^/]*\.txt$", "lockfile"),
    (r"(^|/)(dist|build|vendor|node_modules|generated|__generated__|\.next)/|\.min\.(js|css)$|\.map$|\.pb\.go$|_pb2\.py$|(^|/)alembic/baseline/", "generated"),
    (r"\.(png|jpe?g|gif|webp|ico|pdf|woff2?|ttf|eot|mp4|zip|docx?|xlsx?)$", "binary"),
]

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return 2
    max_lines = int(a[a.index("--max-lines") + 1]) if "--max-lines" in a else 300
    text = open(a[0], encoding="utf-8", errors="replace").read()
    parts = re.split(r"(?m)^(?=diff --git )", text)
    rows, kept = [], []
    for p in parts:
        if not p.startswith("diff --git"): continue
        m = re.match(r"diff --git a/(\S+) b/(\S+)", p); path = m.group(2) if m else "?"
        body = p.splitlines()
        add = sum(1 for l in body if l.startswith("+") and not l.startswith("+++"))
        rem = sum(1 for l in body if l.startswith("-") and not l.startswith("---"))
        reason = next((r for rx, r in DROP if re.search(rx, path)), None)
        if not reason and "Binary files" in p: reason = "binary"
        if not reason and add == 0 and rem == 0: reason = "rename/mode only"
        if not reason and add == 0 and "deleted file mode" in p: reason = "deleted file"
        rows.append((path, add, rem, reason or "kept"))
        if reason: continue
        if len(body) > max_lines:
            hunks = [l for l in body[max_lines:] if l.startswith("@@")]
            body = body[:max_lines] + [f"… truncated {len(p.splitlines()) - max_lines} lines; remaining hunks:"] + hunks
        kept.append("\n".join(body))
    w = max([len(r[0]) for r in rows] + [4])
    out = [f"# slim diff of {a[0]} — {sum(r[3]=='kept' for r in rows)} of {len(rows)} files shown"]
    out += [f"#  {r[0]:<{w}}  +{r[1]:<5} -{r[2]:<5} {r[3]}" for r in rows]
    print("\n".join(out) + "\n\n" + "\n".join(kept))
    return 0

if __name__ == "__main__":
    sys.exit(main())

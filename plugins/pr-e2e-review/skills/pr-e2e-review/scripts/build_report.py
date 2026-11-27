#!/usr/bin/env python3
"""Build the PR QA report (report.html + report.md) from findings.json.

Usage: python3 build_report.py <qa-dir>
  reads  <qa-dir>/findings.json and images in <qa-dir>/shots/
  writes <qa-dir>/report.html (self-contained, screenshots as base64) and <qa-dir>/report.md
Exit 1 with every violation listed (nothing written) if findings.json breaks a rule.

findings.json (annotated example: references/findings-schema.json):
  meta: {title, env, build, deploy_confirmed: bool, date, tester, roles: [str], mode: full|quick,
         prs: [{number: int, title, author, merged, base}], notes?}
  verdict_reason: str
  cases: [{id, title, entry_point, risk: HH..LL (impact then likelihood), tag: none|creates|sends|costs
           (comma-joined ok), happy_path?: bool, result: PASS|FAIL|BLOCKED|PARTIAL|NOT_TESTED, note,
           reason (required when NOT_TESTED/BLOCKED)}]
  entry_points: [{name, status: tested|not applicable|not tested, cases: [id], reason}]
  findings: [{id, severity: P0-P3, title, lenses: [str], pr, confidence: reproduced|code-only, steps: [str],
              expected, actual, cause?, fix, copy?: [{current, proposed}], shots: [{file, caption}],
              shot_ref?: finding id, owner?}]
  lens_summaries: {engineer, designer, pm}    good: [str]
  cost: {capture: ledger read|network verified|perf-log only|not measured,
         rows: [{case, tag, work, calls, tokens, cost, source: A|B|C|D, expected: bool, note}]}
  test_data, console, network, dropped, recordings: [str]   (untested work = NOT_TESTED cases, never free text)

Computed here, never typed by the agent: severity counts, confidence (full / partial — run of total),
verdict (Block: any P0 or failed happy-path case; Ship with fixes: any P1; else Ship, downgraded to
"Ship with fixes — coverage partial" when coverage is partial, an entry point is not tested, or mode is quick).
Rules: every finding has a screenshot (own file in shots/ or shot_ref to a finding that has one);
code-only only for P0/P1; NOT_TESTED/BLOCKED cases and untested/n.a. entry points need a reason;
an HH case can't be skipped for "budget"; ids unique.
"""
import base64, json, mimetypes, sys
from html import escape
from pathlib import Path

SEV = ["P0", "P1", "P2", "P3"]
SEV_NAME = {"P0": "Blocker", "P1": "Major", "P2": "Minor", "P3": "Polish"}
RISKS = {a + b for a in "HML" for b in "HML"}
TAGS = {"none", "creates", "sends", "costs"}
RESULTS = {"PASS", "FAIL", "BLOCKED", "PARTIAL", "NOT_TESTED"}
EP_STATUS = {"tested", "not applicable", "not tested"}
CAPTURE = {"ledger read", "network verified", "perf-log only", "not measured"}
LISTS = ["good", "test_data", "console", "network", "dropped", "recordings"]


def e(s):
    return escape(str(s), quote=True)


def validate(d, shots):
    err = []

    def need(obj, key, typ, where):
        v = obj.get(key) if isinstance(obj, dict) else None
        if not isinstance(v, typ) or (typ is str and not v.strip()):
            err.append(f"{where}.{key}: required {getattr(typ, '__name__', 'value')}")
            return None
        return v

    def enum(obj, key, allowed, where):
        v = obj.get(key)
        if v not in allowed:
            err.append(f"{where}.{key}: {v!r} not one of {sorted(allowed)}")

    m = need(d, "meta", dict, "root") or {}
    for k in ["title", "env", "build", "date", "tester"]:
        need(m, k, str, "meta")
    need(m, "deploy_confirmed", bool, "meta")
    need(m, "roles", list, "meta")
    enum(m, "mode", {"full", "quick"}, "meta")
    for i, p in enumerate(need(m, "prs", list, "meta") or []):
        need(p, "number", int, f"meta.prs[{i}]")
        for k in ["title", "author", "merged", "base"]:
            need(p, k, str, f"meta.prs[{i}]")
    need(d, "verdict_reason", str, "root")
    cases = need(d, "cases", list, "root") or []
    ids = set()
    if d.get("not_tested_summary"):
        err.append("not_tested_summary is not allowed: list each untested item as a NOT_TESTED case with a reason, so confidence counts it")
    for i, c in enumerate(cases):
        w = f"cases[{i}]({c.get('id', '?')})"
        for k in ["id", "title", "entry_point", "note"]:
            need(c, k, str, w)
        if c.get("id") in ids:
            err.append(f"{w}: duplicate case id {c.get('id')!r}")
        ids.add(c.get("id"))
        enum(c, "risk", RISKS, w)
        enum(c, "result", RESULTS, w)
        if not set(str(c.get("tag", "")).replace(" ", "").split(",")) <= TAGS:
            err.append(f"{w}.tag: {c.get('tag')!r} must be none|creates|sends|costs (comma-joined)")
        if "happy_path" in c and not isinstance(c["happy_path"], bool):
            err.append(f"{w}.happy_path: must be bool")
        reason = str(c.get("reason") or "").strip()
        if c.get("result") == "PARTIAL" and not reason:
            err.append(f"cases[{i}]({c.get('id', '?')}): PARTIAL case needs a reason (what part was not run)")
        if c.get("result") in ("NOT_TESTED", "BLOCKED") and not reason:
            err.append(f"{w}: {c.get('result')} case needs a reason")
        if c.get("risk") == "HH" and c.get("result") == "NOT_TESTED" and "budget" in reason.lower():
            err.append(f"{w}: HH case can't be skipped for budget — test it")
    for i, p in enumerate(need(d, "entry_points", list, "root") or []):
        w = f"entry_points[{i}]({p.get('name', '?')})"
        need(p, "name", str, w)
        enum(p, "status", EP_STATUS, w)
        for cid in p.get("cases", []):
            if cid not in ids:
                err.append(f"{w}: unknown case {cid!r}")
        if p.get("status") != "tested" and not str(p.get("reason") or "").strip():
            err.append(f"{w}: '{p.get('status')}' entry point needs a reason")
    fs = need(d, "findings", list, "root") or []
    fids, has_shot = set(), {}
    for i, f in enumerate(fs):
        w = f"findings[{i}]({f.get('id', '?')})"
        for k in ["id", "title", "pr", "expected", "actual", "fix"]:
            need(f, k, str, w)
        need(f, "lenses", list, w)
        need(f, "steps", list, w)
        enum(f, "severity", set(SEV), w)
        enum(f, "confidence", {"reproduced", "code-only"}, w)
        if f.get("id") in fids:
            err.append(f"{w}: duplicate finding id {f.get('id')!r}")
        fids.add(f.get("id"))
        if f.get("confidence") == "code-only" and f.get("severity") not in ("P0", "P1"):
            err.append(f"{w}: code-only finding must be reproduced or dropped (only P0/P1 may stay code-only)")
        ok = False
        for j, s in enumerate(f.get("shots") or []):
            if not isinstance(s, dict) or not s.get("file") or not str(s.get("caption", "")).strip():
                err.append(f"{w}.shots[{j}]: needs file and caption")
            elif not (shots / s["file"]).is_file():
                err.append(f"{w}.shots[{j}]: file not found: shots/{s['file']}")
            else:
                ok = True
        has_shot[f.get("id")] = ok
        for j, c in enumerate(f.get("copy") or []):
            if not (isinstance(c, dict) and c.get("current") and c.get("proposed")):
                err.append(f"{w}.copy[{j}]: needs current and proposed")
    for i, f in enumerate(fs):
        if has_shot.get(f.get("id")):
            continue
        ref = f.get("shot_ref")
        if not ref:
            err.append(f"findings[{i}]({f.get('id', '?')}): no screenshot — add a shot or shot_ref (no finding without a screenshot)")
        elif not has_shot.get(ref):
            err.append(f"findings[{i}]({f.get('id', '?')}): shot_ref {ref!r} is not a finding with its own screenshot")
    ls = need(d, "lens_summaries", dict, "root") or {}
    for k in ["engineer", "designer", "pm"]:
        need(ls, k, str, "lens_summaries")
    cost = need(d, "cost", dict, "root") or {}
    enum(cost, "capture", CAPTURE, "cost")
    for i, r in enumerate(cost.get("rows", [])):
        enum(r, "source", set("ABCD"), f"cost.rows[{i}]")
        if not isinstance(r.get("expected"), bool):
            err.append(f"cost.rows[{i}].expected: must be bool")
    for k in LISTS:
        if not isinstance(d.get(k, []), list):
            err.append(f"root.{k}: must be a list of strings")
    return err


def compute(d):
    fs = sorted(d["findings"], key=lambda f: (SEV.index(f["severity"]), f["id"]))
    counts = {s: sum(f["severity"] == s for f in fs) for s in SEV}
    total = len(d["cases"])
    run = sum(c["result"] not in ("NOT_TESTED", "BLOCKED") for c in d["cases"])
    part = sum(c["result"] == "PARTIAL" for c in d["cases"])
    conf = ("full" if run == total and not part
            else f"partial — {run} of {total} cases run" + (f", {part} partial" if part else ""))
    if counts["P0"] or any(c.get("happy_path") and c["result"] == "FAIL" for c in d["cases"]):
        v = "Block"
    elif counts["P1"]:
        v = "Ship with fixes"
    else:
        v = "Ship"
    partial = (run != total or d["meta"]["mode"] == "quick"
               or any(p["status"] == "not tested" for p in d["entry_points"]))
    if v == "Ship" and partial:
        v = "Ship with fixes — coverage partial"
    return fs, counts, conf, v


CSS = """:root{--bg:#f7f7f5;--card:#fff;--ink:#1c1d1f;--mut:#5f6368;--line:#e3e3df;--soft:#f0f0ec;
--P0:#c5221f;--P1:#d9590b;--P2:#b38600;--P3:#5f6f86;--ok:#1e7d3a;--bad:#c5221f;--warn:#a86400;--acc:#3557c4}
@media (prefers-color-scheme:dark){:root{--bg:#141517;--card:#1d1f22;--ink:#e8e8e6;--mut:#a3a7ad;--line:#33363b;
--soft:#26292d;--P0:#ff6b61;--P1:#ff9a4d;--P2:#e6be3c;--P3:#9aaccc;--ok:#5cc87a;--bad:#ff6b61;--warn:#e0a640;--acc:#8ea8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 16px 64px}h1{font-size:26px;line-height:1.25;margin:0 0 6px}
h2{font-size:19px;margin:36px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--line)}h3{font-size:16px;margin:4px 0 8px}
.mut{color:var(--mut)}.small{font-size:13px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:12px 0}
.pill{display:inline-block;padding:4px 14px;border-radius:99px;font-weight:700;color:#fff;margin:10px 0 4px}
.v-Block{background:var(--bad)}.v-Ship{background:var(--ok)}.v-fix{background:var(--warn)}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:16px 0}.tile{background:var(--card);border:1px solid var(--line);
border-radius:12px;padding:12px;border-top:4px solid}.tile b{font-size:28px;display:block;line-height:1.1}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card)}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{background:var(--soft);font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:0}td:first-child{white-space:nowrap}.r-PASS{color:var(--ok);font-weight:700}.r-FAIL{color:var(--bad);font-weight:700}
.r-BLOCKED,.r-PARTIAL{color:var(--warn);font-weight:700}.r-NOT_TESTED{color:var(--mut);font-weight:700}tr.unexp td{background:rgba(197,34,31,.09)}
.find{border-left:6px solid;padding-left:18px}.sev{font-weight:700;font-size:13px;letter-spacing:.02em}
.tag{display:inline-block;font-size:12px;padding:1px 8px;border-radius:99px;background:var(--soft);border:1px solid var(--line);margin:0 4px 4px 0}
dl{display:grid;grid-template-columns:110px 1fr;gap:6px 14px;margin:10px 0}dt{font-weight:600;color:var(--mut)}dd{margin:0;min-width:0;overflow-wrap:anywhere}
dd ol{margin:0;padding-left:20px}.copy{display:grid;grid-template-columns:1fr auto 1fr;gap:8px;align-items:center;margin:6px 0}
.copy div{background:var(--soft);border-radius:8px;padding:8px 10px;font-size:14px}.copy s{color:var(--mut)}
figure{margin:12px 0 0}figure img{max-width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
figcaption{font-size:13px;color:var(--mut);margin-top:6px}.lens{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
ul{padding-left:20px;margin:6px 0}code{font-size:13px}
@media (max-width:600px){.tiles{grid-template-columns:repeat(2,1fr)}.lens{grid-template-columns:1fr}dl{grid-template-columns:1fr}
dt{margin-top:6px}.copy{grid-template-columns:1fr}.copy>span{display:none}h1{font-size:22px}}
@media print{body{background:#fff}.tile,.lens .card,tr,.copy{break-inside:avoid}figure{break-inside:avoid}
figure img{max-height:105mm;width:auto}h2,h3,.sev{break-after:avoid}}"""


def table(head, rows, cls=None):
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    body = "".join(f'<tr{f" class={chr(34)}{c}{chr(34)}" if c else ""}>' + "".join(
        f"<td>{x}</td>" for x in r) + "</tr>" for r, c in zip(rows, cls or [None] * len(rows)))
    return f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def ul(items):
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>" if items else '<p class="mut">None.</p>'


def data_uri(p):
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def not_tested_line(d):
    bits = [f'{c["id"]} {c["title"]} ({c["reason"]})' for c in d["cases"] if c["result"] == "NOT_TESTED"]
    bits += [f'{p["name"]} ({p["reason"]})' for p in d["entry_points"] if p["status"] == "not tested"]
    return "; ".join(bits) or "Nothing — every case was run."


def render_html(d, shots, fs, counts, conf, verdict):
    m, o = d["meta"], []
    vcls = "v-Block" if verdict == "Block" else "v-Ship" if verdict == "Ship" else "v-fix"
    o.append(f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">"
             f"<title>{e(m['title'])}</title><style>{CSS}</style></head><body><main>")
    o.append(f"<h1>{e(m['title'])}</h1><div class=\"mut small\">{e(m['date'])} · {e(m['env'])} · build {e(m['build'])} · "
             f"deploy confirmed: {'yes' if m['deploy_confirmed'] else 'NO'} · roles: {e(', '.join(m['roles']))} · tester: {e(m['tester'])}</div>")
    o.append(f'<div class="pill {vcls}">{e(verdict)}</div><p>{e(d["verdict_reason"])}</p>'
             f'<div class="small"><b>Confidence:</b> {e(conf)} · <b>Mode:</b> {e(m["mode"])}</div>')
    if m.get("notes"):
        o.append(f'<p class="mut small">{e(m["notes"])}</p>')
    o.append('<div class="tiles">' + "".join(f'<div class="tile" style="border-top-color:var(--{s})"><b>{counts[s]}</b>'
             f'<span class="small">{s} {SEV_NAME[s]}</span></div>' for s in SEV) + "</div>")
    o.append("<h2>PRs</h2>" + table(["PR", "Title", "Author", "Merged", "Base"], [
        [f"#{p['number']}", e(p["title"]), e(p["author"]), e(p["merged"]), e(p["base"])] for p in m["prs"]]))
    o.append("<h2>Entry points</h2>" + table(["Entry point", "Status", "Cases", "Reason"], [
        [e(p["name"]), e(p["status"]), e(", ".join(p.get("cases", []))), e(p.get("reason", ""))] for p in d["entry_points"]]))
    o.append("<h2>Coverage</h2>" + table(["ID", "Case", "Entry", "Risk", "Tag", "Result", "Note"], [
        [e(c["id"]) + (" ★" if c.get("happy_path") else ""), e(c["title"]), e(c["entry_point"]), e(c["risk"]), e(c["tag"]),
         f'<span class="r-{e(c["result"])}">{e(c["result"].replace("_", " "))}</span>',
         e(c["note"] + (f" — {c['reason']}" if c.get("reason") and c["reason"].strip() not in c["note"] else ""))] for c in d["cases"]]))
    o.append(f'<p class="small"><b>Not tested:</b> {e(not_tested_line(d))}</p><h2>Findings</h2>')
    for f in fs:
        tags = [*f["lenses"], f["pr"], f["confidence"]] + ([f"owner: {f['owner']}"] if f.get("owner") else [])
        o.append(f'<div class="card find" style="border-left-color:var(--{f["severity"]})"><div class="sev" style="color:var(--{f["severity"]})">'
                 f'{f["severity"]} {SEV_NAME[f["severity"]]} · {e(f["id"])}</div><h3>{e(f["title"])}</h3>'
                 + "".join(f'<span class="tag">{e(t)}</span>' for t in tags) + "<dl>")
        o.append("<dt>Steps</dt><dd><ol>" + "".join(f"<li>{e(s)}</li>" for s in f["steps"]) + "</ol></dd>")
        for k in ["expected", "actual", "cause", "fix"]:
            if f.get(k):
                o.append(f"<dt>{k.title()}</dt><dd>{e(f[k])}</dd>")
        o.append("</dl>")
        for c in f.get("copy") or []:
            o.append(f'<div class="copy"><div><s>{e(c["current"])}</s></div><span>→</span><div>{e(c["proposed"])}</div></div>')
        for s in f.get("shots") or []:
            o.append(f'<figure><img src="{data_uri(shots / s["file"])}" alt="{e(s["caption"])}">'
                     f'<figcaption>{e(s["caption"])}</figcaption></figure>')
        if not f.get("shots") and f.get("shot_ref"):
            o.append(f'<p class="small mut">Screenshot: see {e(f["shot_ref"])}</p>')
        o.append("</div>")
    ls = d["lens_summaries"]
    o.append('<h2>By lens</h2><div class="lens">' + "".join(f'<div class="card"><h3>{t}</h3><p>{e(ls[k])}</p></div>' for k, t in [
        ("engineer", "Staff engineer"), ("designer", "Product designer"), ("pm", "Product manager")]) + "</div>")
    o.append("<h2>What's good</h2>" + ul(d.get("good", [])))
    cost = d["cost"]
    o.append(f"<h2>Cost &amp; side effects</h2><p class=small><b>Capture:</b> {e(cost['capture'])}</p>")
    if cost.get("rows"):
        rows = cost["rows"]
        o.append(table(["Case", "Tag", "Work", "Calls", "Tokens", "Cost", "Src", "Expected", "Note"], [
            [e(r.get(k, "")) for k in ["case", "tag", "work", "calls", "tokens", "cost", "source"]]
            + ["yes" if r["expected"] else "<b>NO</b>", e(r.get("note", ""))] for r in rows],
            ["" if r["expected"] else "unexp" for r in rows]))
    o.append("<h2>Appendix</h2>")
    for k, t in [("test_data", "Test data created"), ("console", "Console"), ("network", "Network"),
                 ("dropped", "Dropped leads (not reproduced)"), ("recordings", "Recordings")]:
        o.append(f"<h3>{t}</h3>" + ul(d.get(k, [])))
    o.append("</main></body></html>")
    return "\n".join(o)


def render_md(d, fs, counts, conf, verdict):
    m, o = d["meta"], []
    o += [f"# {m['title']}", "", f"{m['date']} · {m['env']} · build {m['build']} · deploy confirmed: "
          f"{'yes' if m['deploy_confirmed'] else 'NO'} · roles: {', '.join(m['roles'])} · tester: {m['tester']}", "",
          f"**Verdict: {verdict}.** {d['verdict_reason']}", "", f"Confidence: {conf} · Mode: {m['mode']}", "",
          " · ".join(f"{s} {counts[s]}" for s in SEV), "", "## PRs"]
    o += [f"- #{p['number']} {p['title']} — {p['author']}, merged {p['merged']} → {p['base']}" for p in m["prs"]]
    o += ["", "## Entry points"] + [f"- {p['name']}: {p['status']}" + (f" ({p['reason']})" if p.get("reason") else "")
                                     for p in d["entry_points"]]
    o += ["", "## Coverage", "", "| ID | Case | Risk | Result | Note |", "|---|---|---|---|---|"]
    o += [f"| {c['id']} | {c['title']} | {c['risk']} | {c['result']} | {c['note']}"
          + (f" — {c['reason']}" if c.get("reason") else "") + " |" for c in d["cases"]]
    o += ["", f"**Not tested:** {not_tested_line(d)}", "", "## Findings"]
    for f in fs:
        o += ["", f"### {f['severity']} · {f['id']} — {f['title']}",
              f"_{', '.join(f['lenses'])} · {f['pr']} · {f['confidence']}" + (f" · owner {f['owner']}" if f.get("owner") else "") + "_",
              "", "Steps: " + " ".join(f"{i}. {s}" for i, s in enumerate(f["steps"], 1))]
        o += [f"{k.title()}: {f[k]}" for k in ["expected", "actual", "cause", "fix"] if f.get(k)]
        o += [f"- `{c['current']}` → `{c['proposed']}`" for c in f.get("copy") or []]
        o += [f"![{s['caption']}](shots/{s['file']})" for s in f.get("shots") or []]
        if not f.get("shots") and f.get("shot_ref"):
            o.append(f"Screenshot: see {f['shot_ref']}")
    ls = d["lens_summaries"]
    o += ["", "## By lens", f"- **Engineer:** {ls['engineer']}", f"- **Designer:** {ls['designer']}", f"- **PM:** {ls['pm']}",
          "", "## What's good"] + [f"- {g}" for g in d.get("good", [])]
    o += ["", "## Cost & side effects", f"Capture: {d['cost']['capture']}"]
    o += [f"- {r.get('case')} [{r.get('tag')}] {r.get('work')}: {r.get('calls')} calls, {r.get('tokens')} tokens, {r.get('cost')} "
          f"(src {r.get('source')}){'' if r['expected'] else ' **UNEXPECTED**'} {r.get('note', '')}".rstrip() for r in d["cost"].get("rows", [])]
    o += ["", "## Appendix"]
    for k, t in [("test_data", "Test data"), ("console", "Console"), ("network", "Network"),
                 ("dropped", "Dropped leads"), ("recordings", "Recordings")]:
        o += [f"**{t}:**"] + [f"- {x}" for x in d.get(k, [])] + ([] if d.get(k) else ["- None."])
    return "\n".join(o) + "\n"


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    qa = Path(sys.argv[1]).resolve()
    try:
        d = json.loads((qa / "findings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        print(f"Cannot read {qa / 'findings.json'}: {ex}")
        return 1
    shots = qa / "shots"; err = validate(d, shots) if isinstance(d, dict) else ["root: must be an object"]
    if err:
        print(f"findings.json has {len(err)} violation(s); nothing written:")
        print("\n".join(f"  - {x}" for x in err))
        return 1
    fs, counts, conf, verdict = compute(d)
    html_p, md_p = qa / "report.html", qa / "report.md"
    html_p.write_text(render_html(d, shots, fs, counts, conf, verdict), encoding="utf-8")
    md_p.write_text(render_md(d, fs, counts, conf, verdict), encoding="utf-8")
    hs, ms = html_p.stat().st_size, md_p.stat().st_size
    print(f"{verdict} | confidence {conf} | " + " ".join(f"{s}:{counts[s]}" for s in SEV)
          + f" | {html_p} ({hs / 1024:.0f} KB), {md_p} ({ms / 1024:.0f} KB)")
    if hs + ms > 15 * 1_048_576:
        print("Warning: output over 15 MB; take zoomed shots or lower JPEG quality.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

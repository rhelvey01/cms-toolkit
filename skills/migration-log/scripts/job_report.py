#!/usr/bin/env python3
"""Per-job HTML report for a Cendyn migration job (self-contained, no dependencies).

Usage:
  python3 -I job_report.py <site-folder> --job "<job name>" [--date YYYY-MM-DD]
          [--content content.json] [--usage job-usage.json] [--out report.html]

Reads <site-folder>/migration-log.csv; for the rows of that job:
  pages updated = unique backend_url values (read-only rows excluded)
  errors        = every `problems` entry, one list item each (split on newlines and "; ")
Reads --content (the job's content.json from cendyn-scraper):
  text fields   = fields written (src is not "missing", value not empty)
  words         = words in those fields, HTML tags stripped
Reads --usage (written by Claude at the end of the job; "text_fields_written" and "words" stand in
when there is no content.json):
  {"images_placed": 12, "errors": ["error not tied to a page"],
   "main_session": {"model": "claude-sonnet-5-5", "requests": 88, "input_tokens": 188, "cache_write_tokens": 170575,
                    "cache_read_tokens": 20881881, "output_tokens": 65913, "note": "whole session, not job-only"},
   "subagents": [{"name": "...", "model": "...", "input_tokens": 1000, "output_tokens": 500, "note": ""}]}
Anything not recorded prints "not recorded". Nothing is estimated.
Output: <site-folder>/reports/<date>-<job-slug>.html (+ .json with the same numbers).
The report is always marked Open. Randy closes jobs manually after fixing the errors.
"""
import argparse, csv, html, json, os, re, sys
from datetime import date

NR = "not recorded"

def words(v):
    if v is None: return 0
    if isinstance(v, str): return len(re.sub(r"<[^>]+>", " ", v).split())
    if isinstance(v, list): return sum(words(x) for x in v)
    if isinstance(v, dict): return sum(words(x) for x in v.values())
    return 0

def esc(x): return html.escape(str(x))
def n(x): return NR if x is None else f"{x:,}"
def tok(x): return x if isinstance(x, int) else None

def split_errors(text):
    return [p.strip() for p in re.split(r"[\n\r]+|;\s+", text) if p.strip()]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site"); ap.add_argument("--job", required=True)
    ap.add_argument("--date"); ap.add_argument("--content"); ap.add_argument("--usage"); ap.add_argument("--out")
    a = ap.parse_args()

    rows = []
    with open(os.path.join(a.site, "migration-log.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("job", "").strip() == a.job and (not a.date or r.get("date", "").strip() == a.date):
                rows.append(r)
    if not rows:
        sys.exit(f"No rows in migration-log.csv for job {a.job!r}" + (f" on {a.date}" if a.date else ""))
    jdate = a.date or rows[0].get("date", "") or str(date.today())
    written = [r for r in rows if not r.get("result", "").lower().startswith("read-only")]
    urls = sorted({r["backend_url"].strip() for r in written if r.get("backend_url", "").strip()})

    errors = []   # (where, message)
    for r in rows:
        for e in split_errors(r.get("problems", "")):
            errors.append((r.get("property") or r.get("backend_url") or "job", e))

    fields = nwords = None
    if a.content:
        c = json.load(open(a.content, encoding="utf-8"))
        fields = nwords = 0
        for pg in c.get("pages", []):
            for fld in pg.get("fields", {}).values():
                if fld.get("src") != "missing" and fld.get("value") not in (None, "", [], {}):
                    fields += 1; nwords += words(fld["value"])
    usage = json.load(open(a.usage, encoding="utf-8")) if a.usage else {}
    subs, images = usage.get("subagents"), usage.get("images_placed")
    if fields is None and usage.get("text_fields_written") is not None:   # job done without a content.json
        fields, nwords = usage["text_fields_written"], usage.get("words")
    for e in usage.get("errors") or []:
        errors.append(("job", str(e)))
    main = usage.get("main_session")
    rows_u = ([dict(main, name="Main session")] if main else []) + list(subs or [])
    def tsum(k): return sum(tok(x.get(k)) or 0 for x in rows_u)
    tin, tcw, tcr, tout = tsum("input_tokens"), tsum("cache_write_tokens"), tsum("cache_read_tokens"), tsum("output_tokens")

    site = os.path.basename(os.path.abspath(a.site))
    summary = {"site": site, "job": a.job, "date": jdate, "status": "Open",
               "pages_updated_unique_urls": len(urls), "text_fields_written": fields, "words": nwords,
               "pictures_updated": images, "subagents": subs,
               "main_session": main, "tokens_in": tin if rows_u else None, "tokens_cache_write": tcw if rows_u else None,
               "tokens_cache_read": tcr if rows_u else None, "tokens_out": tout if rows_u else None,
               "errors": [{"where": w, "error": m} for w, m in errors]}
    slug = re.sub(r"[^a-z0-9]+", "-", a.job.lower()).strip("-")[:50]
    out = a.out or os.path.join(a.site, "reports", f"{jdate}-{slug}.html")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(summary, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), indent=2)

    def stat(label, value): return f'<div class="stat"><div class="v">{esc(value)}</div><div class="l">{esc(label)}</div></div>'
    tokens_stat = f"{tin + tcw + tcr:,} / {tout:,}" if rows_u else NR
    sub_rows = "".join(
        f"<tr><td>{esc(x.get('name',''))}</td><td>{esc(x.get('model') or NR)}</td>"
        f"<td class=r>{n(tok(x.get('input_tokens')))}</td><td class=r>{n(tok(x.get('cache_write_tokens')))}</td>"
        f"<td class=r>{n(tok(x.get('cache_read_tokens')))}</td><td class=r>{n(tok(x.get('output_tokens')))}</td>"
        f"<td>{esc(x.get('note',''))}</td></tr>" for x in rows_u)
    sub_html = (f"<table><thead><tr><th>Who</th><th>Model</th><th class=r>Input</th><th class=r>Cache write</th><th class=r>Cache read</th><th class=r>Output</th><th>Note</th></tr></thead>"
                f"<tbody>{sub_rows}<tr class=tot><td>Total</td><td></td><td class=r>{tin:,}</td><td class=r>{tcw:,}</td><td class=r>{tcr:,}</td><td class=r>{tout:,}</td><td></td></tr></tbody></table>"
                + ("<p class=muted>No subagents used. All work ran in the main session.</p>" if subs == [] else "")
                if rows_u else f"<p class=muted>Token usage {NR} for this job.</p>")
    url_html = ("<ol>" + "".join(f"<li><a href='{esc(u)}'>{esc(u)}</a></li>" for u in urls) + "</ol>"
                if urls else "<p class=muted>No pages written (read-only job).</p>")
    err_html = ("<ul class=errors>" + "".join(f"<li><strong>{esc(w)}</strong>: {esc(m)}</li>" for w, m in errors) + "</ul>"
                if errors else "<p class=muted>No errors logged.</p>")

    avg = (tcr // main["requests"]) if main and isinstance(main.get("requests"), int) and main["requests"] else 0
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Job report: {esc(a.job)}</title>
<style>
:root{{--bg:#fff;--fg:#111827;--mut:#6b7280;--line:#e5e7eb;--card:#f9fafb;--bad:#b91c1c;--badbg:#fef2f2;--ok:#065f46}}
@media(prefers-color-scheme:dark){{:root{{--bg:#111827;--fg:#f3f4f6;--mut:#9ca3af;--line:#374151;--card:#1f2937;--bad:#fca5a5;--badbg:#3b1d1d;--ok:#6ee7b7}}}}
body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);max-width:860px;margin:32px auto;padding:0 20px}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:16px;margin:28px 0 8px}}
.meta{{color:var(--mut);font-size:13px}} .badge{{display:inline-block;padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:12px;margin-left:6px}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:16px}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}} .v{{font-size:22px;font-weight:600}} .l{{color:var(--mut);font-size:12px}}
table{{width:100%;border-collapse:collapse;font-size:14px}} th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line)}} th{{font-size:12px;color:var(--mut)}}
.r{{text-align:right}} .tot td{{font-weight:600}} .muted{{color:var(--mut)}} a{{color:inherit;word-break:break-all}}
ul.errors{{list-style:none;padding:0;margin:0}} ul.errors li{{background:var(--badbg);color:var(--bad);border-radius:6px;padding:8px 12px;margin-bottom:6px}}
ol{{padding-left:22px;margin:0}} li{{margin-bottom:3px}} footer{{margin-top:32px;color:var(--mut);font-size:12px}}
</style></head><body>
<h1>Job report: {esc(a.job)}<span class="badge">Open</span></h1>
<div class="meta">Site: {esc(site)} &middot; Date: {esc(jdate)}</div>
<div class="stats">
{stat("Pages updated (unique URLs)", n(len(urls)))}{stat("Text fields written", n(fields))}{stat("Words written", n(nwords))}
{stat("Pictures updated", n(images))}{stat("Subagents", n(len(subs)) if subs is not None else NR)}{stat("Tokens in (all kinds) / out", tokens_stat)}{stat("Errors", len(errors))}
</div>
<h2>Errors</h2>{err_html}
<h2>Tokens by who did the work</h2>{sub_html}
<h2>Pages updated</h2>{url_html}
<h2>What the token kinds mean</h2>
<ul>
<li><strong>Input</strong>: new text sent to the model this request, at full price.</li>
<li><strong>Cache write</strong>: text stored for reuse, at about 2x price. Paid once per new chunk.</li>
<li><strong>Cache read</strong>: the stored text (rules, tools, earlier conversation) re-read on every request, at about 0.1x price. The number is large because the whole context is re-read each time, roughly {avg:,} tokens per request here.</li>
<li><strong>Output</strong>: what the model wrote, at about 5x price.</li>
</ul>
<footer>Pages come from migration-log.csv; fields and words from the job's content.json; pictures, subagents and tokens from job-usage.json. Token figures are as measured or as each subagent reported them; blanks are never estimated. Job stays Open until closed manually.</footer>
</body></html>"""
    open(out, "w", encoding="utf-8").write(page)
    print(out)

if __name__ == "__main__":
    main()

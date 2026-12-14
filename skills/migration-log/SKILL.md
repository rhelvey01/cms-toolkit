---
name: migration-log
model: opus
description: Keep one living migration record per site as a CSV. After any write to a Cendyn CMS (page edit, section change, category or setting change), append rows with the date, prompt, backend and live URLs, sections touched, result and problems. Use at the end of every discovery-to-build job, or when asked to log, record or summarise what was changed on a site.
---

# Migration log

Each site has a folder: `content-jobs/<site>/`, outside this plugin and outside the repo. It holds `instructions.md`, `mapping.json` and `migration-log.csv`. The log is one file per site; never create a second one, and never write client data into the plugin.

Read the folder's `instructions.md` before logging; it may add site-specific rules (extra columns are not allowed, extra notes go in `problems`).

Start a new site by copying `templates/site-folder/` (or `content-jobs/_template/`) to `content-jobs/<site>/`.

## When to write

After every job that changed the CMS, before reporting done. Read-only discovery gets rows too, marked "read-only", so the next session knows what was mapped.

## Columns

`date, prompt, job, cp, property, backend_url, live_url, sections_updated, result, problems`

## Rules

- **One row per page changed per job.** A job that changes 27 pages adds 27 rows with the same date, prompt and job. A change with no page (a category, a setting) uses its backend list URL in `backend_url`.
- Append rows to the end of the file; the file is sorted by date when viewed. Edit older rows only to correct a fact.
- `date` is the day the work ran (YYYY-MM-DD). If unknown, write "Date not recorded". Never guess one.
- `prompt` is the user's request as given, the same text on every row of a job. If not saved, write "not recorded".
- `cp` is the property id, blank for brand level. `backend_url` is the admin edit link with property and page ids. `live_url` is the public page, blank if none.
- `sections_updated` lists section ids and slugs with added, edited, reordered or removed (for example `59 neighborhood added`), or "none".
- `result` is only what a re-read confirmed. Mark anything unchecked as "not verified".
- `problems` is mandatory per job: anything that failed, was skipped, hit a wrong scope, or needs a person (leftovers automation cannot delete). Write it on the rows it affects; leave it blank only if there was none.
- Quote any field containing a comma or newline. Save as UTF-8 with BOM so Excel opens it cleanly.
- Do not paste raw JSON. Link to files in `content-jobs/<site>/` by name instead.

## GEO folder (standard output of every job)

Every job that writes copy or photos to a site also leaves a `GEO` folder in that client's project folder (`Website Projects/<client>/GEO/`). Create it if missing; update the files in place on later jobs, one copy only. It holds:

1. **Photo usage rights** (`<Client> Photo Usage Rights.xlsx`): one row per photo added this job that did not come from the client's own delivery. Columns: placement, CMS image id, CMS file name, source, photographer, license, commercial use, royalty-free, credit required, suggested credit, source URL, risk notes (identifiable people, signage, trademarks). Read the license from the source's own page, not memory; if a license can't be confirmed, write "not verified" and say what to ask the client. Client-supplied photos get a row marked "client-supplied, rights per client contract" so the sheet covers every photo.
2. **Fact sheet and derived copy** (`<Client> GEO Fact Sheet and Derived Copy.docx`): a three-column table, `Fact | Location URL | Copy generated`. One row per fact the copy relies on: the fact (bed type, address, hours, amenity), the URL where it was confirmed (source page, booking engine, client document) plus the live page URL, and the exact copy written from it. Pull rows from `content.json`: `from` is the location URL, `value` is the copy, and any `derived` or `authored` field must appear. A fact with no confirming source is written under Notes as unconfirmed, never given a made-up URL.

Check both files exist before reporting the job done; list any row marked "not verified" in `problems`.

## Job report (HTML artifact, after every job)

After every job that wrote to the CMS, once the log rows are appended, show Randy a job report as a clean HTML artifact in the chat. It gives an accounting of the job: tokens for the main session and every subagent with models, pages updated (unique backend URLs), text fields and words written, pictures updated, and every error as its own list item.

1. Write `job-usage.json` next to the log, from what the session actually measured or returned. Do not estimate:
   ```json
   {"images_placed": 12,
    "main_session": {"model": "claude-sonnet-5-5", "requests": 88, "input_tokens": 188, "cache_write_tokens": 170575,
                     "cache_read_tokens": 20881881, "output_tokens": 65913, "note": "change since job start"},
    "errors": ["error not tied to one page"],
    "subagents": [{"name": "scrape-rooms", "model": "claude-sonnet-5-5", "input_tokens": 12000, "output_tokens": 3000, "note": ""}]}
   ```
   - `main_session`: tokens used by the main session, always, even with no subagents. Run the `explain-usage` skill at the start and at the end of the job and record the **difference**. If no start snapshot exists, record the session total and say so in `note` ("whole session, not job-only"). Cache reads are cheap but are the largest number; keep all four figures.
   - Subagents (a skill like `cendyn-page-builder` is not a subagent; it runs in the main session): one entry per subagent that actually ran, with model and tokens from its own completion result. If it reported no tokens, use `null` and say why in `note`; the report prints "not recorded".
   - No subagents: `"subagents": []`. The report says all work ran in the main session.
   - `images_placed`: pictures actually uploaded or placed this job. `null` if not counted.
   - `errors`: failures that belong to the job, not to one page (a subagent that failed, a skipped step). Page errors come from the `problems` column.
2. Run, with the job's `content.json` from `cendyn-scraper` (fields and words come from it):
   `python3 -I skills/migration-log/scripts/job_report.py content-jobs/<site> --job "<job>" --date <YYYY-MM-DD> --content <content.json> --usage content-jobs/<site>/job-usage.json`
   It writes `content-jobs/<site>/reports/<date>-<job>.html` (and a `.json` with the same numbers). No packages needed.
3. Publish that HTML with the Artifact tool as a private artifact, so it shows in the chat. Do not make a PDF. Reply with one line of headline counts; the artifact carries the detail. Flag any "not recorded".

Errors are always a list. In the `problems` column, write each error as its own entry separated by "; " (or a new line); the report splits on those, one list item per error. Never fold several errors into one sentence.

The report is always marked Open. Do not close or sign off a job: Randy fixes the errors, then closes the job and requests the summary report himself.

Counting rules: pages = unique non-blank `backend_url` among the job's rows, read-only rows excluded. Fields and words = fields in `content.json` whose `src` is not `missing`, HTML tags stripped. A job with no `content.json` (a settings or category change) reports fields and words as "not recorded".

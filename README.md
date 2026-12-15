# CMS Toolkit

Five Claude skills (one with a sub-skill) for discovering, moving and recording content in a Cendyn CMS and improving the skills themselves, for any page type (rooms, offers, venues, events, blog, galleries, sections…).

| Skill | Does | Tools | Model | Touches the CMS? |
|---|---|---|---|---|
| `cendyn-discovery` | Maps one finished template page into a reusable page-type profile (see below) | `javascript_tool` and `get_page_text` in the signed-in admin tab (built-in browser or Claude in Chrome); Figma, planned | Opus | read-only |
| `cms-scraper` | Scrapes source copy, images and links into `content.json`; text tagged verbatim / derived / authored; never downloads photos in Chrome | Firecrawl, Screaming Frog CSV, `javascript_tool`, `scripts/download_images.py`; WebFetch last resort | Sonnet | no |
| &nbsp;&nbsp;↳ `photo-prep` (sub-skill) | Fixes oversized photos (under 20 MB, max 5500 px), makes safe previews, and QA's client photo deliveries | Python and Pillow (`prep_images.py`, `validate_specs.py`), image-read guard hook | Sonnet (inherits `cms-scraper`) | no |
| `cendyn-page-builder` | Creates pages from a profile + `content.json`: create → import sections → fill → save → verify. Also places and updates photo galleries (see "Widgets and galleries" in its SKILL.md) | `javascript_tool` in the signed-in CMS admin tab, `references/build.js` helpers | Sonnet; Opus for the first page of a new page type | yes (writes) |
| `migration-log` | Appends rows to the site's single living CSV record after every job, then shows a per-job HTML report in chat (subagents, models, tokens, pages, words, pictures, errors as a list); jobs stay open until Randy closes them | Python (`job_report.py`), HTML artifact | Sonnet | no |
| `skill-upgrader` | Mines `migration-log.csv` files for recurring problems and proposes evidence-cited skill fixes; nothing changes without approval | Python (`mine_logs.py`, no LLM, no network) | Opus | no |

`cms-scraper` and `cendyn-page-builder` both take the site IA (the page list: titles, slugs, parents, page types, source URLs) in any form; see `skills/cendyn-discovery/references/ia-format.md`.

Models are set in each skill's `model:` frontmatter line. Change it there and in this table together. `photo-prep` lives inside `cms-scraper`, so it is reached through that skill rather than listed on its own.

## Agents

Skills run in your session. These three agents run the same skills in a separate context, for work that is repetitive, parallel or noisy. Each one reads its skill's SKILL.md and follows it; they add no new rules. All three return facts to the main session, which writes the migration log. Agents can't launch agents, so scraping and photo work run in sequence: `cms-scraper-page` agents download originals and report their folders, then the main session launches one `photo-prep` agent over all of them.

| Agent | Runs | Model | Why an agent |
|---|---|---|---|
| `photo-prep` | the `photo-prep` sub-skill on a batch | Sonnet | Image work floods the context |
| `cms-scraper-page` | `cms-scraper` for one page; launch one per page in parallel | Sonnet | Pages are independent |
| `page-builder-batch` | `cendyn-page-builder` for pages 2–N; refuses to start until the first page is approved | Sonnet | Same steps, different values; the human checkpoints stay in the main session |

`cendyn-discovery`, the first page build and `migration-log` stay skills because they need you in the loop or your open browser tab.

## cendyn-discovery

Discovery answers one question: *how is this kind of page built in this CMS?* It studies one finished page (the template) and writes a page-type profile: the page-level fields, the sections and widgets on it, the image folders, and which parts take copy. `cendyn-page-builder` uses that profile to make more pages like the template, and `cms-scraper` uses it to know which `content.json` keys to fill.

- Read-only. It never writes to the CMS.
- Site folder first (`content-jobs/<site>/`), then the shared Cendyn defaults. It records only what differs for this site.
- Stops early when a profile for that page type already exists and the template hasn't changed.

**Enhancement: Figma to CMS page, with a human in the loop.** Same setup as the template-page mode (site folder first, defaults, read-only, a dry run before anything is built), with a Figma file as the input instead of a finished page. The full process is in `skills/cendyn-discovery/references/figma-mapping.md`. Defined but untested.

1. Read the Figma frames and split each into blocks.
2. Match each block to a section in the site's section library, with a confidence score. Low matches and gaps are shown, never forced.
3. Map each design text, image and link to an element and a `content_key`, and flag repeater overflow.
4. **Human checkpoint 1:** Randy approves or edits the map (`content-jobs/<site>/figma-maps/<page>.json`) before anything is built.
5. `cendyn-page-builder` builds the first page from the approved map.
6. **Human checkpoint 2:** compare the built page to the frame; only then run the remaining pages.

Discovery still writes nothing to the CMS. Figma access is through a connector if one is available, otherwise Claude in Chrome.

```
site IA ──► cms-scraper and cendyn-page-builder (both read it)
source pages ──► cms-scraper ──► content.json
CMS template ──► cendyn-discovery ──► content-jobs/<site>/page-types/<type>.json
                                              │
content.json + profile ──► cendyn-page-builder ──► pages in the CMS ──► content-jobs/<site>/migration-log.csv
```

## Layout

- `skills/*/SKILL.md`: the skills; schemas, JS helpers and examples sit in each `references/`
- `skills/cendyn-discovery/references/defaults/`: what is the same on every Cendyn CMS site (modules, widgets, settings, rooms/venues page fields)
- `skills/cendyn-discovery/references/templates/`: blank page-type profile
- `skills/cendyn-discovery/references/examples/`: anonymised worked example (rooms page type)
- `skills/cms-scraper/photo-prep/`: the photo sub-skill (scripts, spec and IA references)
- `skills/cms-scraper/references/example-rooms.content.json`: synthetic content showing the provenance tags
- `skills/migration-log/templates/site-folder/`: blank site folder (instructions.md, mapping.json, migration-log.csv)
- `skills/skill-upgrader/scripts/mine_logs.py`: deterministic log miner (no LLM, no network)
- `hooks/`: PreToolUse guard that stops Claude opening oversized images

## Defaults here, differences outside

Per-site work holds only what differs from the defaults, and lives outside this repo next to it:

```
content-jobs/
  _template/                  blank site folder
  <site>/
    instructions.md           special rules for this site (read first)
    mapping.json              differences from the base Cendyn profile, source-to-Cendyn mapping, section library
    migration-log.csv         the one running log
    page-types/, source-files/   optional
```

Every skill opens `content-jobs/<site>/` first, then falls back to the base Cendyn profile in `skills/cendyn-discovery/references/defaults/`.

`.gitignore` blocks logs, CSVs and `auth.json`. Task writing and Playwright checks are a separate plugin: `task-builder`.

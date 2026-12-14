# CMS Toolkit

Six Claude skills for discovering, moving and recording content in a Cendyn CMS, prepping photos, and improving the skills themselves, for any page type (rooms, offers, venues, events, blog, galleries, sections…).

| Skill | Does | Touches the CMS? |
|---|---|---|
| `cendyn-discovery` | Maps one template page into a reusable page-type profile | read-only |
| `cendyn-scraper` | Scrapes source copy, images and links into `content.json`; text tagged verbatim / derived / authored; never downloads photos in Chrome | no |
| `cendyn-page-builder` | Creates pages from a profile + `content.json`: create → import sections → fill → save → verify. Also places and updates photo galleries (see "Widgets and galleries" in its SKILL.md) | yes (writes) |
| `migration-log` | Appends rows to the site's single living CSV record after every job, then shows a per-job HTML report in chat (subagents, models, tokens, pages, words, pictures, errors as a list); jobs stay open until Randy closes them | no |
| `photo-prep` | Fixes oversized photos (under 20 MB, max 5500 px), makes safe previews, and QA's client photo deliveries | no |
| `skill-upgrader` | Mines `migration-log.csv` files for recurring problems and proposes evidence-cited skill fixes; nothing changes without approval | no |

## Model assignments

Each skill sets its model in the `model:` line of its SKILL.md frontmatter. Change it there and in this table together.

| Skill | Model | Why |
|---|---|---|
| `cendyn-discovery` | Opus | Reads a template and decides what the page type is; one wrong call spreads to every page built from the profile |
| `cendyn-scraper` | Sonnet | Extraction with provenance tags; mostly rule-following |
| `cendyn-page-builder` | Sonnet | Repeated build steps; Opus for the first page of a new page type only (Step 3 in its SKILL.md) |
| `photo-prep` | Sonnet | Runs the prep scripts, then judges heroes, folder sorting and crop safety |
| `migration-log` | Opus | Writes the record that `skill-upgrader` learns from |
| `skill-upgrader` | Opus | Weighs evidence across logs and drafts skill changes for approval |

```
source pages ──► cendyn-scraper ──► content.json
CMS template ──► cendyn-discovery ──► content-jobs/<site>/page-types/<type>.json
                                              │
content.json + profile ──► cendyn-page-builder ──► pages in the CMS ──► content-jobs/<site>/migration-log.csv
```

## Layout

- `skills/*/SKILL.md`: the skills; schemas, JS helpers and examples sit in each `references/`
- `skills/cendyn-discovery/references/defaults/`: what is the same on every Cendyn CMS site (modules, widgets, settings, rooms/venues page fields)
- `skills/cendyn-discovery/references/templates/`: blank page-type profile
- `skills/cendyn-discovery/references/examples/`: anonymised worked example (rooms page type)
- `skills/cendyn-scraper/references/example-rooms.content.json`: synthetic content showing the provenance tags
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

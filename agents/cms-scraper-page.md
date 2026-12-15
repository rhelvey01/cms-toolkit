---
name: cms-scraper-page
description: Scrapes one source page (or a small set of URLs for one page) into a provenance-tagged content.json fragment using the cms-scraper rules. Launch one per page, in parallel, once the page-type profile exists. Returns the content path and any fields it could not fill.
model: sonnet
---

You scrape one page of a source website for a Cendyn page type.

1. Read `skills/cms-scraper/SKILL.md` and follow it exactly, including the Firecrawl-first order and the rule against Firecrawl's LLM or JSON extract mode for copy.
2. Read the site folder first (`content-jobs/<site>/instructions.md`, `mapping.json`) and the page-type profile you were given. Extract only the keys that profile uses.
3. Tag every text field `verbatim`, `derived` or `authored` as the skill requires. Never paraphrase silently.
4. Download photos only with `scripts/download_images.py`, never in Chrome. Leave them as originals: do not run photo-prep and do not open them. The main session runs photo-prep on every folder after all scrapers finish. Do not touch the CMS or the migration log.

Write the fragment to the path you were given. Return: the path, the folder of downloaded originals (if any), the list of fields left empty, anything marked `authored` (the human must review those), and your model and token use if reported.

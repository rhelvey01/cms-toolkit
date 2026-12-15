---
name: cms-scraper
model: sonnet
description: Scrape copy, images and links from any source website (any CMS) into a provenance-tagged content.json for a Cendyn page type, ready for cendyn-page-builder. Firecrawl first; no browser photo downloads. Replaces cendyn-copy. Includes the photo-prep sub-skill: shrink photos to CMS limits, make safe previews, QA client photo deliveries.
---

# CMS scraper

Pulls **copy, images and links** from source pages into `content.json`. The source can be
any site on any platform (WordPress, Squarespace, a custom build, a Cendyn site); only the
destination is Cendyn. Every text field records **where it came from**, so a person can
review anything Claude wrote before it reaches a client site.

Renamed from `cendyn-copy`. Same copy rules; images and links are new.

## Sub-skill: photo-prep

Anything that touches photos goes through `photo-prep/SKILL.md` in this folder: read it before
opening, resizing, uploading or checking any photo (scraped, or a client delivery). It fixes
oversized images (under 20 MB, max 5500 px) into `upload-ready/`, makes `_previews/` and contact
sheets so photos can be looked at safely, and QA's client photo deliveries. It is a sub-skill, not
a separate plugin skill, so it is reached through this one. Use it when asked to prep, shrink,
organize or QA photos, find heroes, or check SafeSpace crops.

## Site folder first

Before anything else, open `content-jobs/<site>/` (the user's folder, outside the plugin and the repo). Read, in order: `instructions.md` (rules, never-touch list), `mapping.json` (differences from the base profile, source mapping, section library), `migration-log.csv` (what was already done). Site rules beat the skill defaults. No folder yet: copy `content-jobs/_template/` (or `skills/migration-log/templates/site-folder/`) to `content-jobs/<site>/` and fill in `instructions.md`.

The base Cendyn profile is `skills/cendyn-discovery/references/defaults/`. Use it only after the site folder.

## Inputs

| Input | Example |
|---|---|
| `source_urls[]`, a site root to map, or a Screaming Frog CSV | the client's existing pages |
| `ia`, the site IA in any form | `content-jobs/<site>/ia.csv`, a sitemap sheet, an outline or a URL list; format in `skills/cendyn-discovery/references/ia-format.md` |
| `page_type` profile | `content-jobs/<site>/page-types/<type>.json` from `cendyn-discovery` |

Scrape only the source URLs the IA lists for this page type, and set each page's `ia_id` in
`content.json`. IA rows with no source URL need authored copy: list them, don't invent text.
No IA: ask for one in any form first.

The profile's `content_key` values decide which keys `content.json` must contain. Read
it first; extract only what the page type uses. Images and links are captured for every
page regardless.

## Provenance: the core rule

Every field carries `src`:

| `src` | Meaning | Needs review? |
|---|---|---|
| `verbatim` | copied character-for-character from the source | no |
| `derived` | computed from source facts with no new wording ("3 Beds" from "3 bedrooms") | spot-check |
| `authored` | Claude wrote the wording from source facts | **yes, always** |

Never invent facts. Authored text may only rephrase or combine facts that appear in the
source. If the page type needs a field the source can't support, leave it `null` with
`src: "missing"`. Don't fill it with plausible copy.

## Extraction: most faithful first

1. **Screaming Frog CSV** (if provided). Custom extraction columns map straight to content
   keys; its Images and Outlinks exports cover images and links. No model in the loop.
2. **Firecrawl (default for web sources).** Use the Firecrawl MCP, CLI or API, whichever
   the session has. If none is available, tell the user and ask for a key rather than
   silently dropping to a lower method.
   - Unknown page list: `map` the site root, then pick the pages with the user.
   - Scrape each page with `formats: ["markdown", "links", "rawHtml"]` and
     `onlyMainContent: true` (add `"images"` if the tool offers it). Markdown is the
     page's own text, so it counts as **verbatim**. `rawHtml` gives exact markup for
     `<p>` / `<ul>` values and is the source for image `srcset`, lazy-load attributes and
     alt text.
   - Many pages: `crawl` with an include-path filter, or batch scrape.
   - **Do not use Firecrawl's LLM / JSON `extract` mode for copy.** A model rewrites the
     text there. If you use it for structure only, take the wording from the markdown.
   - JS-heavy page that comes back thin: retry with a `waitFor`, or fall back to 3.
3. **Rendered page from the browser** (reading only; see "Browser rules" below). Navigate to
   the source page, then use `javascript_tool` to return **text and JSON**: `innerText` of
   the content container for copy, and the image and link lists from the snippet below.
4. **Tavily extract** (only if a Tavily tool or skill is available this session) for
   batches of up to 20 URLs. Returns raw markdown. Verbatim. Images and links: use its
   image and link output if present, otherwise run step 2 or 3 for those.
5. **WebFetch, last resort.** It runs a small model over the page and **paraphrases**.
   Tag everything from it `authored` unless the verbatim check confirms it. Never use it
   for image or link lists; it drops and rewrites URLs.

Don't fetch with curl or Python for page content. Record the method used on each page
(`method` in `content.json`).

## Browser rules (images)

Chrome asks for permission when a page or tool tries to save many files at once
("download multiple files" / automatic downloads). That blocked earlier scrapes. So:

- **Scraping never downloads.** Capture image **URLs and metadata only**. Read them from
  markdown/rawHtml (step 2) or by returning JSON from `javascript_tool` (step 3). Do not
  click "save image", open each photo in a tab, trigger `<a download>`, or fetch blobs to
  save from the page.
- Never open full-size originals in the browser or in Read; they can exceed viewing limits.
  Photos that must be looked at go through `photo-prep` previews.
- If photos must be pulled to disk, use the **download step** below, not Chrome.

Browser snippet for step 3 (returns JSON; nothing is saved):

```js
(() => {
  const root = document.querySelector('main, article, #content, .content') || document.body;
  const abs = u => { try { return new URL(u, location.href).href } catch { return null } };
  const best = img => {                       // largest srcset candidate, else lazy/current src
    const ss = img.getAttribute('srcset') || img.getAttribute('data-srcset');
    if (ss) {
      const c = ss.split(',').map(s => s.trim().split(/\s+/))
        .map(([u, d]) => [u, parseFloat(d) || 1]).sort((a, b) => b[1] - a[1]);
      if (c[0]) return abs(c[0][0]);
    }
    return abs(img.getAttribute('data-src') || img.getAttribute('data-lazy-src') || img.currentSrc || img.src);
  };
  const near = el => { const h = el.closest('section,article,div')?.querySelector('h1,h2,h3'); return h ? h.innerText.trim() : '' };
  const images = [...root.querySelectorAll('img')].map((im, i) => ({
    url: best(im), alt: im.getAttribute('alt'), order: i + 1, section: near(im),
    width: im.naturalWidth || null, height: im.naturalHeight || null })).filter(x => x.url && !x.url.startsWith('data:'));
  const bg = [...root.querySelectorAll('[style*="background-image"]')].map(el => {
    const m = el.style.backgroundImage.match(/url\(["']?(.*?)["']?\)/); return m && abs(m[1]) }).filter(Boolean);
  const links = [...root.querySelectorAll('a[href]')].map(a => ({
    href: abs(a.getAttribute('href')), text: (a.innerText || a.querySelector('img')?.alt || '').trim(),
    section: near(a) })).filter(l => l.href);
  return JSON.stringify({ images, bg, links });
})()
```

## Images

For each page, list every content image in page order:

- `url`: absolute, **largest available** version (top `srcset` entry, or the lazy-load
  attribute). Strip CDN resize params only if the un-resized URL is confirmed to load.
- `alt`: exactly as in the source, `null` if absent (never invent alt text here).
- `role`: `hero` (first large image or og:image), `gallery`, `inline`, `logo`, `icon`,
  `background`, `og`. Skip tracking pixels, sprites, icons under ~64 px and nav/footer
  chrome unless asked.
- `section`: nearest heading or `#anchor`. `slot`: the `content_key` it should fill, only
  if obvious from the profile (e.g. slides, gallery); otherwise leave `null`.
- `width` / `height` when known. De-duplicate by URL (keep first position).
- `src`: `verbatim` for URL and alt; `missing` if the page type needs an image the source
  doesn't have.

## Links

For each page, list every link inside the content area, in page order:

- `href` exactly as found, made absolute. **Never rewrite or shorten.**
- `text`: visible text, or the image alt if the link wraps an image.
- `type`: `internal` (same domain), `external`, `file` (PDF, DOCX, etc.), `tel`, `mailto`,
  `anchor`.
- `field`: the `content_key` whose HTML contains it, so the builder knows what to update.
- `new_url`: leave `null`. It is filled after the destination pages exist, so internal
  links can be re-pointed. Flag internal links whose target page is not in this job.
- Skip nav, header and footer links unless asked; keep booking/CTA buttons.
- Links inside `verbatim` HTML fields stay as found. Don't edit them silently.

## Download step (optional, only when asked)

Default is URLs only. When photos must be on disk (for photo-prep and CMS upload):

1. Prefer a **script**, not Chrome: `scripts/download_images.py content.json <out_dir>`
   (standard library, sequential, writes `local_path` back into `content.json`). Run it
   where the machine can reach the source host. If the shell's network blocks the site,
   say so and use option 2 or 3.
2. Firecrawl, or another tool that returns file contents, if one is available.
3. Last resort in Chrome: ask the user to allow **Automatic downloads** for the source
   domain once (Chrome site settings), then download in one batch. Never click through
   per-image prompts, and say why the prompt appeared.

Downloaded originals go to `photo-prep` **before** anything is looked at or uploaded
(20 MB / 5500 px limits, safe previews).

**Run photo-prep after the scrape, not inside it.** When pages are scraped by
`cms-scraper-page` agents in parallel, each agent only downloads and reports its output
folder. Subagents can't launch other subagents, so the main session then launches one
`photo-prep` agent over all the folders (or runs the sub-skill itself for a handful of
photos). Don't process the same photos twice.

## Verbatim check

For every `verbatim` text field, confirm its text appears as a substring of the raw source
text (normalize whitespace and curly quotes first). Failures get downgraded to `authored`
and listed in the report. For images and links, confirm each `url` / `href` appears in the
raw HTML or markdown; drop or flag any that don't.

## Mapping to the page type

- **Long copy → sections.** Split source paragraphs across the profile's `copy` elements
  in source order. Don't rewrite a paragraph to fit; if there are more paragraphs than
  slots, join them in the last slot.
- **Lists → repeaters / `<ul>` elements.** If the source has more items than the
  template has rows, put the overflow in a `<ul>` element or flag it. Discovery records
  row counts; adding rows isn't verified to work.
- **Spec badges.** Use the template's pattern ("4 Beds", "8 People") with source
  numbers → `derived`.
- **Keep facts that differ between pages.** If one property lacks something the others
  have (no WiFi, no pool), keep that difference and flag it.
- **Names.** Use the source's spelling. If the CMS needs a different form, keep the source
  spelling in `aliases`, and flag it.
- **Images → slots.** Map to the profile's image/gallery keys in source order; the
  builder uploads them. Extra images stay in `images[]` unmapped.

## Output

`content.json`, following `references/content.schema.json`. Text field shape:

```json
"intro": { "value": "<p>…</p>", "src": "verbatim", "from": "https://…#intro" }
```

Per page, alongside `fields`: `images[]` and `links[]` (see schema and
`references/example-rooms.content.json`).

## Report

- pages extracted, and which method each one used
- count of fields by `src`; count of images and links per page
- **every `authored` and `missing` field, by page** (the review list)
- images: duplicates removed, pages with no hero, any that failed the URL check
- links: internal links whose target isn't in this job, dead or file links
- differences between pages that you kept on purpose
- overflow (source items that didn't fit the template)
- whether the download step ran, and where the files are

# Site IA (information architecture) input

The IA is the list of pages a job covers and how they are arranged. `cms-scraper` and `cendyn-page-builder` both take it, so the scraper pulls the right source pages and the builder creates the right pages in the right place. It is not the photo IA (`photo-prep` folder structure).

## Accepted forms

Any of these, in any combination:

| Form | Notes |
|---|---|
| CSV or XLSX sitemap sheet | Columns can be named differently; map them to the columns below and show the mapping |
| Markdown or pasted outline | Indent = parent and child; `Title (page_type) <- source URL` per line |
| `sitemap.xml` or Screaming Frog CSV | Gives source URLs only; ask for page type, slug and parent |
| A single page | A one-row IA is fine for a one-page job |

If the IA is missing, ask for one in any form. Don't build or scrape from a guess.

## Normalized form

Write the IA to `content-jobs/<site>/ia.csv` (blank in `skills/migration-log/templates/site-folder/ia.csv`) and show it to the human to confirm if any column was inferred.

| Column | Meaning |
|---|---|
| `ia_id` | Stable id for the row, such as `rooms-01` |
| `title` | Page title in the new site |
| `slug` | New URL slug |
| `parent_id` | `ia_id` of the parent page, blank for top level |
| `nav_order` | Position among siblings |
| `page_type` | Matches a profile in `page-types/` (`rooms`, `offers`, `venues`…) |
| `source_url` | Old-site page(s) to scrape; several separated by a space; blank for a new page with no source |
| `status` | `todo`, `scraped`, `built`, `hold` |
| `notes` | Anything a person needs to know |

## How each skill uses it

- **`cms-scraper`:** scrapes only the `source_url`s of rows for the page type, and stamps each page in `content.json` with its `ia_id`. Rows with no `source_url` are listed as needing authored copy; nothing is invented.
- **`cendyn-page-builder`:** creates only the pages the IA lists, taking title, slug, parent and nav order from it and matching `content.json` pages by `ia_id`. It reports IA rows with no content and content with no IA row. The IA is read-only; results go to `migration-log.csv`.
- **`cendyn-discovery`:** the distinct `page_type` values show which profiles are needed before the scrape starts.

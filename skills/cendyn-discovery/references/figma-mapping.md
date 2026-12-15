# Figma to CMS page mapping (human in the loop)

Turns the frames of a Figma file into a **figma map**: which CMS section each part of the design becomes, and which design text and images go into which element. It writes nothing to the CMS. `cendyn-page-builder` builds from the approved map. Nothing is built until a human approves the map.

## Inputs

| Input | Required | Notes |
|---|---|---|
| Figma file URL and the frame(s) for the page | yes | Desktop and mobile frames if both exist |
| `content-jobs/<site>/mapping.json` | yes | The section library: `sections.<id>.elements` with types and roles |
| `content-jobs/<site>/page-types/<type>.json` | if one exists | The page type this page belongs to |

**Reading Figma:** use a Figma connector if one is available. Otherwise open the file in Claude in Chrome (view only) and read the frames' layers and text. If neither works, stop and ask for exported frames plus the text. Do not guess a design from a name.

## Steps

1. **Inventory frames.** List each page's frames (desktop, mobile), with names and node ids, in top-to-bottom order.
2. **Split into blocks.** Each top-level stacked group or auto-layout row in a frame is one block, a candidate CMS section.
3. **Fingerprint each block.** Record the layout (columns, alignment), the elements (heading, body text, image, icon, button or link, video), the repeated items and their count (cards, FAQs, rooms), and any background or style hint.
4. **Match to the section library.** Compare each fingerprint to `sections.<id>.elements` (types: `string`, `editor`, `image`, `link`, `select`, `grid > row` repeaters, `widget`). Score each match: `high` (same element types and counts), `medium` (same shape, small differences), `low` (partial), `none`. **Never force a match.** `low` and `none` go to the human as gaps.
5. **Map slots.** For each matched block, map every design text, image and link to an element slug and a `content_key`. For repeaters, record the design's item count against the section's min and max rows and flag overflow or underflow.
6. **Record gaps and notes.** List blocks with no section, design elements with no slot, fonts or styles the CMS may not have, and animation or interaction that needs a developer. These are notes, not silent skips.
7. **Write the figma map** to `content-jobs/<site>/figma-maps/<page>.json` (shape below) with `status: "draft"`.
8. **Human checkpoint 1.** Show the map as a table: block, matched section, confidence, slot mapping, gaps. The human approves, edits or rejects each row. Only then set `status: "approved"` and record who and when. Do not hand a draft to the builder.
9. **Hand off.** `cendyn-page-builder` uses the approved map for section order and slots. Text taken from Figma is design copy, not verified live copy: tag it `src: "figma"` and have the human confirm it is final before it goes on a client site.
10. **Human checkpoint 2.** After the first page is built, compare its front end to the frame side by side and record deviations in the map's `review` block. Only then run the remaining pages.

## Figma map shape

```json
{
  "site": "",
  "page": "",
  "figma": { "file_url": "", "frames": [ { "name": "", "node_id": "", "viewport": "desktop|mobile" } ] },
  "status": "draft|approved",
  "approved_by": "",
  "approved_at": "",
  "blocks": [
    {
      "order": 1,
      "frame": "",
      "node_id": "",
      "fingerprint": { "layout": "", "elements": [], "repeater_count": 0 },
      "section_id": "",
      "confidence": "high|medium|low|none",
      "slots": [ { "design_item": "", "element_slug": "", "content_key": "", "src": "figma" } ],
      "repeater": { "design_items": 0, "min_rows": 0, "max_rows": 0 },
      "gaps": [],
      "human": "approved|edited|rejected|pending"
    }
  ],
  "notes": [],
  "review": { "first_page_url": "", "deviations": [] }
}
```

## Rules

- Read-only on the CMS. The only thing written is the figma map.
- A human approves every block before the builder runs. Low confidence and gaps are shown, never hidden.
- Site rules in `content-jobs/<site>/instructions.md` beat these defaults.
- Real Figma URLs, client names and ids belong in `content-jobs/<site>/`, never in this repo.

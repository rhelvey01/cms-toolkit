"""Download the images listed in a content.json, one at a time, outside the browser.

Usage: python download_images.py content.json OUT_DIR [--only PAGE_KEY]
Writes OUT_DIR/<page-key>/<NN>-<name>.<ext>, fills images[].local_path, saves content.json.
Uses only the standard library. Skips files already downloaded. Reports failures; never retries silently.
Run photo-prep on OUT_DIR before any CMS upload (size/pixel limits).
"""
import json, os, re, sys, urllib.request, urllib.parse

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    if len(a) < 2:
        sys.exit(__doc__)
    cj, out = a[0], a[1]
    if only and only in a:
        a.remove(only)
    data = json.load(open(cj, encoding="utf-8"))
    ok = bad = 0
    for pg in data["pages"]:
        if only and pg["key"] != only:
            continue
        for im in pg.get("images", []):
            if im.get("local_path") and os.path.exists(im["local_path"]):
                continue
            name = os.path.basename(urllib.parse.urlparse(im["url"]).path) or "image"
            name = re.sub(r"[^A-Za-z0-9._-]", "-", name)
            d = os.path.join(out, pg["key"])
            os.makedirs(d, exist_ok=True)
            dest = os.path.join(d, f'{im.get("order", 0):02d}-{name}')
            try:
                req = urllib.request.Request(im["url"], headers={"User-Agent": "Mozilla/5.0", "Referer": pg["source_url"]})
                with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
                    f.write(r.read())
                im["local_path"] = dest
                ok += 1
            except Exception as e:
                im["note"] = f"download failed: {e}"
                bad += 1
                print("FAILED", im["url"], e)
    json.dump(data, open(cj, "w", encoding="utf-8"), indent=2)
    print(f"downloaded {ok}, failed {bad}")

if __name__ == "__main__":
    main()

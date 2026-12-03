#!/usr/bin/env python3
"""Writes sitemap.xml (a sitemap index), sitemap-pages.xml and sitemap-trips.xml.

    python3 scripts/build_sitemap.py
    python3 scripts/build_sitemap.py --pages path/to/prerendered.json

--pages is the list of pre-rendered trip and plan pages: a JSON array of
{"url": "...", "lastmod": "YYYY-MM-DD", "image": "..."} ("image" optional;
other fields belong to the pre-render code and are ignored).
Without it, sitemap-trips.xml is left out of the index.

The home page's lastmod is the last commit date of index.html, and its images
are the <img> tags on the page, so the sitemap needs no editing by hand.
"""
import argparse
import datetime
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://tripforever.app"
# Hosts a sitemap on tripforever.app may list. go.tripforever.app is allowed
# because its robots.txt names this sitemap, which is how Google and Bing accept
# a sitemap on another host.
ALLOWED_HOSTS = {"tripforever.app", "go.tripforever.app"}
SM = "http://www.sitemaps.org/schemas/sitemap/0.9"
IMG = "http://www.google.com/schemas/sitemap-image/1.1"
MAX_URLS = 50000

# The legal paths in this repo are redirects to go.tripforever.app and are
# noindex, so only the home page is listed.
STATIC_PAGES = [("/", "index.html")]


def git_date(rel_path):
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", rel_path],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", rel_path],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    if dirty or not out:
        return datetime.date.today().isoformat()
    return out


def page_images(rel_path):
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    srcs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', text)
    seen = []
    for src in srcs:
        url = src if src.startswith("http") else SITE + "/" + src.lstrip("/")
        if url not in seen:
            seen.append(url)
    return seen


def check_url(url, where):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        sys.exit(f"{where}: {url} is not an https URL on {sorted(ALLOWED_HOSTS)}")


def check_date(value, where):
    try:
        datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        sys.exit(f"{where}: lastmod {value!r} is not YYYY-MM-DD")


def urlset(entries):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<urlset xmlns="{SM}" xmlns:image="{IMG}">',
    ]
    for e in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{html.escape(e['url'])}</loc>")
        lines.append(f"    <lastmod>{e['lastmod']}</lastmod>")
        for img in e.get("images", []):
            lines.append(f"    <image:image><image:loc>{html.escape(img)}</image:loc></image:image>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def sitemap_index(entries):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<sitemapindex xmlns="{SM}">',
    ]
    for loc, lastmod in entries:
        lines.append("  <sitemap>")
        lines.append(f"    <loc>{loc}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append("  </sitemap>")
    lines.append("</sitemapindex>")
    return "\n".join(lines) + "\n"


def load_pages(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        sys.exit(f"{path}: expected a JSON array")
    seen = set()
    out = []
    for i, item in enumerate(data):
        where = f"{path}[{i}]"
        if not isinstance(item, dict) or "url" not in item or "lastmod" not in item:
            sys.exit(f"{where}: needs url and lastmod")
        check_url(item["url"], where)
        check_date(item["lastmod"], where)
        image = item.get("image")
        if image is not None and (not isinstance(image, str) or not image.startswith("https://")):
            sys.exit(f"{where}: image {image!r} is not an https URL")
        images = [image] if image else []
        if item["url"] in seen:
            sys.exit(f"{where}: {item['url']} is listed twice")
        seen.add(item["url"])
        out.append({"url": item["url"], "lastmod": item["lastmod"], "images": images})
    if len(out) > MAX_URLS:
        sys.exit(f"{path}: {len(out)} URLs, a sitemap holds at most {MAX_URLS}")
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", help="JSON list of pre-rendered trip and plan pages")
    args = parser.parse_args()

    static = [
        {"url": SITE + path, "lastmod": git_date(src), "images": page_images(src)}
        for path, src in STATIC_PAGES
    ]
    (ROOT / "sitemap-pages.xml").write_text(urlset(static), encoding="utf-8")
    index = [(SITE + "/sitemap-pages.xml", max(e["lastmod"] for e in static))]

    trips_file = ROOT / "sitemap-trips.xml"
    if args.pages:
        trips = load_pages(args.pages)
        trips_file.write_text(urlset(trips), encoding="utf-8")
        if trips:
            index.append((SITE + "/sitemap-trips.xml", max(e["lastmod"] for e in trips)))
        print(f"sitemap-trips.xml: {len(trips)} pages")
    elif trips_file.exists():
        trips_file.unlink()

    (ROOT / "sitemap.xml").write_text(sitemap_index(index), encoding="utf-8")
    print(f"sitemap-pages.xml: {len(static)} pages")
    print(f"sitemap.xml: {len(index)} sitemaps")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Second pass over a mirror: find file references the crawler missed
(inline style url(...), string literals in JS) and download the ones that
exist on the live site.

Usage: python3 -I tools/fill_missing.py <site_dir>
"""
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ORIGIN = "https://12.hack-tues.com"
UA = "Mozilla/5.0 (X11; Linux x86_64) ht12-static-mirror"
root = Path(sys.argv[1]).resolve()
EXT = r"(?:png|jpe?g|gif|webp|avif|svg|ico|woff2?|ttf|otf|mp4|webm|mp3|pdf|json|webmanifest)"
PATTERNS = [
    re.compile(r"url\(\s*(?:&quot;|['\"])?(/[^'\")&]+?\." + EXT + r")"),
    re.compile(r"[\"'`](/[A-Za-z0-9_\-./%~]+?\." + EXT + r")[\"'`?]"),
]

refs = set()
for f in root.rglob("*"):
    if f.suffix in (".html", ".js", ".css") and f.is_file():
        text = f.read_text("utf-8", "replace")
        for pat in PATTERNS:
            refs.update(urllib.parse.unquote(m) for m in pat.findall(text))

got, gone = [], []
for ref in sorted(refs):
    if ref.startswith(("/_next/image", "/_vercel", "/api/")) or (root / ref.lstrip("/")).exists():
        continue
    req = urllib.request.Request(ORIGIN + urllib.parse.quote(ref), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dest = root / ref.lstrip("/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.read())
            got.append(ref)
    except urllib.error.HTTPError as e:
        gone.append((ref, e.code))

print(f"downloaded {len(got)}:", *got, sep="\n  ")
print(f"not on live site ({len(gone)}):", *[f"{r} {c}" for r, c in gone], sep="\n  ")

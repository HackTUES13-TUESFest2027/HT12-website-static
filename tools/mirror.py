#!/usr/bin/env python3
"""Mirror the public Hack TUES 12 site (12.hack-tues.com) into static files.

Pages are saved as <path>.html (served with cleanUrls on Vercel), every other
file at its own path. HTML is kept byte-for-byte as served by the live site;
/_next/image URLs are handled by a rewrite in vercel.json instead.

Usage: python3 -I tools/mirror.py <out_dir>
"""
import html
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from pathlib import Path

ORIGIN = "https://12.hack-tues.com"
UA = "Mozilla/5.0 (X11; Linux x86_64) ht12-static-mirror"
SEED_PAGES = [
    "/", "/faq", "/teams", "/rankings", "/mentors", "/themes", "/schedule",
    "/partners", "/media", "/ourteam", "/regulation", "/juri", "/volunteers",
]
# Pages that need a session or a backend; they make no sense in a static copy.
SKIP_PAGE = re.compile(
    r"^/(api|login|signup|signout|profile|user|discord|github|queue|confirm-email)(/|$)"
    r"|^/teams/new$|^/teams/[^/]+/project(/|$)"
)
ASSET_EXT = re.compile(
    r"\.(js|css|map|json|webmanifest|ico|png|jpe?g|gif|webp|avif|svg|woff2?|ttf|otf|"
    r"eot|mp4|webm|mp3|pdf|txt|xml)$",
    re.I,
)

out = Path(sys.argv[1]).resolve()
seen_pages, seen_assets = set(), set()
pages, assets = deque(), deque()
failed = []


def fetch(path):
    req = urllib.request.Request(ORIGIN + urllib.parse.quote(path, safe="/%?=&:;,+@!$'()*~-._"),
                                 headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.geturl(), r.read()
        except urllib.error.HTTPError as e:
            return e.code, path, b""
        except Exception as e:  # network hiccup: retry
            if attempt == 2:
                raise
            time.sleep(2)


def norm(p):
    """Turn a reference into a site path, or None if it is not ours."""
    p = html.unescape(p).replace("\\u0026", "&").replace("\\/", "/")
    if p.startswith(ORIGIN):
        p = p[len(ORIGIN):] or "/"
    if not p.startswith("/") or p.startswith("//"):
        return None
    p = p.split("#")[0]
    if p.startswith("/_next/image"):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(p).query)
        src = q.get("url", [None])[0]
        return norm(src) if src else None
    p = urllib.parse.unquote(p.split("?")[0])
    if len(p) > 1:
        p = p.rstrip("/")
    return p or "/"


def enqueue(p):
    if not p or p.startswith("/_vercel") or p.startswith("/cdn-cgi"):
        return
    if ASSET_EXT.search(p) or p.startswith("/_next/") or p.startswith("/themes/images/"):
        if p not in seen_assets:
            seen_assets.add(p)
            assets.append(p)
    elif not SKIP_PAGE.search(p) and p not in seen_pages:
        seen_pages.add(p)
        pages.append(p)


REF_ATTR = re.compile(r'(?:href|src|content|action|poster|data-src)="([^"]+)"')
SRCSET = re.compile(r'(?:srcset|srcSet|imageSrcSet|imagesrcset)="([^"]+)"')
QUOTED_PATH = re.compile(r'\\?"(/[^"\\\s<>]{1,400})\\?"')
CHUNK = re.compile(r'(?:/_next/)?static/(?:immutable/)?(?:chunks|media|css)/[A-Za-z0-9_\-./~]+?\.(?:js|css|woff2?|ttf|otf|png|jpe?g|svg|webp|avif|gif|ico|mp4)')
CSS_URL = re.compile(r'url\(\s*[\'"]?([^\'")]+)[\'"]?\s*\)')


def scan_text(text, base):
    for m in REF_ATTR.finditer(text):
        enqueue(norm(urllib.parse.urljoin(base, html.unescape(m.group(1)))))
    for m in SRCSET.finditer(text):
        for part in html.unescape(m.group(1)).split(","):
            enqueue(norm(part.strip().split(" ")[0]))
    for m in QUOTED_PATH.finditer(text):
        enqueue(norm(m.group(1)))
    for m in CHUNK.finditer(text):
        c = m.group(0)
        enqueue(c if c.startswith("/_next/") else "/_next/" + c)


def save(rel, data):
    dest = out / rel.lstrip("/")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


for p in SEED_PAGES:
    enqueue(p)

while pages or assets:
    if pages:
        p = pages.popleft()
        status, final, body = fetch(p)
        final_path = urllib.parse.urlsplit(final).path or "/"
        if status != 200 or urllib.parse.unquote(final_path).rstrip("/") != p.rstrip("/") and p != "/":
            failed.append((p, status, final))
            continue
        save("/index.html" if p == "/" else p + ".html", body)
        scan_text(body.decode("utf-8", "replace"), ORIGIN + p)
        print(f"page  {status} {p}", flush=True)
    else:
        a = assets.popleft()
        status, _, body = fetch(a)
        if status != 200:
            failed.append((a, status, ""))
            continue
        save(a, body)
        if a.endswith(".css"):
            text = body.decode("utf-8", "replace")
            for m in CSS_URL.finditer(text):
                u = m.group(1)
                if not u.startswith("data:"):
                    enqueue(norm(urllib.parse.urljoin(ORIGIN + a, u)))
        elif a.endswith((".js", ".json", ".webmanifest")):
            scan_text(body.decode("utf-8", "replace"), ORIGIN + a)

print(f"\npages: {len(seen_pages)}  assets: {len(seen_assets)}  failed: {len(failed)}")
for f in failed:
    print("FAILED", *f)

#!/usr/bin/env python3
"""Local stand-in for Vercel's static hosting of site/: cleanUrls, the
/_next/image -> original file rewrite, and 404.html.

Usage: python3 -I tools/serve.py [port]   (serves ./site)
"""
import http.server
import sys
import urllib.parse
from pathlib import Path

ROOT = (Path(__file__).resolve().parent.parent / "site").resolve()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def resolve(self):
        u = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(u.path)
        if path == "/api/auth/session":
            path = "/api/auth/session.json"
        if path == "/_next/image":
            src = urllib.parse.parse_qs(u.query).get("url", [""])[0]
            path = src if src.startswith("/") else path
        rel = path.lstrip("/")
        for cand in ([rel] if rel else []) + ([rel + ".html"] if rel else ["index.html"]):
            f = (ROOT / cand).resolve()
            if f.is_file() and ROOT in f.parents:
                return f
        return None

    def do_GET(self):
        f = self.resolve()
        status = 200
        if f is None:
            f, status = ROOT / "404.html", 404
        data = f.read_bytes()
        self.send_response(status)
        self.send_header("Content-Type", self.guess_type(str(f)))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


port = int(sys.argv[1]) if len(sys.argv) > 1 else 4312
http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

"""Preview only the site's public assets on loopback; no directory listing.

    python tools/preview_site.py --port 8765

Only listed public resources are served; Git metadata and build caches stay
private. Publish index.html and its assets with a static web host.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_FILES = {
    "index.html": "text/html; charset=utf-8",
    "assets/site.css": "text/css; charset=utf-8",
    "assets/chapters.css": "text/css; charset=utf-8",
    "assets/schemes.css": "text/css; charset=utf-8",
    "assets/site.js": "text/javascript; charset=utf-8",
    "assets/motion.js": "text/javascript; charset=utf-8",
    "assets/glyph-plate.js": "text/javascript; charset=utf-8",
    "assets/glyph-coverage.js": "text/javascript; charset=utf-8",
    "assets/telemetry.js": "text/javascript; charset=utf-8",
    "assets/character-atlas.js": "text/javascript; charset=utf-8",
    "assets/character-atlas.css": "text/css; charset=utf-8",
    "assets/capital-measure.js": "text/javascript; charset=utf-8",
    "assets/capital-measure.css": "text/css; charset=utf-8",
    "assets/vendor/gsap.min.js": "text/javascript; charset=utf-8",
    "assets/vendor/ScrollTrigger.min.js": "text/javascript; charset=utf-8",
    "assets/vendor/gsap.min.js.map": "application/json; charset=utf-8",
    "assets/vendor/ScrollTrigger.min.js.map": "application/json; charset=utf-8",
    "img/favicon.ico": "image/x-icon",
    "img/logo.svg": "image/svg+xml",
    "fonts/TsingText-family.zip": "application/zip",
    "fonts/TsingText-family.ttc": "font/collection",
    "licenses/GSAP-NOTICE.txt": "text/plain; charset=utf-8",
    "docs/text-family.md": "text/plain; charset=utf-8",
    "fonts/tsing-text.css": "text/css; charset=utf-8",
    "sources/display/Tsing.bf": "application/octet-stream",
    "preview/text-small-size.png": "image/png",
    "preview/text-weights.png": "image/png",
    "licenses/TsingText-OFL.txt": "text/plain; charset=utf-8",
    "docs/english-coverage.json": "application/json; charset=utf-8",
    "license": "text/plain; charset=utf-8",
    "robots.txt": "text/plain; charset=utf-8",
    "sitemap.xml": "application/xml; charset=utf-8",
}
for style in ("ExtraLight", "Light", "Regular", "Medium", "Bold", "ExtraBold", "Black"):
    for extension in ("ttf", "woff", "woff2"):
        PUBLIC_FILES[f"fonts/{extension}/TsingText-{style}.{extension}"] = f"font/{extension}"


class PublicHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.serve_public_file(body=True)

    def do_HEAD(self):
        self.serve_public_file(body=False)

    def serve_public_file(self, *, body):
        path = unquote(urlsplit(self.path).path)
        name = "index.html" if path == "/" else path.removeprefix("/")
        if name not in PUBLIC_FILES or not (ROOT / name).is_file():
            self.send_error(404, "Not found")
            return
        data = (ROOT / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", PUBLIC_FILES[name])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if body:
            self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("--port must be between 1024 and 65535")
    with ThreadingHTTPServer(("127.0.0.1", args.port), PublicHandler) as server:
        print(f"Local: http://127.0.0.1:{args.port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

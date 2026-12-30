"""The gallery: the atelier's history as a site anyone may browse, read-only.

It reads the studio volume mounted read-only, rebuilds the static site into
its own scratch directory every few minutes, swaps it in whole, and serves it.
It holds no keys, no service account token and no write access to the atelier.

  python -m mnemosyne.gallery --root /works/NAME --site /site --port 8080 --every 900
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
from pathlib import Path
import shutil
import threading
import time


def build(root: Path, site: Path) -> Path:
    from .viewer import Atelier, site as export
    fresh = site.parent/f'{site.name}.next'
    shutil.rmtree(fresh, ignore_errors=True)
    reuse(site, fresh)
    export(Atelier(root), fresh)
    old = site.parent/f'{site.name}.old'
    shutil.rmtree(old, ignore_errors=True)
    if site.exists():
        site.rename(old)
    fresh.rename(site)
    shutil.rmtree(old, ignore_errors=True)
    return site


def reuse(site: Path, fresh: Path):
    """Hard-link the previous build's media into the new one, so a rebuild does not hold two copies of it."""
    if not site.is_dir():
        return
    for path in site.rglob('*'):
        if path.is_file() and path.suffix != '.html':
            target = fresh/path.relative_to(site)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, target)


def keep_building(root: Path, site: Path, every: int):
    while True:
        try:
            if (root/'lineage.json').exists():
                build(root, site)
        except Exception as exc:  # the gallery keeps serving the last good site
            print(f'gallery: rebuild failed: {type(exc).__name__}: {exc}', flush=True)
        # A new atelier is looked at often, until its first works are here.
        time.sleep(every if site.exists() else min(every, 15))


WAITING = b'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="15"><title>Mnemosyne</title>
<style>body{margin:20vh auto;max-width:32rem;padding:0 1rem;background:#e4dfd8;color:#2a2622;font:1.2rem/1.6 serif}</style>
</head><body><h1>Mnemosyne</h1><p>The atelier is composing. Its first works will hang here in a few minutes.</p></body></html>
'''


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Before the first works the gallery is ready all the same: an installer that waits for it
        # (Flux, helm --wait) would otherwise give up in the middle of a rehearsal.
        if Path(self.directory).exists() or self.path.split('?')[0] != '/':
            return super().do_GET()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(WAITING)))
        self.end_headers()
        self.wfile.write(WAITING)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='mnemosyne.gallery')
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--site', type=Path, default=Path('/site/current'))
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--every', type=int, default=900)
    a = ap.parse_args(argv)
    a.site.parent.mkdir(parents=True, exist_ok=True)
    a.site.mkdir(exist_ok=True)
    if not (a.site/'index.html').exists():
        (a.site/'index.html').write_text('<!doctype html><meta charset="utf-8"><p>The atelier is still being assembled.</p>')
    threading.Thread(target=keep_building, args=(a.root, a.site, a.every), daemon=True).start()

    # The path is resolved on every request, so a swapped-in site is served at once.
    handler = functools.partial(Handler, directory=str(a.site))
    http.server.ThreadingHTTPServer(('', a.port), handler).serve_forever()


if __name__ == '__main__':
    main()

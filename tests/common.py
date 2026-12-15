"""Shared setup for the Playwright tests.

- The page is opened from the repo as file:// so tests need no server.
- Leaflet comes from a local copy (tests/node_modules after `npm i`, or $LEAFLET_DIST);
  without one it is fetched from cdnjs. Map tiles and all other network requests are blocked.
- The browser clock is frozen at FIXED_TIME (UTC) so demo data and billing dates are the same on any day.
- Chrome: $CHROME if set, otherwise Playwright's bundled Chromium.
"""
import asyncio, json, os, sys, tempfile
from pathlib import Path
from playwright.async_api import async_playwright, Browser, BrowserContext

ROOT = Path(__file__).resolve().parent.parent
URL = (ROOT / 'parking-osm.html').as_uri()
SHOTS = os.environ.get('SHOTS', str(Path(__file__).resolve().parent / 'shots'))
os.makedirs(SHOTS, exist_ok=True)
FIXED_TIME = os.environ.get('FIXED_TIME', '2026-12-14T10:00:00Z')
LAUNCH = {'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}
LAUNCH['args'] = ['--no-sandbox']
_dist = Path(os.environ.get('LEAFLET_DIST', Path(__file__).resolve().parent / 'node_modules/leaflet/dist'))
LJ, LC = _dist / 'leaflet.js', _dist / 'leaflet.css'
TMP = tempfile.gettempdir()
ST = "()=>JSON.parse(localStorage.getItem('osm-parking-v1')||'null')"
FAILS = []

def ok(c, msg):
    if not c: FAILS.append(msg)
    print(('PASS ' if c else 'FAIL ') + msg, flush=True)

async def route(r):
    u = r.request.url
    if u.startswith('file://'): return await r.continue_()
    if 'leaflet' in u and LJ.exists():
        if u.endswith('.js'): return await r.fulfill(path=str(LJ), content_type='application/javascript')
        if u.endswith('.css'): return await r.fulfill(path=str(LC), content_type='text/css')
    if 'cdnjs.cloudflare.com' in u and 'leaflet' in u and not LJ.exists(): return await r.continue_()
    await r.abort()

# every new page gets the frozen clock and UTC, whichever way the test opens it
_ctx_new_page, _br_new_page, _br_new_ctx = BrowserContext.new_page, Browser.new_page, Browser.new_context
async def _fix(pg):
    await pg.clock.set_fixed_time(FIXED_TIME); return pg
async def _cnp(self, *a, **k): return await _fix(await _ctx_new_page(self, *a, **k))
async def _bnp(self, *a, **k): k.setdefault('timezone_id', 'UTC'); return await _fix(await _br_new_page(self, *a, **k))
async def _bnc(self, *a, **k): k.setdefault('timezone_id', 'UTC'); return await _br_new_ctx(self, *a, **k)
BrowserContext.new_page, Browser.new_page, Browser.new_context = _cnp, _bnp, _bnc

def shot(name): return os.path.join(SHOTS, name)

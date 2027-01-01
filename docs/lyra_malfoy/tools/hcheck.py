#!/home/mpapec/.venvs/pw/bin/python
"""Headless check of the Lyra Malfoy page (replaces driving Yandex over adb).

Usage:
  hcheck.py [SITE_DIR] [--out DIR] [--eval JS]...
    SITE_DIR  folder with index.html (default ~/cl/lyra_malfoy)
    --out     where screenshots go (default /tmp/claude-10302/s/928141701386/scratchpad/hcheck)
    --eval    extra JS expressions to evaluate after load (printed as JSON)

Emulates the Samsung S23 in Yandex (384 css px wide, DPR 2.8125, touch).
Runs a smoke test: every tab renders, no JS errors, a real tap on a map pin
changes the place card without scrolling, a one-finger drag moves the map.
"""
import sys, os, json, threading, functools, http.server, socketserver, argparse
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("site", nargs="?", default=os.path.expanduser("~/cl/lyra_malfoy"))
ap.add_argument("--out", default="/tmp/claude-10302/s/928141701386/scratchpad/hcheck")
ap.add_argument("--eval", action="append", default=[])
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

# local static server on a free port, quiet
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *x): pass
H = functools.partial(Q, directory=a.site)
srv = socketserver.TCPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{port}/index.html"

res = {"url": URL, "errors": []}
# version tags must equal the file sizes, or browsers may keep stale cached data
import re
_h = open(os.path.join(a.site, "index.html")).read()
_sz = lambda f: os.path.getsize(os.path.join(a.site, f))
_t = re.search(r'const total=(\d+)', _h); _pv = re.search(r'const PV="(\d+)"', _h)
if not _t or int(_t.group(1)) != _sz("data.json"):
    res["errors"].append(f"stale data.json tag: total={_t and _t.group(1)} but data.json is {_sz('data.json')} bytes")
if not _pv or int(_pv.group(1)) != _sz("places.json") + _sz("mapdata.json") + _sz("mapdetail.json"):
    res["errors"].append("stale PV tag (places.json + mapdata.json + mapdetail.json sizes)")
def touch(page, cdp, pts_seq):
    """pts_seq: list of point lists (css px); first = start, last = end."""
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y} for x, y in pts_seq[0]]})
    for pts in pts_seq[1:]:
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y} for x, y in pts]})
        page.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
    ctx = b.new_context(viewport={"width": 384, "height": 780}, device_scale_factor=2.8125, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 16; SM-S916B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0 YaBrowser/25.6 Mobile Safari/537.36")
    page = ctx.new_page()
    page.on("pageerror", lambda e: res["errors"].append(str(e)))
    page.on("console", lambda m: m.type == "error" and res["errors"].append("console: " + m.text))
    cdp = ctx.new_cdp_session(page)
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(1500)

    # tree (default tab)
    res["tree_nodes"] = page.locator("#tsvg text").count()
    page.locator("#tsvg").screenshot(path=f"{a.out}/tree.png")
    # network
    page.click("#t-net"); page.wait_for_timeout(2500)
    res["chapter"] = page.eval_on_selector("#ch", "e=>[e.value,e.max]")
    res["net_links"] = page.evaluate("[...document.querySelectorAll('svg line, svg path')].filter(l=>l.__data__&&l.__data__.source).length")
    page.screenshot(path=f"{a.out}/net.png")
    # places
    page.click("#t-places"); page.wait_for_timeout(2500)
    page.evaluate("document.getElementById('msvg-gb').scrollIntoView({block:'start'})"); page.wait_for_timeout(300)
    res["pins"] = page.locator("#msvg-gb .pin[data-v='1']").count()
    res["card_before"] = page.text_content("#pcard h2, #pcard h3")
    # real tap on the Dorset pin
    bb = page.locator("#msvg-gb .pin[data-id='dorset']").bounding_box()
    y0 = page.evaluate("scrollY")
    if bb:
        touch(page, cdp, [[(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)]]); page.wait_for_timeout(400)
    res["card_after_tap"] = page.text_content("#pcard h2, #pcard h3")
    res["scroll_unchanged"] = page.evaluate("scrollY") == y0
    # one-finger drag, screenshot mid-drag (tearing check) and after
    m = page.locator("#msvg-gb").bounding_box()
    x0, y1 = m["x"] + m["width"] * .3, m["y"] + m["height"] * .3
    path = [[(x0 + (m["width"] * .5) * k / 12, y1 + (m["height"] * .45) * k / 12)] for k in range(13)]
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": path[0][0][0], "y": path[0][0][1]}]})
    for pts in path[1:]:
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": pts[0][0], "y": pts[0][1]}]}); page.wait_for_timeout(16)
    page.locator("#msvg-gb").screenshot(path=f"{a.out}/places_mid_drag.png")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); page.wait_for_timeout(500)
    page.locator("#msvg-gb").screenshot(path=f"{a.out}/places.png")
    res["pins_after_drag"] = page.locator("#msvg-gb .pin[data-v='1']").count()
    # back to tree: the character table must show again
    page.click("#t-tree"); page.wait_for_timeout(500)
    res["charsec_shown_on_tree"] = page.evaluate("getComputedStyle(document.getElementById('charsec')).display!=='none'")
    for js in a.eval:
        try: res.setdefault("eval", []).append(page.evaluate(js))
        except Exception as e: res.setdefault("eval", []).append("ERR " + str(e)[:200])
    b.close()
srv.shutdown()
res["shots"] = a.out
print(json.dumps(res, ensure_ascii=False, indent=1))
sys.exit(1 if res["errors"] else 0)

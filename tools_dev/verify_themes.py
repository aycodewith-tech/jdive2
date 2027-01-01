"""Theme checks: the old dark / light themes plus the new TRANSPARENT GLASS.

usage: python3 tools_dev/verify_themes.py http://127.0.0.1:8901
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8901").rstrip("/")
rep, fail = {}, []

PROBE = """() => {
  const cs = getComputedStyle(document.body), root = getComputedStyle(document.documentElement);
  const q = s => document.querySelector(s);
  const bg = el => el ? getComputedStyle(el).backgroundColor : null;
  return {
    theme: (typeof theme !== 'undefined') ? theme : null,
    bodyCls: document.body.className, htmlCls: document.documentElement.className,
    pageBg: cs.backgroundColor, htmlBg: root.backgroundColor,
    composer: bg(q('#composer')), sidebar: bg(q('#sidebar')), header: bg(q('#header')),
    send: bg(q('#send')), bubble: bg(q('#chat .msg')), modal: null,
    text: cs.color, btnLabel: q('#theme-btn') ? q('#theme-btn').innerText.trim() : null,
    blur: q('#composer') ? getComputedStyle(q('#composer')).backdropFilter : null,
    alpha: (getComputedStyle(q('#composer')).backgroundColor.match(/[\\d.]+\\)$/) || ['1)'])[0],
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1360, "height": 900})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(BASE + "/", wait_until="load")
    pg.wait_for_timeout(1500)

    # a message so there is a bubble to look at
    pg.evaluate("() => { addMsg('user', 'hello'); addMsg('agent', 'hi **there**'); }")
    pg.wait_for_timeout(300)

    seen = {}
    for want in ("dark", "light", "glass", "dark"):
        seen[want] = pg.evaluate(PROBE)
        pg.click("#theme-btn")
        pg.wait_for_timeout(500)
    rep["themes"] = seen

    g = seen["glass"]
    l = seen["light"]
    d = seen["dark"]
    if g["theme"] != "glass" or "glass" not in g["bodyCls"]:
        fail.append("the theme button does not reach the glass theme: %s" % g)
    if g["pageBg"] != "rgba(0, 0, 0, 0)":
        fail.append("the glass page is not transparent: %s" % g["pageBg"])
    if "rgba" not in (g["composer"] or ""):
        fail.append("the composer lost its readable surface in glass: %s" % g["composer"])
    if "rgba" not in (g["send"] or "") and g["send"] in ("rgba(0, 0, 0, 0)",):
        fail.append("the send button has no background in glass")
    if not g["blur"] or "blur" not in g["blur"]:
        fail.append("no backdrop blur behind the glass surfaces: %s" % g["blur"])
    if g["bubble"] in (None, "rgba(0, 0, 0, 0)"):
        fail.append("chat bubbles are invisible in glass")
    if d["theme"] != "dark" or l["theme"] != "light":
        fail.append("the old dark/light themes no longer work")

    # the glass theme survives a reload (localStorage) and the server keeps it
    pg.evaluate("() => { applyTheme('glass'); }")
    pg.wait_for_timeout(800)
    pg.reload(wait_until="load")
    pg.wait_for_timeout(1500)
    after = pg.evaluate(PROBE)
    rep["after_reload"] = after
    if after["theme"] != "glass":
        fail.append("the glass theme was not remembered after a reload: %s" % after["theme"])

    srv = pg.evaluate("""() => fetch('/api/j4/appearance').then(r => r.json())
        .then(d => ({theme: d.theme, css: !!d.css}))""")
    rep["server"] = srv
    if srv["theme"] != "glass":
        fail.append("the server did not store the glass theme: %s" % srv["theme"])

    # back to dark for the next run
    pg.evaluate("() => applyTheme('dark')")
    pg.wait_for_timeout(600)
    rep["console_errors"] = errs
    rep["page_errors"] = perrs
    if errs or perrs:
        fail.append("console/page errors: %s %s" % (errs[:3], perrs[:3]))
    rep["FAIL"] = fail
    b.close()

print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)

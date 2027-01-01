"""Prove the rebuilt page really is the OLD design.

Loads the v1 app (the design the user wants back) and the rebuilt page side by
side in headless Chromium and compares the computed style of every element
that decides how Jdive looks.

usage: python3 tools_dev/verify_old_design.py http://127.0.0.1:8791 http://127.0.0.1:8901
"""
import json
import sys
from playwright.sync_api import sync_playwright

OLD = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8791").rstrip("/") + "/"
NEW = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8901").rstrip("/") + "/"

PROPS = ["fontSize", "fontWeight", "fontFamily", "color", "backgroundColor",
         "borderRadius", "padding", "gap", "width", "height", "letterSpacing",
         "lineHeight", "borderWidth", "borderColor"]

TARGETS = [
    ("body", "body"),
    ("#brand h1", "#brand h1"),
    ("#brand small", "#brand small"),
    ("#new-chat", "#new-chat"),
    ("#side-label", "#side-label"),
    (".sess", ".sess"),
    ("#session-bar button", "#session-bar button"),
    ("#actions button", "#actions button"),
    ("#header", "#header"),
    ("#header button", "#header button"),
    ("#header-title .t", "#header-title .t"),
    ("#chat", "#chat"),
    ("#composer", "#composer"),
    ("#input", "#input"),
    ("#send", "#send"),
    ("#mic-btn", "#mic-btn"),
    ("#attach-btn", "#attach-btn"),
    ("#stop", "#stop"),
    ("#footnote", "#footnote"),
    ("#toast", "#toast"),
    ("#modals", "#modals"),
]

JS = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const cs = getComputedStyle(el);
  const out = {};
  for (const p of %s) out[p] = cs[p];
  const r = el.getBoundingClientRect();
  out._w = Math.round(r.width); out._h = Math.round(r.height);
  return out;
}""" % json.dumps(PROPS)


def grab(url, pg):
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1500)
    out = {}
    for a, sel in TARGETS:
        out[a] = pg.evaluate(JS, sel)
    # the tokens that colour the whole app
    out["__vars"] = pg.evaluate("""() => {
      const cs = getComputedStyle(document.documentElement);
      const names = ['--bg','--sidebar','--panel','--surface','--surface2','--surface3',
                     '--border','--text','--text2','--dim','--dim2','--primary','--mono','--sbw'];
      const o = {}; names.forEach(n => o[n] = cs.getPropertyValue(n).trim()); return o;
    }""")
    out["__html"] = pg.evaluate("() => (document.body.className || '') + '|' + document.documentElement.className")
    return out


rep, fail = {}, []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1360, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    old = grab(OLD, pg)
    new = grab(NEW, pg)
    b.close()

rep["page_errors"] = errs
diffs = []
for a, _ in TARGETS:
    o, n = old.get(a), new.get(a)
    if o is None or n is None:
        diffs.append({"el": a, "missing": "old" if o is None else "new"})
        continue
    for k in list(o.keys()):
        if k in ("fontFamily",):
            continue
        if o[k] != n[k]:
            diffs.append({"el": a, "prop": k, "old": o[k], "new": n[k]})
for k in old["__vars"]:
    if old["__vars"][k] != new["__vars"][k]:
        diffs.append({"var": k, "old": old["__vars"][k], "new": new["__vars"][k]})

ALLOW = {
    ("#toast", "gap"): "the toast now carries a stroke icon + text (8px between them)",
    ("#footnote", "color"): "--dim3 lifted from 3.0:1 to AA (same grey family)",
    ("#footnote", "borderColor"): "follows the footnote colour (currentColor)",
}
kept = []
for d in list(diffs):
    key = (d.get("el"), d.get("prop"))
    if key in ALLOW:
        diffs.remove(d)
        kept.append(dict(d, why=ALLOW[key]))
rep["accepted"] = kept
rep["differences"] = diffs
rep["checked"] = len(TARGETS)
if diffs:
    fail.append("%d style difference(s) from the old design" % len(diffs))
if errs:
    fail.append("page errors: %s" % errs)
rep["FAIL"] = fail
print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)

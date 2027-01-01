"""Playwright smoke-check of the Jdive v2 UI (headless Chromium).

usage: python3 tools_dev/verify_ui.py http://127.0.0.1:PORT
Prints a JSON report; exits 1 if any hard check fails.
"""
import json, sys, re
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8792/"
EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u25A0-\u25FF\u23FB-\u23FF]')

report, fail = {}, []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1360, "height": 900})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(1200)

    report["console_errors"] = errs
    report["page_errors"] = perrs
    report["title"] = pg.title()

    r = pg.evaluate("""() => {
      const uses = document.querySelectorAll('use').length;
      const syms = document.querySelectorAll('#ji-sprite symbol').length;
      const wrap = document.querySelector('#ji-sprite');
      const bad = [];
      document.querySelectorAll('use').forEach(u => {
        const h = u.getAttribute('href') || u.getAttribute('xlink:href') || '';
        if (h && !document.querySelector(h)) bad.push(h);
      });
      return {ic_defined: typeof ic, defs: Object.keys(window.ICON_DEFS||{}).length,
              uses, syms, sprite: !!wrap, dangling: bad.slice(0,10),
              iconify: typeof iconifyEmoji, EMOJI_ICON: typeof EMOJI_ICON};
    }""")
    report["icons"] = r
    if not r["sprite"] or r["syms"] < 50: fail.append("icon sprite missing/short")
    if r["dangling"]: fail.append("dangling <use>: %s" % r["dangling"])
    if r["iconify"] != "undefined": fail.append("iconifyEmoji still defined")
    if r["EMOJI_ICON"] != "undefined": fail.append("EMOJI_ICON still defined")

    # emoji left in visible chrome (ignore option/pre/code and the journal text)
    txt = pg.evaluate("""() => {
      const out = [];
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
      while (w.nextNode()) {
        const n = w.currentNode, el = n.parentElement;
        if (!el || el.closest('option,select,pre,code,script,style,textarea')) continue;
        if (el.offsetParent === null) continue;
        if (/[\\u{1F000}-\\u{1FAFF}\\u{2600}-\\u{27BF}\\u{2B00}-\\u{2BFF}]/u.test(n.nodeValue))
          out.push(n.nodeValue.trim().slice(0,60));
      }
      return out;
    }""")
    report["emoji_in_chrome"] = txt[:10]
    if txt: fail.append("emoji still visible in the chrome: %d" % len(txt))

    # layout sanity
    lay = pg.evaluate("""() => ({
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
      body_h: document.body.scrollHeight,
      sidebar: (document.getElementById('sidebar')||{}).offsetWidth,
      send: (document.getElementById('send')||{}).getBoundingClientRect ?
            Math.round(document.getElementById('send').getBoundingClientRect().width) : 0,
      mic: (document.getElementById('mic-btn')||{}).getBoundingClientRect ?
            Math.round(document.getElementById('mic-btn').getBoundingClientRect().width) : 0,
    })""")
    report["layout"] = lay
    if lay["sw"] > lay["cw"] + 1: fail.append("horizontal overflow %s>%s" % (lay["sw"], lay["cw"]))
    # The OLD design is back, so the composer keeps its compact 34px targets.
    # What matters here is that they are the original size and still clickable.
    if not (30 <= lay["send"] <= 44 and 30 <= lay["mic"] <= 44):
        fail.append("composer button size is not the v1 compact size: %s/%s" % (lay["send"], lay["mic"]))

    # contrast of the text tokens, resolved through a probe element (handles var() chains)
    con = pg.evaluate("""() => {
      function parse(c){ const m = String(c).match(/[\\d.]+/g) || [0,0,0]; return m.map(Number); }
      function lum(c){ const [r,g,b] = parse(c).slice(0,3).map(v => { v/=255;
        return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); });
        return 0.2126*r + 0.7152*g + 0.0722*b; }
      function ratio(a,b){ const l1=lum(a), l2=lum(b); const hi=Math.max(l1,l2), lo=Math.min(l1,l2);
        return +(((hi+0.05)/(lo+0.05)).toFixed(2)); }
      const probe = document.createElement('span');
      probe.style.cssText = 'position:absolute;visibility:hidden';
      document.body.appendChild(probe);
      function color(expr){ probe.style.color = expr; return getComputedStyle(probe).color; }
      const bg = color('var(--bg)');
      const out = {};
      for (const t of ['--text','--text2','--dim','--dim2','--dim3','--dim4']){
        out[t] = ratio(color('var(' + t + ')'), bg);
      }
      probe.remove();
      return out;
    }""")
    report["contrast_dark"] = con
    for tok, val in con.items():
        if val < 4.5: fail.append("contrast %s = %s:1 < 4.5" % (tok, val))

    pg.screenshot(path="/tmp/jd2_ui.png", full_page=False)
    b.close()

report["FAIL"] = fail
print(json.dumps(report, indent=1))
sys.exit(1 if fail else 0)

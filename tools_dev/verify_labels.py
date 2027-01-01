"""Every button, in every panel, must show a real label — never code.

Opens each Jdive panel in headless Chromium and scans the visible text for
the artifacts of a broken icon replacement:

    ' + ic('save') + '        ->  a JS concatenation printed as text
    <svg …>                   ->  markup printed as text
    undefined / [object Object]

usage: python3 tools_dev/verify_labels.py http://127.0.0.1:8901
"""
import json
import re
import sys
from playwright.sync_api import sync_playwright

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8901").rstrip("/") + "/"

BAD = re.compile(r"(\+\s*ic\(|ic\(['\"]|<svg|</svg>|\[object Object\]|undefined\$|\bundefined\b)")

OPENERS = [
    ("main", None),
    ("settings", "openSettings()"),
    ("profiles", "openProfiles()"),
    ("plugins", "openPlugins()"),
    ("learnings", "openLearnings()"),
    ("schedules", "openSchedules()"),
    ("connect", "openConnect()"),
    ("journal", "openJournal('all')"),
    ("selfcheck", "openSelfCheck()"),
    ("appearance", "openAppearance()"),
    ("j4:skills", "j4OpenSkills()"),
    ("j4:sky", "j4OpenSky()"),
    ("j4:agents", "j4OpenAgents()"),
    ("j4:brain", "j4OpenBrain()"),
    ("j4:workflows", "j4OpenWorkflows()"),
    ("j4:monitor", "j4OpenMonitor()"),
    ("j4:security", "j4OpenSecurity()"),
    ("j4:webapps", "j4OpenWebApps()"),
    ("j4:dev", "j4OpenDev()"),
]

SCAN = """() => {
  const out = {texts: [], buttons: 0, empty: 0};
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  while (walk.nextNode()) {
    const n = walk.currentNode, el = n.parentElement;
    if (!el || el.closest('script,style,textarea,pre,code')) continue;
    if (el.offsetParent === null) continue;
    const t = n.nodeValue.trim();
    if (t) out.texts.push(t.slice(0, 120));
  }
  document.querySelectorAll('button,a.btn,input[type=submit]').forEach(b => {
    if (b.offsetParent === null) return;
    out.buttons++;
    const label = (b.innerText || b.value || '').trim();
    const hasIcon = !!b.querySelector('svg,use,img');
    if (!label && !hasIcon) out.empty++;
  });
  return out;
}"""

rep, fail = {}, []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 950})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(1500)

    bad_hits, per_panel, buttons, empties = [], {}, 0, 0
    for name, call in OPENERS:
        if call:
            try:
                pg.evaluate("() => { try { %s } catch(e) {} }" % call)
                pg.wait_for_timeout(700)
            except Exception as e:
                per_panel[name] = "open failed: %s" % e
                continue
        r = pg.evaluate(SCAN)
        buttons = max(buttons, r["buttons"])
        empties += r["empty"]
        hits = [t for t in r["texts"] if BAD.search(t)]
        per_panel[name] = {"texts": len(r["texts"]), "bad": len(hits)}
        for h in hits:
            bad_hits.append({"panel": name, "text": h})
        # close whatever opened
        try:
            pg.evaluate("() => { try { closeModal(); } catch(e) {} "
                        "document.querySelectorAll('.j4-modal,.modal-bg').forEach(m => m.remove()); "
                        "document.body.classList.remove('modal-open'); }")
            pg.wait_for_timeout(150)
        except Exception:
            pass

    # a tool step line carries a stroke icon — it must be markup, not text
    step_html = pg.evaluate("""() => {
      addMsg('tool', '[1/3] ' + ic('check') + ' <span>done</span>', 'ok', true);
      const m = [...document.querySelectorAll('#chat .msg.tool')].pop();
      const out = {innerHTML: m.innerHTML.slice(0, 90), svg: m.querySelectorAll('svg use').length,
                   text: m.innerText.slice(0, 60)};
      m.remove(); return out; }""")
    rep["tool_step"] = step_html
    if step_html["svg"] < 1 or "<svg" in (step_html["text"] or ""):
        fail.append("a tool step prints its icon markup as text: %s" % step_html)

    rep["panels"] = per_panel
    rep["bad_text"] = bad_hits[:25]
    rep["console_errors"] = errs
    rep["page_errors"] = perrs
    if bad_hits:
        fail.append("%d element(s) print raw code as their label" % len(bad_hits))
    if errs or perrs:
        fail.append("console/page errors: %s %s" % (errs[:3], perrs[:3]))
    rep["FAIL"] = fail
    b.close()

print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)

"""Live end-to-end pass against a RUNNING Jdive (one feature after another).

    python3 tools_dev/e2e_live.py http://127.0.0.1:8792 [--run]

--run  also sends a real prompt to the configured model and waits for the reply
       (costs one small API call).  Without it the chat path is checked with a
       cancelled run instead.
"""
import json
import sys
import time
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8792").rstrip("/")
DO_RUN = "--run" in sys.argv
rep, fail = {}, []


def step(name, ok, detail=""):
    rep.setdefault("steps", []).append({"step": name, "ok": bool(ok), "detail": detail})
    if not ok:
        fail.append("%s — %s" % (name, detail))


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1340, "height": 900})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(BASE + "/", wait_until="load")
    pg.wait_for_timeout(2000)
    # a confirm_request from an earlier run is replayed to a fresh page — drop it
    pg.evaluate("""() => document.querySelectorAll('[data-confirm-req]').forEach(m => m.remove())""")
    pg.wait_for_timeout(200)

    # 1 · the app is alive and talking to its server
    st = pg.evaluate("() => fetch('/api/status').then(r => r.json())")
    step("status", bool(st.get("ok", True)) and "mode" in st,
         "mode=%s device=%s" % (st.get("mode"), st.get("device")))

    # 2 · the old design is what is on screen
    look = pg.evaluate("""() => { const cs = getComputedStyle(document.querySelector('#brand h1'));
      const sb = document.getElementById('sidebar').getBoundingClientRect();
      return {brand: cs.fontSize, sidebar: Math.round(sb.width),
              send: Math.round(document.getElementById('send').getBoundingClientRect().width),
              cls: document.body.className}; }""")
    # the sidebar width is a saved v2 preference (Feature ▸ dashboard layout ▸
    # panels.sidebar), so compare against what the user configured — only the
    # v1 type size and the send button are fixed design constants.
    want_sb = pg.evaluate("""async () => {
      try { const r = await fetch('/api/j4/dashboard'); const d = await r.json();
            return ((d.layout || {}).panels || {}).sidebar || 272; } catch (e) { return 272; }
    }""")
    look["want_sidebar"] = want_sb
    step("old design",
         look["brand"] == "19px" and look["sidebar"] == int(want_sb) and look["send"] == 34,
         json.dumps(look))

    # 3 · icons come from the original sprite (no emoji, no missing <use>)
    ic = pg.evaluate("""() => { const bad = [];
      document.querySelectorAll('use').forEach(u => {
        const h = u.getAttribute('href') || ''; if (h && !document.querySelector(h)) bad.push(h); });
      return {uses: document.querySelectorAll('use').length,
              syms: document.querySelectorAll('#ji-sprite symbol').length, bad: bad}; }""")
    step("icon sprite", ic["syms"] >= 50 and not ic["bad"], json.dumps(ic))

    # 4 · a real conversation turn
    before = pg.evaluate("() => document.querySelectorAll('#chat .msg.agent').length")
    pg.click("#input")
    pg.fill("#input", "Answer in one short sentence, do not use any tools: what is Jdive?"
            if DO_RUN else "quick check — say OK")
    pg.click("#send")
    t0 = time.time()
    got = ""
    for _ in range(120):
        pg.wait_for_timeout(1000)
        st = pg.evaluate("""() => { const m = document.querySelectorAll('#chat .msg.agent');
          const last = m.length > %d ? m[m.length - 1] : null;
          return {text: last ? last.innerText.slice(0, 200) : '',
                  streaming: last ? last.classList.contains('streaming') : false,
                  running: (typeof isRunning !== 'undefined') ? isRunning : false}; }""" % before)
        got = st["text"] if (st["text"].strip() and not st["streaming"] and not st["running"]) else ""
        if got.strip():
            break
    took = round(time.time() - t0, 1)
    step("chat send → reply", bool(got.strip()), "%ss · %r" % (took, got[:90]))
    if got.strip():
        md = pg.evaluate("""() => { const m = document.querySelectorAll('#chat .msg.agent');
          const last = m[m.length - 1]; return {html: last.innerHTML.slice(0, 120),
          blocks: last.querySelectorAll('p,ul,ol,pre,code,strong,h2,h3').length}; }""")
        step("reply rendered as markdown", md["blocks"] > 0, json.dumps(md)[:120])

    # 5 · the theme button cycles dark → light → glass
    themes = []
    for _ in range(3):
        themes.append(pg.evaluate("() => (typeof theme !== 'undefined' ? theme : '?')"))
        if themes[-1] == "glass":
            break
        pg.click("#theme-btn")
        pg.wait_for_timeout(500)
    gl = pg.evaluate("""() => ({cls: document.body.className,
        bg: getComputedStyle(document.getElementById('composer')).backgroundColor,
        blur: getComputedStyle(document.getElementById('composer')).backdropFilter})""")
    cycle = pg.evaluate("() => [THEME_NEXT.dark, THEME_NEXT.light, THEME_NEXT.glass]")
    step("theme cycle", themes[-1] == "glass" and "glass" in gl["cls"] and
         cycle == ["light", "glass", "dark"], "now %s · cycle %s · %s" % (themes, cycle, json.dumps(gl)[:110]))
    pg.evaluate("() => applyTheme('dark')")
    pg.wait_for_timeout(300)

    # 6 · settings dialog opens and saves
    pg.evaluate("() => openSettings()")
    pg.wait_for_timeout(900)
    s1 = pg.evaluate("""() => ({open: !!document.querySelector('#modals .modal'),
      hasVoice: !!document.getElementById('s-ptt-autostop'),
      save: [...document.querySelectorAll('#modals button')].some(b => /save/i.test(b.innerText))})""")
    step("settings dialog", s1["open"] and s1["hasVoice"] and s1["save"], json.dumps(s1))
    pg.evaluate("() => saveSettings()")
    pg.wait_for_timeout(900)
    s2 = pg.evaluate("() => fetch('/api/settings').then(r => r.json()).then(d => d.settings || {})")
    step("settings saved", "voice" in s2 and s2["voice"].get("ptt_auto_stop") is not None,
         "ptt_auto_stop=%s" % (s2.get("voice") or {}).get("ptt_auto_stop"))

    # 7 · profiles panel — the buttons that used to print code
    pg.evaluate("() => openProfiles()")
    pg.wait_for_timeout(1000)
    labels = pg.evaluate("""() => [...document.querySelectorAll('#modals button')]
        .filter(b => b.offsetParent !== null).map(b => b.innerText.trim()).filter(Boolean)""")
    step("profiles buttons", any("Backup" in l for l in labels) and
         not any("ic(" in l or "<svg" in l for l in labels), str(labels[:8]))
    pg.evaluate("() => closeModal()")
    pg.wait_for_timeout(300)

    # 8 · capabilities (Security) — flip one and put it back
    caps0 = pg.evaluate("() => fetch('/api/j4/security/capabilities').then(r => r.json())")
    pg.evaluate("() => j4OpenSecurity()")
    pg.wait_for_timeout(1200)
    pg.evaluate("() => j4SecTab('caps')")        # the capabilities tab
    pg.wait_for_timeout(1200)
    rows = pg.evaluate("""() => document.querySelectorAll('[data-j4cap]').length""")
    flipped = pg.evaluate("""() => fetch('/api/j4/security/capability', {method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({cap:'net.fetch', level:'deny'})}).then(r => r.json())""")
    back = pg.evaluate("""() => fetch('/api/j4/security/capability', {method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({cap:'net.fetch', level:'allow'})}).then(r => r.json())""")
    step("capabilities", rows >= 10 and flipped.get("ok") and back.get("ok"),
         "%d rows · net.fetch deny→allow ok=%s" % (rows, flipped.get("ok")))
    pg.evaluate("""() => document.querySelectorAll('.j4-modal,.modal-bg')
        .forEach(m => m.remove())""")

    # 9 · the other feature panels open cleanly
    opened = {}
    for name, call in (("skills", "j4OpenSkills()"), ("agents", "j4OpenAgents()"),
                       ("brain", "j4OpenBrain()"), ("workflows", "j4OpenWorkflows()"),
                       ("monitor", "j4OpenMonitor()"), ("webapps", "j4OpenWebApps()"),
                       ("dev", "j4OpenDev()")):
        pg.evaluate("() => { try { %s } catch(e) {} }" % call)
        pg.wait_for_timeout(700)
        n = pg.evaluate("""() => { const m = document.querySelector('[data-j4modal]');
            return m ? (m.innerText || '').length : 0; }""")
        opened[name] = n
        pg.evaluate("""() => document.querySelectorAll('.j4-modal,.modal-bg').forEach(m => m.remove())""")
        pg.wait_for_timeout(150)
    step("feature panels", all(v > 40 for v in opened.values()), json.dumps(opened))

    # 10 · journal note round-trip
    pg.evaluate("() => fetch('/api/journal/add', {method:'POST', headers:{'Content-Type':'application/json'},"
                " body: JSON.stringify({text:'e2e live note'})}).then(r => r.json())")
    j = pg.evaluate("() => fetch('/api/journal').then(r => r.json())")
    has = "e2e live note" in json.dumps(j)
    step("journal", has, "note visible: %s" % has)

    # 11 · sessions list
    ss = pg.evaluate("() => fetch('/api/sessions').then(r => r.json())")
    step("sessions", bool(ss.get("sessions")), "%d session(s)" % len(ss.get("sessions") or []))

    # 12 · no errors anywhere
    errs = [e for e in errs if "ERR_ABORTED" not in e and "ERR_NETWORK_IO_SUSPENDED" not in e]
    step("no console errors", not errs and not perrs, str((errs[:2], perrs[:2])))

    rep["console_errors"] = errs
    rep["page_errors"] = perrs
    rep["FAIL"] = fail
    b.close()

print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)

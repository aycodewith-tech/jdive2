"""Playwright check of the OLD Jdive notch + its Record / Stop pill.

usage: python3 tools_dev/verify_notch.py http://127.0.0.1:8901
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8901").rstrip("/")
URL = BASE + "/jdive"
rep, fail = {}, []


def frame_eval(pg, expr):
    return pg.evaluate("() => { const w = document.getElementById('frame').contentWindow; "
                       "return w.eval(%s); }" % json.dumps(expr))


# ── 0 · offline: the module itself knows the three sizes + has the button ──
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
try:
    from platforms.macos import notch as _N
    _html = _N.shell_html()
    rep["offline"] = {"sizes": _N.SIZES, "frame_sizes": {k: v for k, v in _N.FRAME_SIZES.items()},
                      "has_b_size": 'id="b-size"' in _html,
                      "has_b_notch": 'id="b-notch"' in _html,
                      "in_pill_only": "#b-size{display:none}" in _html,
                      "toggles_wide": "state==='wide' ? 'panel' : 'wide'" in _html}
    if tuple(_N.SIZES.get("wide", ())) != (940, 784):
        fail.append("the wide (full app) size is not 940x784: %s" % (_N.SIZES.get("wide"),))
    if _N.FRAME_SIZES.get("wide") is not None:
        fail.append("the wide frame is not the full-size one")
    if 'id="b-size"' not in _html:
        fail.append("shell_html() has no expand button")
    if "#tools #b-size,#tools #b-notch{display:none}" not in _html:
        fail.append("the expand / back-to-notch buttons are not hidden while the notch is a pill")
    if "state==='wide' ? 'panel' : 'wide'" not in _html:
        fail.append("the expand button does not toggle panel <-> wide")
    if 'id="b-notch"' not in _html:
        fail.append("there is no way back to the notch: #b-notch is missing")
    if "#tools #b-size,#tools #b-notch{display:none}" not in _html:
        fail.append("the back-to-notch button is not hidden while the notch is a pill")
    if "setState(state==='pill' ? 'panel' : 'pill')" not in _html:
        fail.append("tapping the bar does not open the panel / go back to the notch")
except Exception as e:                                    # pragma: no cover
    fail.append("could not import the notch module offline: %s" % e)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 330, "height": 40})
    errs, perrs, reqs = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.on("request", lambda r: reqs.append(r.method + " " + r.url.split("/api/")[-1])
          if "/api/" in r.url else None)
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(1800)

    # ── 1 · the shell is the old one ───────────────────────────────────────
    shell = pg.evaluate("""() => {
      const isl = document.getElementById('island'), cs = getComputedStyle(isl);
      const btn = id => { const e = document.getElementById(id); if (!e) return null;
        const r = e.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height)}; };
      return {
        body: document.body.className,
        radius: cs.borderRadius, bg: cs.backgroundImage.slice(0, 70),
        state: window.__jdiveState ? window.__jdiveState() : null,
        rec: btn('b-rec'), stop: btn('b-stop'),
        recOpacity: getComputedStyle(document.getElementById('tools')).opacity,
        oldButtons: ['b-new', 'b-min'].map(i => !!document.getElementById(i)),
        notchBtn: (() => { const e = document.getElementById('b-notch'); if (!e) return null;
          const cs = getComputedStyle(e); return {display: cs.display, title: e.title}; })(),
        sizeBtn: (() => { const e = document.getElementById('b-size'); if (!e) return null;
          const cs = getComputedStyle(e), r = e.getBoundingClientRect();
          return {display: cs.display, w: Math.round(r.width), h: Math.round(r.height),
                  title: e.title}; })(),
        frame: (() => { const f = document.getElementById('frame');
          return {src: f.getAttribute('src'), w: f.style.width, h: f.style.height}; })(),
        wave: !!document.getElementById('wave'),
      };
    }""")
    rep["shell"] = shell
    if shell["radius"] != "0px 0px 20px 20px":
        fail.append("pill corner radius is not the old 20px one: %s" % shell["radius"])
    if "rgb(28, 30, 37)" not in shell["bg"] and "rgb(17, 18, 23)" not in shell["bg"]:
        fail.append("pill gradient is not the old #1c1e25 -> #111217: %s" % shell["bg"])
    if not shell["rec"] or not shell["stop"]:
        fail.append("Record / Stop missing from the pill")
    if shell["recOpacity"] != "1":
        fail.append("the pill buttons are hidden while collapsed")
    if any(shell["oldButtons"]):
        fail.append("the old new/collapse buttons are still there")
    # the expand button: present, but the pill is Record + Stop only
    if not shell["sizeBtn"]:
        fail.append("the expand button (#b-size) is missing from the notch")
    elif shell["sizeBtn"]["display"] != "none":
        fail.append("the expand button is showing in the pill: %s" % shell["sizeBtn"])
    if not shell["notchBtn"]:
        fail.append("the back-to-notch button (#b-notch) is missing from the notch")
    elif shell["notchBtn"]["display"] != "none":
        fail.append("the back-to-notch button is showing in the pill: %s" % shell["notchBtn"])
    if not shell["wave"]:
        fail.append("no waveform element for the recording animation")
    if shell["state"] != "pill":
        fail.append("the notch did not start collapsed")

    # ── 2 · the frame is the real app ──────────────────────────────────────
    inner = pg.evaluate("""() => { const d = document.getElementById('frame').contentDocument;
      return {title: d.title, hasInput: !!d.getElementById('input'),
              hasSkin: !!d.getElementById('jdive-skin')}; }""")
    rep["frame"] = inner
    if not inner["hasInput"]:
        fail.append("the frame did not load the app")

    # ── 3 · click the pill -> the minimal (old) panel ──────────────────────
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(800)
    panel = pg.evaluate("""() => ({state: window.__jdiveState(), cls: document.body.className,
        frame: (() => { const f = document.getElementById('frame');
          return {w: f.style.width, h: f.style.height}; })()})""")
    rep["panel"] = panel
    if panel["state"] != "panel":
        fail.append("clicking the pill did not open the panel")
    if panel["frame"]["w"] != "470px" or panel["frame"]["h"] != "600px":
        fail.append("panel frame size is not the old 470x600: %s" % panel["frame"])
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    if pg.evaluate("() => window.__jdiveState()") != "pill":
        fail.append("Escape did not collapse back to the pill")

    # ── 3b · the EXPAND button — minimal panel <-> the full app display ────
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(600)
    pg.set_viewport_size({"width": 470, "height": 640})   # the real panel window
    pg.wait_for_timeout(300)
    in_panel = pg.evaluate("""() => { const e = document.getElementById('b-size');
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      const ex = e.querySelector('.ic-expand'), co = e.querySelector('.ic-collapse');
      return {state: window.__jdiveState(), display: cs.display, title: e.title,
              w: Math.round(r.width), h: Math.round(r.height),
              expandIcon: getComputedStyle(ex).display, collapseIcon: getComputedStyle(co).display,
              recStill: getComputedStyle(document.getElementById('b-rec')).display,
              stopStill: getComputedStyle(document.getElementById('b-stop')).display}; }""")
    rep["expand_in_panel"] = in_panel
    if in_panel["display"] == "none":
        fail.append("the expand button is still hidden in the panel")
    if in_panel["expandIcon"] == "none":
        fail.append("the expand icon is not the one showing in the panel")
    if "Expand" not in in_panel["title"]:
        fail.append("the expand button does not say what it does: %r" % in_panel["title"])
    if in_panel["recStill"] == "none" or in_panel["stopStill"] == "none":
        fail.append("Record / Stop disappeared from the toolbar")

    # click it -> wide: the full app display
    pg.set_viewport_size({"width": 940, "height": 784})       # the native wide window
    pg.click("#b-size")
    pg.wait_for_timeout(700)
    wide = pg.evaluate("""() => { const f = document.getElementById('frame');
      const d = f.contentDocument, isl = getComputedStyle(document.getElementById('island'));
      const e = document.getElementById('b-size');
      const sb = d.getElementById('sidebar'), st = document.getElementById('stage');
      return {state: window.__jdiveState(), cls: document.body.className,
              frame: {w: f.getBoundingClientRect().width, h: f.getBoundingClientRect().height,
                      cssW: f.style.width, cssH: f.style.height},
              stage: {w: Math.round(st.getBoundingClientRect().width),
                      h: Math.round(st.getBoundingClientRect().height)},
              bar: {x: Math.round(document.getElementById('bar').getBoundingClientRect().x),
                    y: Math.round(document.getElementById('bar').getBoundingClientRect().y)},
              radius: isl.borderRadius, title: e.title,
              expandIcon: getComputedStyle(e.querySelector('.ic-expand')).display,
              collapseIcon: getComputedStyle(e.querySelector('.ic-collapse')).display,
              grip: getComputedStyle(document.getElementById('grip')).opacity,
              appSidebar: sb ? Math.round(sb.getBoundingClientRect().width) : 0,
              appComposer: !!d.getElementById('input'),
              appHeader: (d.getElementById('brand') || {}).textContent || ''}; }""")
    rep["wide"] = wide
    if wide["state"] != "wide" or "st-wide" not in wide["cls"]:
        fail.append("clicking Expand did not switch to the wide state: %s" % wide["state"])
    if abs(wide["frame"]["w"] - wide["stage"]["w"]) > 2 or abs(wide["frame"]["h"] - wide["stage"]["h"]) > 2:
        fail.append("the frame does not fill the wide window: %s vs stage %s"
                    % (wide["frame"], wide["stage"]))
    if wide["stage"]["w"] < 900 or wide["stage"]["h"] < 700:
        fail.append("the wide stage is not the full app display: %s" % wide["stage"])
    if wide["bar"]["y"] != 0:
        fail.append("the bar scrolled out of the shell: %s" % wide["bar"])
    if wide["frame"]["cssW"] != "100%":
        fail.append("the frame is not the full-size one in the wide state")
    if "0px 0px 26px 26px" != wide["radius"]:
        fail.append("the wide shell radius is not the old 26px one: %s" % wide["radius"])
    if wide["collapseIcon"] == "none" or wide["expandIcon"] != "none":
        fail.append("the button still shows the expand icon while expanded")
    if "Collapse" not in wide["title"]:
        fail.append("the expand button does not offer to collapse again: %r" % wide["title"])
    if wide["grip"] == "0":
        fail.append("the resize grip is not available in the wide state")
    if wide["appSidebar"] < 200:
        fail.append("the full app sidebar is not on screen in the wide state: %s" % wide["appSidebar"])
    if not wide["appComposer"]:
        fail.append("the composer is missing in the wide state")

    # it goes back
    pg.click("#b-size")
    pg.wait_for_timeout(600)
    back = pg.evaluate("""() => { const f = document.getElementById('frame');
      return {state: window.__jdiveState(), w: f.style.width, h: f.style.height,
              title: document.getElementById('b-size').title}; }""")
    rep["collapse_back"] = back
    if back["state"] != "panel" or back["w"] != "470px" or back["h"] != "600px":
        fail.append("the expand button did not come back to the minimal panel: %s" % back)
    pg.set_viewport_size({"width": 330, "height": 40})

    # Escape from the wide state collapses all the way to the pill
    pg.set_viewport_size({"width": 940, "height": 784})
    pg.click("#b-size")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    esc = pg.evaluate("() => ({state: window.__jdiveState(), cls: document.body.className})")
    rep["escape_from_wide"] = esc
    if esc["state"] != "pill":
        fail.append("Escape from the wide state did not collapse to the pill: %s" % esc)
    pg.set_viewport_size({"width": 330, "height": 40})

    # ── the way back to the notch ──────────────────────────────────────────
    # (a) tap the bar: notch -> panel, panel -> notch
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    t1 = pg.evaluate("() => window.__jdiveState()")
    pg.set_viewport_size({"width": 470, "height": 640})
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    t2 = pg.evaluate("() => window.__jdiveState()")
    rep["tap_bar"] = [t1, t2]
    if t1 != "panel" or t2 != "pill":
        fail.append("tapping the bar did not toggle panel -> notch: %s" % [t1, t2])

    # (b) the back-to-notch button: panel -> notch, and wide -> notch
    pg.set_viewport_size({"width": 470, "height": 640})
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    nb = pg.evaluate("""() => { const e = document.getElementById('b-notch');
      const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      return {display: cs.display, w: Math.round(r.width), h: Math.round(r.height),
              title: e.title, inBar: !!e.closest('#bar')}; }""")
    rep["notch_btn_in_panel"] = nb
    if nb["display"] == "none" or nb["w"] < 20:
        fail.append("the back-to-notch button is not on screen in the panel: %s" % nb)
    pg.click("#b-notch")
    pg.wait_for_timeout(500)
    n1 = pg.evaluate("() => window.__jdiveState()")
    # panel -> wide -> back-to-notch -> pill
    pg.set_viewport_size({"width": 470, "height": 640})
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    pg.click("#b-size")
    pg.wait_for_timeout(500)
    pg.set_viewport_size({"width": 940, "height": 784})
    pg.wait_for_timeout(200)
    w0 = pg.evaluate("() => window.__jdiveState()")
    pg.click("#b-notch")
    pg.wait_for_timeout(500)
    n2 = pg.evaluate("() => ({state: window.__jdiveState(), cls: document.body.className})")
    rep["back_to_notch_btn"] = {"from_panel": n1, "wide_before": w0, "from_wide": n2}
    if n1 != "pill":
        fail.append("the back-to-notch button did not collapse the panel to the pill: %s" % n1)
    if w0 != "wide":
        fail.append("could not reach the wide state to test the way back: %s" % w0)
    if n2["state"] != "pill" or "st-pill" not in n2["cls"]:
        fail.append("the back-to-notch button did not collapse the full app to the pill: %s" % n2)

    # (c) in the full app, tapping the top bar goes straight back to the notch
    pg.set_viewport_size({"width": 330, "height": 40})
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    pg.click("#b-size")
    pg.wait_for_timeout(450)
    pg.set_viewport_size({"width": 940, "height": 784})
    pg.wait_for_timeout(200)
    pg.click("#bar", position={"x": 300, "y": 20})
    pg.wait_for_timeout(500)
    wb = pg.evaluate("() => window.__jdiveState()")
    rep["tap_bar_in_wide"] = wb
    if wb != "pill":
        fail.append("tapping the top bar in the full app did not go back to the notch: %s" % wb)

    # (d) a drag on the bar is not a tap — it must not collapse the panel
    pg.set_viewport_size({"width": 470, "height": 640})
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(450)
    pg.mouse.move(120, 20)
    pg.mouse.down()
    pg.mouse.move(210, 34, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    drag = pg.evaluate("() => window.__jdiveState()")
    rep["drag_bar_keeps_panel"] = drag
    if drag != "panel":
        fail.append("dragging the bar collapsed the panel (a drag is not a tap): %s" % drag)

    # (e) a double-click on the panel's bar still grows it to the full app
    pg.set_viewport_size({"width": 330, "height": 40})
    pg.evaluate("() => window.__jdiveSetState('panel', true)")
    pg.wait_for_timeout(400)
    pg.set_viewport_size({"width": 470, "height": 640})
    pg.dblclick("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(500)
    d1 = pg.evaluate("() => window.__jdiveState()")
    rep["dblclick_panel_to_wide"] = d1
    if d1 != "wide":
        fail.append("double-clicking the panel's bar no longer grows it to the full app: %s" % d1)
    pg.click("#b-notch")
    pg.wait_for_timeout(450)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    # a first click (inactive window) on the expand button also works
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(500)
    pt = pg.evaluate("""() => { const b = document.getElementById('b-size').getBoundingClientRect();
      return [Math.round(b.x + b.width / 2), Math.round(b.y + b.height / 2)]; }""")
    pg.evaluate("() => window.__jdiveTap(%d, %d)" % (pt[0], pt[1]))
    pg.wait_for_timeout(500)
    tapw = pg.evaluate("() => window.__jdiveState()")
    rep["first_click_expand"] = {"point": pt, "state": tapw}
    if tapw != "wide":
        fail.append("a first click on the expand button did not open the full app: %s" % tapw)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    # ── 4 · Record / Stop drive the push-to-talk engine ────────────────────
    frame_eval(pg, "ptt.native = true")        # the real window is native
    pg.click("#b-rec")
    # opening the microphone can take a moment — wait for the engine to confirm
    ptt_state = {}
    for _ in range(24):
        pg.wait_for_timeout(250)
        ptt_state = pg.evaluate("() => fetch('/api/ptt/state').then(r => r.json())")
        if ptt_state.get("recording"):
            break
    pg.wait_for_timeout(500)
    rec = pg.evaluate("""() => ({cls: document.body.className,
        txt: document.getElementById('stxt').textContent,
        wave: getComputedStyle(document.getElementById('wave')).opacity})""")
    rep["recording"] = {"pill": rec, "ptt": {k: ptt_state.get(k) for k in
                                             ("recording", "state", "engine", "error")}}
    if "recording" not in rec["cls"]:
        fail.append("Record did not switch the pill into the recording animation")
    if not ptt_state.get("recording"):
        fail.append("Record did not open the microphone: %s" % ptt_state.get("error"))
    if rec["wave"] != "1":
        fail.append("the waveform is not visible while recording")
    if not any("ptt/down" in r for r in reqs):
        fail.append("Record never called /api/ptt/down")

    # Stop cancels the recording and nothing is sent
    pg.click("#b-stop")
    pg.wait_for_timeout(1200)
    after = pg.evaluate("() => ({cls: document.body.className, txt: document.getElementById('stxt').textContent})")
    rep["after_stop"] = after
    if "recording" in after["cls"]:
        fail.append("Stop left the pill in the recording state")
    if any("api/run" in r for r in reqs):
        fail.append("Stop sent a message anyway")
    if not any("ptt/cancel" in r for r in reqs):
        fail.append("Stop did not cancel the recording")

    # ── 5 · the response animation (thinking + speaking) ───────────────────
    frame_eval(pg, "window.__jdiveVoiceState = function(){ return {recording:false, partial:'', speaking:false, running:true}; };")
    pg.wait_for_timeout(700)
    busy = pg.evaluate("() => ({cls: document.body.className, txt: document.getElementById('stxt').textContent})")
    frame_eval(pg, "window.__jdiveVoiceState = function(){ return {recording:false, partial:'', speaking:true, running:false}; };")
    pg.wait_for_timeout(700)
    spk = pg.evaluate("() => ({cls: document.body.className, txt: document.getElementById('stxt').textContent})")
    rep["animations"] = {"thinking": busy, "speaking": spk}
    if "busy" not in busy["cls"]:
        fail.append("the thinking animation never turns on while a run is going")
    if "speaking" not in spk["cls"]:
        fail.append("the response (speaking) animation never turns on")
    frame_eval(pg, "window.__jdiveVoiceState = function(){ return {recording:false, partial:'', speaking:false, running:false}; };")

    # ── 5b · the FIRST click on an inactive window ─────────────────────────
    # macOS spends that click activating the app, so Cocoa's click monitor
    # forwards the point to window.__jdiveTap — which must press the button
    # under it instead of opening the panel.
    tap_fn = pg.evaluate("() => typeof window.__jdiveTap")
    if tap_fn != "function":
        fail.append("the shell has no __jdiveTap router for the first click")
    pts = pg.evaluate("""() => { const r = id => { const b = document.getElementById(id).getBoundingClientRect();
        return [Math.round(b.x + b.width / 2), Math.round(b.y + b.height / 2)]; };
      return {rec: r('b-rec'), stop: r('b-stop')}; }""")
    frame_eval(pg, "ptt.native = true")
    pg.evaluate("() => window.__jdiveTap(%d, %d)" % (pts["rec"][0], pts["rec"][1]))
    rec2 = {}
    for _ in range(24):
        pg.wait_for_timeout(250)
        rec2 = pg.evaluate("() => fetch('/api/ptt/state').then(r => r.json())")
        if rec2.get("recording"):
            break
    routed = pg.evaluate("() => ({state: window.__jdiveState(), cls: document.body.className})")
    rep["first_click_routing"] = {"point": pts["rec"], "shell": routed,
                                  "recording": rec2.get("recording")}
    if routed["state"] != "pill":
        fail.append("a first click on Record opened the panel instead of recording")
    if not rec2.get("recording"):
        fail.append("a first click on Record did not start the microphone")
    pg.evaluate("() => window.__jdiveTap(%d, %d)" % (pts["stop"][0], pts["stop"][1]))
    pg.wait_for_timeout(900)
    if "recording" in pg.evaluate("() => document.body.className"):
        fail.append("a first click on Stop did not cancel the recording")
    # a click on the pill's body still opens the panel
    pg.evaluate("() => window.__jdiveTap(120, 20)")
    pg.wait_for_timeout(700)
    if pg.evaluate("() => window.__jdiveState()") != "panel":
        fail.append("__jdiveTap did not open the panel from the pill body")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    # ── 6 · spoken while collapsed, printed while the panel is open ────────
    say = pg.evaluate("""() => { const w = document.getElementById('frame').contentWindow;
      w.eval('window.__said = []; speakReply = function(t){ window.__said.push(t); };');
      w.speakIfWanted('first');
      return w.eval('window.__said.slice()'); }""")
    pg.click("#bar", position={"x": 120, "y": 20})
    pg.wait_for_timeout(500)
    say2 = pg.evaluate("""() => { const w = document.getElementById('frame').contentWindow;
      w.speakIfWanted('second'); return w.eval('window.__said.slice()'); }""")
    rep["speaker"] = {"pill": say, "panel": say2, "state": pg.evaluate("() => window.__jdiveState()")}
    if say != ["first"]:
        fail.append("a reply was not spoken while the notch was collapsed: %s" % say)
    if say2 != ["first"]:
        fail.append("a reply was still spoken with the panel open: %s" % say2)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)

    # ── 7 · the glass theme reaches the shell ──────────────────────────────
    pg.evaluate("""() => { const d = document.getElementById('frame').contentDocument;
        d.body.classList.add('glass'); }""")
    pg.wait_for_timeout(700)
    gl = pg.evaluate("""() => { const cs = getComputedStyle(document.getElementById('island'));
        return {cls: document.body.className, bg: cs.backgroundImage,
                stage: getComputedStyle(document.getElementById('stage')).backgroundColor}; }""")
    rep["glass"] = gl
    if "glass" not in gl["cls"]:
        fail.append("the shell does not follow the page's glass theme")
    if "rgba" not in gl["bg"]:
        fail.append("the glass pill is not translucent: %s" % gl["bg"])
    pg.evaluate("""() => { const d = document.getElementById('frame').contentDocument;
        d.body.classList.remove('glass'); }""")

    # ── 8 · reduced motion stills the pill ─────────────────────────────────
    pg.emulate_media(reduced_motion="reduce")
    pg.wait_for_timeout(300)
    rm = pg.evaluate("""() => { const i = document.querySelector('#wave i');
        return {wave: i ? getComputedStyle(i).animationDuration : null,
                island: getComputedStyle(document.getElementById('island')).transitionDuration}; }""")
    rep["reduced_motion"] = rm
    if rm["wave"] and rm["wave"] not in ("1e-05s", "0s"):
        fail.append("reduced motion does not stop the waveform: %s" % rm["wave"])
    pg.emulate_media(reduced_motion="no-preference")

    rep["console_errors"] = errs
    rep["page_errors"] = perrs
    errs = [e for e in errs if "ERR_NETWORK_IO_SUSPENDED" not in e and "ERR_ABORTED" not in e]
    rep["console_errors"] = errs
    if errs or perrs:
        fail.append("console/page errors: %s %s" % (errs[:3], perrs[:3]))
    rep["FAIL"] = fail
    b.close()

print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)

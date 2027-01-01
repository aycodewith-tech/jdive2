"""Live native check of the notch's EXPAND button.

Starts the server (no native window), then opens the REAL notch window
(platforms.macos.notch.run_notch_window) and drives the shell through
    pill -> panel -> (expand) -> wide / full app -> (collapse) -> panel -> pill
reading the real NSPanel frame after every step, and takes a screenshot while
the full app is on screen.

    python3 tools_dev/notch_live_drive.py [port]
"""
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8941
URL = "http://127.0.0.1:%d" % PORT

log, fail = {}, []


def shot(path):
    subprocess.run(["screencapture", "-x", path], check=False)
    return path


def ocr(path):
    """Windows-OCR is not here; use the Vision-based helper the app already has."""
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools_dev", "ocr_img.py"), path],
                           capture_output=True, text=True, timeout=90)
        return (r.stdout or "").strip()
    except Exception as e:
        return "ocr failed: %s" % e


def drive(notch):
    import webview  # noqa: F401
    t0 = time.time()
    while time.time() - t0 < 20 and (notch.native is None or notch.win is None):
        time.sleep(0.1)
    time.sleep(2.0)

    def js(expr):
        return notch.win.evaluate_js(expr)

    def frame():
        try:
            f = notch.native.frame()
            return (round(float(f.origin.x)), round(float(f.origin.y)),
                    round(float(f.size.width)), round(float(f.size.height)))
        except Exception as e:
            return ("err", str(e))

    def step(name):
        log[name] = {"frame": frame(), "state": js("window.__jdiveState()")}
        return log[name]

    try:
        js("window.__jdiveSetState('pill', true)")
        time.sleep(0.8)
        step("1_pill")
        if log["1_pill"]["frame"][2:] != (330, 40):
            fail.append("pill is not 330x40: %s" % (log["1_pill"]["frame"],))
        lst = js("""(function(){ var e=document.getElementById('b-size');
            var cs=getComputedStyle(e); return {display:cs.display,
              rec:getComputedStyle(document.getElementById('b-rec')).display}; })()""")
        log["1_pill"]["buttons"] = lst
        if json.loads(json.dumps(lst)).get("display") != "none":
            fail.append("expand button visible in the pill: %s" % (lst,))

        # the first click, routed the way Cocoa's click monitor does it
        js("window.__jdiveTap(120, 20)")
        time.sleep(1.1)
        step("2_panel")
        if log["2_panel"]["frame"][2:] != (470, 640):
            fail.append("panel is not 470x640: %s" % (log["2_panel"]["frame"],))
        bs = js("""(function(){ var e=document.getElementById('b-size');
            var r=e.getBoundingClientRect(); return {x:Math.round(r.x+r.width/2),
              y:Math.round(r.y+r.height/2), w:Math.round(r.width),
              display:getComputedStyle(e).display, title:e.title}; })()""")
        log["2_panel"]["expand_button"] = bs
        if bs["display"] == "none":
            fail.append("expand button hidden in the panel")

        # the expand click
        js("window.__jdiveTap(%d, %d)" % (bs["x"], bs["y"]))
        time.sleep(1.6)
        step("3_wide")
        if log["3_wide"]["frame"][2:] != (940, 784):
            fail.append("wide is not 940x784: %s" % (log["3_wide"]["frame"],))
        inner = js("""(function(){ var f=document.getElementById('frame'), d=f.contentDocument;
            var sb=d.getElementById('sidebar').getBoundingClientRect();
            return {frame:[Math.round(f.getBoundingClientRect().width),
                           Math.round(f.getBoundingClientRect().height)],
                    sidebar:Math.round(sb.width), composer:!!d.getElementById('input'),
                    title:document.getElementById('b-size').title,
                    grow:getComputedStyle(document.getElementById('grip')).opacity}; })()""")
        log["3_wide"]["app"] = inner
        if inner["sidebar"] < 200 or not inner["composer"]:
            fail.append("the full app is not rendered in the wide window: %s" % (inner,))
        shot("/tmp/jd2_wide.png")
        log["3_wide"]["ocr"] = ocr("/tmp/jd2_wide.png")[:400]

        # collapse again
        bs2 = js("""(function(){ var e=document.getElementById('b-size');
            var r=e.getBoundingClientRect(); return {x:Math.round(r.x+r.width/2),
              y:Math.round(r.y+r.height/2)}; })()""")
        js("window.__jdiveTap(%d, %d)" % (bs2["x"], bs2["y"]))
        time.sleep(1.2)
        step("4_panel_again")
        if log["4_panel_again"]["frame"][2:] != (470, 640):
            fail.append("collapse did not return to the panel: %s" % (log["4_panel_again"]["frame"],))

        # back to the notch
        js("window.__jdiveSetState('pill')")
        time.sleep(1.0)
        step("5_pill_again")
        if log["5_pill_again"]["frame"][2:] != (330, 40):
            fail.append("did not collapse to the pill: %s" % (log["5_pill_again"]["frame"],))

        # ── the way back to the notch, in the REAL window ──────────────────
        def centre(sel):
            return js("""(function(){ var e=document.querySelector('%s');
                var r=e.getBoundingClientRect();
                return {x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)}; })()""" % sel)

        # tap the bar in the notch -> panel
        js("window.__jdiveTap(120, 20)")
        time.sleep(1.0)
        step("6_tap_bar_to_panel")
        if log["6_tap_bar_to_panel"]["frame"][2:] != (470, 640):
            fail.append("tapping the bar did not open the panel: %s"
                        % (log["6_tap_bar_to_panel"]["frame"],))

        # tap the bar in the panel -> back to the notch
        js("window.__jdiveTap(120, 20)")
        time.sleep(1.0)
        step("7_tap_bar_to_notch")
        if log["7_tap_bar_to_notch"]["frame"][2:] != (330, 40):
            fail.append("tapping the top bar of the mini app did not go back to the notch: %s"
                        % (log["7_tap_bar_to_notch"]["frame"],))

        # notch -> panel -> full app -> the back-to-notch button
        js("window.__jdiveTap(120, 20)")
        time.sleep(0.9)
        b = centre("#b-size")
        log["7b_expand_pt"] = b
        js("window.__jdiveTap(%d, %d)" % (b["x"], b["y"]))
        time.sleep(1.6)
        step("8_wide_again")
        if log["8_wide_again"]["frame"][2:] != (940, 784):
            fail.append("could not reach the wide state: %s" % (log["8_wide_again"]["frame"],))
        nb = centre("#b-notch")
        log["8b_notch_btn"] = js("""(function(){ var e=document.getElementById('b-notch');
            return {d:getComputedStyle(e).display, title:e.title}; })()""")
        log["8b_notch_btn"]["point"] = nb
        js("window.__jdiveTap(%d, %d)" % (nb["x"], nb["y"]))
        time.sleep(1.2)
        step("9_notch_btn_from_wide")
        if log["9_notch_btn_from_wide"]["frame"][2:] != (330, 40):
            fail.append("the back-to-notch button did not collapse the full app: %s"
                        % (log["9_notch_btn_from_wide"]["frame"],))

        # notch -> panel -> full app -> tap the top of the app -> the notch
        js("window.__jdiveTap(120, 20)")
        time.sleep(0.9)
        b = centre("#b-size")
        js("window.__jdiveTap(%d, %d)" % (b["x"], b["y"]))
        time.sleep(1.5)
        js("window.__jdiveTap(300, 20)")
        time.sleep(1.2)
        step("10_tap_app_top_to_notch")
        if log["10_tap_app_top_to_notch"]["frame"][2:] != (330, 40):
            fail.append("tapping the top of the full app did not go back to the notch: %s"
                        % (log["10_tap_app_top_to_notch"]["frame"],))
    except Exception as e:
        fail.append("driver error: %s: %s" % (type(e).__name__, e))
    finally:
        log["FAIL"] = fail
        log["pill_again_frame"] = log.get("5_pill_again", {}).get("frame")
        open("/tmp/jd2_notch_live.json", "w").write(json.dumps(log, indent=1))
        print(json.dumps(log, indent=1))
        try:
            notch.win.destroy()
        except Exception:
            pass


def main():
    env = dict(os.environ)
    home = os.environ.get("JDIVE2_HOME") or "/tmp/jd2_live_home"
    os.makedirs(home, exist_ok=True)
    env["JDIVE2_HOME"] = home
    srv = subprocess.Popen([sys.executable, "app.py", "--port", str(PORT), "--no-native",
                            "--no-browser", "--no-shortcut"], cwd=ROOT, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < 30:
        try:
            with urllib.request.urlopen(URL + "/", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.4)
    from platforms.macos import notch as N
    _orig = N._post_start

    def _post(n):
        _orig(n)
        threading.Thread(target=drive, args=(n,), daemon=True).start()

    N._post_start = _post
    try:
        N.run_notch_window(None, URL)
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=6)
        except Exception:
            srv.kill()
    print("FAIL:", fail)


main()

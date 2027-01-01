"""Probe: in the REAL notch window, is there a way back from wide -> notch?

  pill -> panel -> wide, then measure the shell bar + toolbar, and try a tap on
  the top bar (what a user does when they want to go back to the notch).

    python3 tools_dev/notch_probe_top.py [port]
"""
import json, os, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8943
URL = "http://127.0.0.1:%d" % PORT
out = {}


def drive(notch):
    import webview  # noqa
    t0 = time.time()
    while time.time() - t0 < 20 and (notch.native is None or notch.win is None):
        time.sleep(0.1)
    time.sleep(2.5)

    def js(expr):
        return notch.win.evaluate_js(expr)

    def fr():
        f = notch.native.frame()
        return [round(float(f.origin.x)), round(float(f.origin.y)),
                round(float(f.size.width)), round(float(f.size.height))]

    try:
        js("window.__jdiveSetState('panel')")
        time.sleep(1.0)
        js("window.__jdiveSetState('wide')")
        time.sleep(1.4)
        out["wide_frame"] = fr()
        out["state"] = js("window.__jdiveState()")
        out["bar"] = js("""(function(){
            var b=document.getElementById('bar'), r=b.getBoundingClientRect(),
                cs=getComputedStyle(b), t=document.getElementById('tools');
            return {rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                    display:cs.display, opacity:cs.opacity, z:cs.zIndex,
                    toolsOpacity:getComputedStyle(t).opacity,
                    buttons:Array.prototype.map.call(document.querySelectorAll('#tools button'),
                      function(x){var q=x.getBoundingClientRect();return {id:x.id,
                        d:getComputedStyle(x).display, x:Math.round(q.x+q.width/2),
                        y:Math.round(q.y+q.height/2), title:x.title};})};})()""")
        out["hit_at_bar_centre"] = js("""(function(){var e=document.elementFromPoint(235,20);
            return e ? (e.id||e.tagName) : null;})()""")
        # a tap on the top bar, the way the user does it
        js("window.__jdiveTap(140, 20)")
        time.sleep(1.2)
        out["after_tap_bar"] = {"state": js("window.__jdiveState()"), "frame": fr()}
        # a tap on the app header inside the frame (the top of the app)
        out["hdr"] = js("""(function(){var d=document.getElementById('frame').contentDocument;
            var h=d.getElementById('header'); if(!h) return null; var r=h.getBoundingClientRect();
            return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];})()""")
        js("window.__jdiveTap(235, 60)")
        time.sleep(1.0)
        out["after_tap_app_top"] = {"state": js("window.__jdiveState()"), "frame": fr()}
        # the collapse-to-panel button, if the shell has one
        out["collapse_button_state"] = js("""(function(){var e=document.getElementById('b-notch');
            return e ? {d:getComputedStyle(e).display, title:e.title} : 'no b-notch button';})()""")
    except Exception as e:
        out["error"] = "%s: %s" % (type(e).__name__, e)
    finally:
        print(json.dumps(out, indent=1), flush=True)
        open("/tmp/jd2_probe_top.json", "w").write(json.dumps(out, indent=1))
        try:
            notch.win.destroy()
        except Exception:
            pass


def main():
    env = dict(os.environ)
    home = "/tmp/jd2_probe_home"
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


main()

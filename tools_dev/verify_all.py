#!/usr/bin/env python3
"""Run every Jdive check in one go and print one table.

    python3 tools_dev/verify_all.py [--v1 http://127.0.0.1:8902]

--v1 must be a FRESH v1 instance (JMAK5_HOME=<empty dir> python3 ~/jdive/app.py
--port 8902 --no-native --no-browser): the user's own v1 has a custom accent
colour and sidebar width, which would show up as false differences.

Starts its own server on a free port with a throw-away data folder, runs the
offline checks first, then every Playwright check against that server.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

V1 = "http://127.0.0.1:8791"
if "--v1" in sys.argv:
    V1 = sys.argv[sys.argv.index("--v1") + 1]


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_up(url, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def run(name, cmd, timeout=420):
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "") + (r.stderr or "")
        code = r.returncode
    except subprocess.TimeoutExpired:
        out, code = "timeout", 124
    dt = round(time.time() - t0, 1)
    fails = []
    try:
        j = json.loads(out[out.index("{"):out.rindex("}") + 1])
        fails = j.get("FAIL", [])
    except Exception:
        if code != 0:
            fails = [out.strip().splitlines()[-1][:160] if out.strip() else "no output"]
    return {"name": name, "exit": code, "seconds": dt, "fails": fails}


rows = []

# ── offline ────────────────────────────────────────────────────────────────
rows.append(run("selftest", [PY, "app.py", "--selftest"]))
rows.append(run("voice auto-send", [PY, "tools_dev/verify_voice_autosend.py"]))
_caps_home = tempfile.mkdtemp(prefix="jd2_caps_all_")
_env = dict(os.environ, JDIVE2_HOME=_caps_home)
_c = subprocess.run([PY, "tools_dev/verify_caps.py"], cwd=ROOT, capture_output=True, text=True,
                    env=_env, timeout=300)
_cf = []
try:
    _cf = json.loads(_c.stdout[_c.stdout.index("{"):_c.stdout.rindex("}") + 1]).get("FAIL", [])
except Exception:
    if _c.returncode:
        _cf = ["caps check failed"]
rows.append({"name": "capabilities", "exit": _c.returncode, "seconds": 0, "fails": _cf})
shutil.rmtree(_caps_home, ignore_errors=True)

# ── a server of our own ────────────────────────────────────────────────────
port = free_port()
home = tempfile.mkdtemp(prefix="jd2_verify_all_")
srv = subprocess.Popen([PY, "app.py", "--port", str(port), "--no-native",
                        "--no-browser", "--no-shortcut"],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, JDIVE2_HOME=home))
URL = "http://127.0.0.1:%d" % port
try:
    if not wait_up(URL + "/"):
        print("server did not start on", URL)
        sys.exit(2)
    for name, script in (("ui", "verify_ui.py"), ("features (md/charts)", "verify_features.py"),
                         ("labels", "verify_labels.py"),
                         ("reply layout", "verify_reply_layout.py"),
                         ("notch", "verify_notch.py"),
                         ("themes", "verify_themes.py")):
        rows.append(run(name, [PY, "tools_dev/" + script, URL]))
    rows.append(run("old design vs v1", [PY, "tools_dev/verify_old_design.py", V1, URL]))
finally:
    srv.terminate()
    try:
        srv.wait(timeout=8)
    except Exception:
        srv.kill()
    shutil.rmtree(home, ignore_errors=True)

# ── table ──────────────────────────────────────────────────────────────────
print("\nJdive v2.1 — full check")
print("=" * 74)
bad = 0
for r in rows:
    ok = r["exit"] == 0 and not r["fails"]
    bad += 0 if ok else 1
    print("  %-22s %-6s %6.1fs %s" % (r["name"], "PASS" if ok else "FAIL", r["seconds"],
                                      "" if ok else r["fails"][:2]))
print("=" * 74)
print("  %d/%d green" % (len(rows) - bad, len(rows)))
sys.exit(1 if bad else 0)

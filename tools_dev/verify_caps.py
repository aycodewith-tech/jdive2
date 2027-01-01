"""Capability-model checks (run inside the Jdive v2 tree with a sandbox home)."""
import json
import os
import sys

HOME = os.environ.get("JDIVE2_HOME", "/tmp/jd2_test1")
os.environ["JDIVE2_HOME"] = HOME
sys.path.insert(0, os.getcwd())

from j4 import security as S
from core import capabilities as C

out, fail = {}, []


def g(tool, args):
    return S.gate_tool(tool, args)


# 1. a write inside a work folder is allowed
r = g("write_file", {"path": os.path.expanduser("~/Documents/notes.txt"),
                     "content": "x"})
out["write_in_documents"] = r
if not r.get("ok"): fail.append("write inside ~/Documents refused: %s" % r)

# 2. a write outside every work folder is refused by the capability layer
r = g("write_file", {"path": "/etc/hosts", "content": "x"})
out["write_etc_hosts"] = r
if r.get("ok"): fail.append("/etc/hosts write was allowed")

r = g("write_file", {"path": os.path.expanduser("~/Library/Preferences/x.plist"),
                     "content": "x"})
out["write_library"] = r
if r.get("ok"): fail.append("write into ~/Library was allowed (outside work roots)")

# 3. reading inside home is fine, reading outside is refused
out["read_home"] = g("read_file", {"path": os.path.expanduser("~/Documents/notes.txt")})
out["read_outside"] = g("read_file", {"path": "/etc/master.passwd"})
if not out["read_home"].get("ok"): fail.append("read of a home file refused")
if out["read_outside"].get("ok"): fail.append("read outside home was allowed")

# 4. shell: harmless allowed, destructive asks
out["shell_ls"] = g("shell", {"command": "ls -la ~/Desktop"})
out["shell_rm"] = g("shell", {"command": "rm -rf ~/Downloads/old"})
out["shell_redirect"] = g("shell", {"command": "echo hi > /usr/local/bin/x"})
if not out["shell_ls"].get("ok"): fail.append("plain `ls` refused: %s" % out["shell_ls"])
if out["shell_rm"].get("ok"): fail.append("`rm -rf` did not ask")
if out["shell_redirect"].get("ok"): fail.append("redirect outside work folders did not ask")

# 5. messaging / install / financial / secrets ask by default
for tool, args in (("send_sms", {"number": "1", "message": "x"}),
                   ("send_email", {"to": "a@b.c", "subject": "s", "body": "b"}),
                   ("install_app", {"path": "/tmp/x.pkg"}),
                   ("clear_app_data", {"package": "Notes"})):
    r = g(tool, args)
    out["ask_" + tool] = r
    if r.get("ok"): fail.append("%s was allowed without approval" % tool)

# 6. launching a normal app is allowed, a blocked one is refused
out["launch_ok"] = g("launch_app", {"package": "Spotify"})
out["launch_blocked"] = g("launch_app", {"package": "Terminal"})
if not out["launch_ok"].get("ok"): fail.append("launching Spotify refused: %s" % out["launch_ok"])
if out["launch_blocked"].get("ok"): fail.append("Terminal was allowed")

# 7. flipping a grant takes effect immediately (deny beats everything)
C.set_grant("fs.write", "deny")
r = g("write_file", {"path": os.path.expanduser("~/Documents/x.txt"), "content": "x"})
out["after_deny"] = r
if r.get("ok"): fail.append("fs.write deny did not take effect")
C.set_grant("fs.write", "allow")

# 8. work roots are configurable
C.set_roots(["~/Documents", "/tmp/jd2-work"])
os.makedirs("/tmp/jd2-work", exist_ok=True)
r = g("write_file", {"path": "/tmp/jd2-work/a.txt", "content": "x"})
out["custom_root"] = r
if not r.get("ok"): fail.append("a configured work root was refused: %s" % r)
C.set_roots(["~/Documents", "~/Desktop", "~/Downloads"])

# 9. permissive mode restores v1 behaviour for `allow`-able things
C.set_mode("permissive")
r = g("write_file", {"path": os.path.expanduser("~/Library/Preferences/x.plist"), "content": "x"})
out["permissive"] = r
C.set_mode("least-privilege")

# 10. the audit log records capability decisions
try:
    tail = S.audit_tail(80)
    kinds = {e.get("action") for e in tail}
    out["audit_actions"] = sorted(k for k in kinds if k and "capabilit" in k)
    if not out["audit_actions"]:
        fail.append("no capability entries in the audit log")
except Exception as e:
    fail.append("audit tail failed: %s" % e)

# 11. the grants file is where we say it is
p = os.path.join(C.data_home(), "capabilities.json")
out["grants_file"] = {"path": p, "exists": os.path.exists(p)}
if not os.path.exists(p): fail.append("capabilities.json was not written")

out["summary"] = C.summary()["counts"]
out["FAIL"] = fail
print(json.dumps(out, indent=1, default=str)[:4000])
sys.exit(1 if fail else 0)

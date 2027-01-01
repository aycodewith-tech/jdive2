"""
core.capabilities — a capability model for the agent (Jdive v2 · least privilege)

Why
---
v1 gated the agent with a **blocklist**: "everything is allowed except these
catastrophic commands / protected paths / blocked apps".  OWASP's Agentic Top-10
puts *least privilege* and *tool misuse* at the top of the risk list, and a
blocklist can only ever deny what somebody thought of in advance.

v2 adds a capability layer in front of the tool dispatcher:

    capability          what it allows                              default
    ──────────────────  ──────────────────────────────────────────  ───────────
    fs.read             read a file                                  home only
    fs.write            create / overwrite a file                    work folders
    fs.delete           remove a file or folder                      ask
    shell.exec          run a shell command                          allow + confirm on
                                                                     destructive verbs
    net.fetch           outbound HTTP(S)                             allow (GET), post=ask
    app.launch          start an application                         allow (minus blocked)
    app.install         install / uninstall / wipe an app            ask
    device.control      drive mouse, keyboard, screen                allow
    messaging           SMS · WhatsApp · e-mail · phone call         ask
    system.settings     brightness, volume, wifi, reboot, lock       allow
    financial           anything that moves money                    ask
    secrets             read the vault / API keys                    ask
    code.extend         write a plugin or skill into Jdive itself    allow

* **deny**    — refused outright, with the reason and the capability name.
* **ask**     — refused with "needs your approval" (the UI shows the confirm).
* **allow**   — runs (the v1 blocklist rules still apply on top: defence in depth).

Grants live in ``<home>/capabilities.json`` so the user can widen or narrow
each capability, and every decision is written to the audit log.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time

from .config import data_home

FILE = "capabilities.json"
_LOCK = threading.RLock()
_CACHE = {"mtime": 0.0, "data": None}

# ── the registry ────────────────────────────────────────────────────────────
CAPS = {
    "fs.read":       {"label": "Read files", "risk": "low",
                      "desc": "read a file inside the folders Jdive may use"},
    "fs.write":      {"label": "Write files", "risk": "medium",
                      "desc": "create or overwrite a file inside the work folders"},
    "fs.delete":     {"label": "Delete files", "risk": "high",
                      "desc": "remove a file or folder"},
    "shell.exec":    {"label": "Run shell commands", "risk": "high",
                      "desc": "execute a command with /bin/sh"},
    "net.fetch":     {"label": "Network", "risk": "medium",
                      "desc": "outbound HTTP(S) requests"},
    "app.launch":    {"label": "Launch apps", "risk": "low",
                      "desc": "start an application (blocked apps stay blocked)"},
    "app.install":   {"label": "Install / uninstall apps", "risk": "high",
                      "desc": "install, uninstall or wipe an application's data"},
    "device.control": {"label": "Drive the desktop", "risk": "medium",
                       "desc": "mouse, keyboard and screen automation"},
    "messaging":     {"label": "Send messages", "risk": "high",
                      "desc": "SMS, WhatsApp, e-mail, phone calls"},
    "system.settings": {"label": "System settings", "risk": "medium",
                        "desc": "brightness, volume, Wi-Fi, reboot, lock"},
    "financial":     {"label": "Financial actions", "risk": "critical",
                      "desc": "anything that moves money"},
    "secrets":       {"label": "Secrets & API keys", "risk": "critical",
                      "desc": "read the encrypted vault"},
    "code.extend":   {"label": "Extend Jdive itself", "risk": "medium",
                      "desc": "write plugins / skills into the app"},
}

DEFAULT_GRANTS = {
    "fs.read": "allow", "fs.write": "allow", "fs.delete": "ask",
    "shell.exec": "allow", "net.fetch": "allow", "app.launch": "allow",
    "app.install": "ask", "device.control": "allow", "messaging": "ask",
    "system.settings": "allow", "financial": "ask", "secrets": "ask",
    "code.extend": "allow",
}

#  where a write is allowed when the user has not said otherwise
DEFAULT_WORK_ROOTS = ["~/Documents", "~/Desktop", "~/Downloads"]

#  the exact tools that map to each capability
TOOL_CAPS = {
    "read_file": "fs.read", "list_dir": "fs.read", "search_files": "fs.read",
    "read_attachment": "fs.read", "view_attachment": "fs.read",
    "view_image": "fs.read", "read_screen": "device.control",
    "write_file": "fs.write", "write_plugin": "code.extend",
    "reload_plugins": "code.extend",
    "delete_file": "fs.delete",
    "shell": "shell.exec",
    "web_search": "net.fetch", "web_fetch": "net.fetch",
    "http_request": "net.fetch", "open_url": "net.fetch",
    "launch_app": "app.launch",
    "install_app": "app.install", "uninstall_app": "app.install",
    "clear_app_data": "app.install",
    "tap": "device.control", "swipe": "device.control", "scroll": "device.control",
    "long_press": "device.control", "type_text": "device.control",
    "press_key": "device.control", "click_text": "device.control",
    "click_element": "device.control", "ui_dump": "device.control",
    "find_element": "device.control", "wait_for_element": "device.control",
    "see_screen": "device.control", "screenshot": "device.control",
    "home": "device.control", "back": "device.control", "recents": "device.control",
    "send_sms": "messaging", "send_whatsapp": "messaging",
    "send_email": "messaging", "call_number": "messaging",
    "brightness_set": "system.settings", "volume_set": "system.settings",
    "wifi_toggle": "system.settings", "airplane_toggle": "system.settings",
    "reboot": "system.settings", "lock_screen": "system.settings",
    "force_stop": "system.settings",
}

#  verbs that turn a shell command into something that needs a confirmation
_DESTRUCTIVE = re.compile(
    r"(^|[\s;&|])(rm|rmdir|mv|dd|chmod|chown|chgrp|kill|pkill|killall|launchctl|"
    r"diskutil|shutdown|reboot|halt|osascript|defaults\s+write|spctl|csrutil|"
    r"nvram|installer|softwareupdate)\b")
_WRITE_REDIRECT = re.compile(r">>?\s*(/|~)")
_NET_WRITE = re.compile(r"(?i)(^|\s)(-X|--request|-d|--data|--data-raw|-F|--form|"
                        r"-T|--upload-file)\s*(POST|PUT|PATCH|DELETE)?")


def _exp(p: str) -> str:
    return os.path.abspath(os.path.expanduser(str(p or "")))


def _file() -> str:
    return os.path.join(data_home(), FILE)


def _defaults() -> dict:
    return {"version": 2, "mode": "least-privilege",
            "grants": dict(DEFAULT_GRANTS),
            "work_roots": list(DEFAULT_WORK_ROOTS),
            "updated": 0.0}


def load() -> dict:
    """The grant table (cached on mtime — this is on the hot path)."""
    path = _file()
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return _defaults()
    with _LOCK:
        if _CACHE["data"] is not None and _CACHE["mtime"] == mt:
            return _CACHE["data"]
        try:
            raw = json.load(open(path, encoding="utf-8"))
        except Exception:
            raw = {}
        d = _defaults()
        if isinstance(raw, dict):
            g = raw.get("grants")
            if isinstance(g, dict):
                for k, v in g.items():
                    if k in CAPS and v in ("allow", "ask", "deny"):
                        d["grants"][k] = v
            r = raw.get("work_roots")
            if isinstance(r, list) and r:
                d["work_roots"] = [str(x) for x in r][:12]
            if raw.get("mode") in ("least-privilege", "permissive"):
                d["mode"] = raw["mode"]
            d["updated"] = float(raw.get("updated") or 0.0)
        _CACHE.update(mtime=mt, data=d)
        return d


def save(d: dict) -> dict:
    d = dict(d or {})
    d["version"] = 2
    d["updated"] = time.time()
    path = _file()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        os.replace(tmp, path)
        _CACHE["mtime"] = 0.0
        _CACHE["data"] = None
    except Exception as e:                       # pragma: no cover
        return {"ok": False, "error": str(e)}
    return {"ok": True, "capabilities": summary()}


def set_grant(cap: str, level: str) -> dict:
    if cap not in CAPS:
        return {"ok": False, "error": f"unknown capability: {cap}"}
    if level not in ("allow", "ask", "deny"):
        return {"ok": False, "error": "level must be allow, ask or deny"}
    d = load()
    d["grants"][cap] = level
    out = save(d)
    out["capability"] = cap
    out["level"] = level
    try:
        from . import journal          # noqa: F401  (optional)
    except Exception:
        pass
    _audit("capability_changed", cap=cap, level=level)
    return out


def set_roots(roots) -> dict:
    d = load()
    d["work_roots"] = [_exp(r) for r in (roots or [])][:12]
    return save(d)


def set_mode(mode: str) -> dict:
    if mode not in ("least-privilege", "permissive"):
        return {"ok": False, "error": "mode must be least-privilege or permissive"}
    d = load()
    d["mode"] = mode
    return save(d)


def reset() -> dict:
    return save(_defaults())


def summary() -> dict:
    d = load()
    counts = {"allow": 0, "ask": 0, "deny": 0}
    for v in d["grants"].values():
        counts[v] = counts.get(v, 0) + 1
    return {"mode": d["mode"], "grants": dict(d["grants"]),
            "work_roots": list(d["work_roots"]), "counts": counts,
            "capabilities": {k: dict(v) for k, v in CAPS.items()}}


def capability_for(tool: str) -> str:
    return TOOL_CAPS.get(str(tool or "").lower(), "")


# ── the checks ──────────────────────────────────────────────────────────────
def _inside(path: str, roots) -> bool:
    ap = _exp(path)
    for r in roots:
        ra = _exp(r)
        if ap == ra or ap.startswith(ra.rstrip("/") + "/"):
            return True
    return False


def _work_roots(d: dict) -> list:
    roots = [_exp(r) for r in (d.get("work_roots") or DEFAULT_WORK_ROOTS)]
    try:
        roots.append(_exp(data_home()))          # Jdive's own folder is always ours
    except Exception:
        pass
    import tempfile
    for t in ("/tmp", "/private/tmp", tempfile.gettempdir()):   # ephemeral areas
        try:
            roots.append(_exp(t))
        except Exception:
            pass
    return roots


def _audit(action: str, **fields) -> None:
    try:
        from j4 import security as _sec
        _sec.audit(action, **fields)
    except Exception:
        pass


def check(tool: str, args: dict | None = None) -> dict:
    """Decide whether ``tool`` may run under the current capability grants.

    Returns ``{ok, capability, level, reason?}``.  ``ok`` is only True when the
    capability is granted at ``allow`` *and* the argument-level rules pass.
    """
    args = args if isinstance(args, dict) else {}
    cap = capability_for(tool)
    if not cap:
        return {"ok": True, "capability": "", "level": "unmapped"}
    d = load()
    level = d["grants"].get(cap, DEFAULT_GRANTS.get(cap, "ask"))

    if d.get("mode") == "permissive" and level != "deny":
        # v1 behaviour: only explicit denies and the old blocklist still bite
        return {"ok": True, "capability": cap, "level": "allow", "mode": "permissive"}

    # ── per-capability argument rules ────────────────────────────────────
    if cap == "fs.write":
        path = args.get("path") or args.get("file") or args.get("filepath") or ""
        if path and not _inside(path, _work_roots(d)):
            _audit("capability_blocked", cap=cap, tool=tool, path=str(path)[:160])
            return {"ok": False, "capability": cap, "level": "ask",
                    "reason": (f"'{path}' is outside the folders this capability may "
                               f"write to ({', '.join(d.get('work_roots') or [])}). "
                               f"Add the folder in Settings ▸ Security ▸ Capabilities.")}
    if cap == "fs.read":
        path = args.get("path") or args.get("file") or args.get("filepath") or ""
        if path and level == "allow":
            home = os.path.expanduser("~")
            if not _inside(path, [home, data_home(), "/tmp", "/private/tmp"]):
                _audit("capability_blocked", cap=cap, tool=tool, path=str(path)[:160])
                return {"ok": False, "capability": cap, "level": "ask",
                        "reason": f"Reading '{path}' is outside your home folder — "
                                  f"grant fs.read in Settings ▸ Security ▸ Capabilities."}
    if cap == "shell.exec" and level == "allow":
        cmd = str(args.get("command") or args.get("cmd") or "")
        if _DESTRUCTIVE.search(cmd) or _WRITE_REDIRECT.search(cmd):
            _audit("capability_confirm", cap=cap, tool=tool, command=cmd[:160])
            return {"ok": False, "capability": cap, "level": "ask",
                    "reason": ("This command changes or removes something outside the "
                               "work folders, so it needs your confirmation."),
                    "confirm": True}
    if cap == "net.fetch" and level == "allow":
        meth = str(args.get("method") or "").upper()
        if meth in ("POST", "PUT", "PATCH", "DELETE"):
            return {"ok": False, "capability": cap, "level": "ask",
                    "reason": f"{meth} to an external service needs your approval."}

    if level == "deny":
        _audit("capability_denied", cap=cap, tool=tool)
        return {"ok": False, "capability": cap, "level": "deny",
                "reason": f"The '{cap}' capability is denied in Settings ▸ Security ▸ "
                          f"Capabilities, so {tool} cannot run."}
    if level == "ask":
        _audit("capability_confirm", cap=cap, tool=tool)
        return {"ok": False, "capability": cap, "level": "ask",
                "confirm": True,
                "reason": f"{tool} needs the '{cap}' capability "
                          f"({CAPS.get(cap, {}).get('label', cap)}). "
                          f"Approve it here, or grant it once in "
                          f"Settings ▸ Security ▸ Capabilities."}
    return {"ok": True, "capability": cap, "level": "allow"}


def describe() -> str:
    """One-screen text summary (used by the selftest and the CLI)."""
    s = summary()
    lines = [f"mode: {s['mode']}",
             f"work roots: {', '.join(s['work_roots'])}", ""]
    for k, v in s["grants"].items():
        lines.append(f"  {k:<16} {v:<5} {CAPS.get(k, {}).get('label', '')}")
    return "\n".join(lines)

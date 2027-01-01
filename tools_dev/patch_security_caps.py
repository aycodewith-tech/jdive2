"""Wire the capability gate into gate_tool + add the capability routes."""
sec = open('j4/security.py', encoding='utf-8').read()

if 'core import capabilities' not in sec:
    old = """    try:
        g = _panic_gate()
        if not g["ok"]:
            audit("tool_blocked", ok=False, tool=name, why="emergency stop")
            return g
        args = args if isinstance(args, dict) else {}"""
    new = """    try:
        g = _panic_gate()
        if not g["ok"]:
            audit("tool_blocked", ok=False, tool=name, why="emergency stop")
            return g
        args = args if isinstance(args, dict) else {}
        # -- v2 capability model: least privilege, checked before the blocklist.
        #    allow -> the old blocklist rules still run (defence in depth)
        #    ask   -> refused with a reason the UI can turn into a confirmation
        #    deny  -> refused outright
        try:
            from core import capabilities as _caps
            _cap = _caps.check(name, args)
            if not _cap.get("ok", True):
                return {"ok": False, "reason": _cap.get("reason") or
                        "Blocked by the capability policy.",
                        "capability": _cap.get("capability"),
                        "needs": _cap.get("level")}
        except Exception as _ce:
            logging.debug("capability gate: %s", _ce)"""
    assert old in sec
    sec = sec.replace(old, new, 1)

if 'security/capabilities' not in sec:
    old = '''GET = {
    "security": get_policy_route,'''
    new = '''def get_capabilities(qs=None):
    """The capability table + what is granted (Jdive v2, least privilege)."""
    from core import capabilities as _caps
    return {"ok": True, **_caps.summary()}


def post_capability(b):
    from core import capabilities as _caps
    b = b or {}
    if "cap" in b:
        out = _caps.set_grant(str(b.get("cap")), str(b.get("level") or "ask"))
    elif "roots" in b:
        out = _caps.set_roots(b.get("roots") or [])
    elif "mode" in b:
        out = _caps.set_mode(str(b.get("mode")))
    elif b.get("reset"):
        out = _caps.reset()
    else:
        out = {"ok": False, "error": "send {cap, level} | {roots} | {mode} | {reset}"}
    if out.get("ok"):
        audit("capabilities_saved", **{k: v for k, v in b.items() if k != "value"})
    return out


GET = {
    "security": get_policy_route,
    "security/capabilities": get_capabilities,'''
    assert old in sec
    sec = sec.replace(old, new, 1)

if 'security/capability"' not in sec:
    old = '''    "security/policy": post_policy_set,'''
    new = '''    "security/policy": post_policy_set,
    "security/capability": post_capability,'''
    assert old in sec
    sec = sec.replace(old, new, 1)

with open('j4/security.py', 'w', encoding='utf-8') as fh:
    fh.write(sec)
print("written bytes:", len(sec), "| has cap route:", 'security/capabilities' in sec)

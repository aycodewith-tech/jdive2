"""
core.config — one place for the things that used to be hardcoded.

What it decides
---------------
* **data home**  — ``~/.jdive2`` by default.  Jdive v2 is a *fresh* app: it
  never reads, copies or migrates the v1 data folder (``~/.jmak5``).  Override
  with ``JDIVE2_HOME`` (tests, second install, portable USB install).
* **port**       — ``8792`` by default (v1 owns 8791, so both can run side by
  side).  Override with ``--port N`` or the ``JDIVE_PORT`` environment
  variable.  ``0`` asks the OS for any free port.
* **brand**      — name / version / tagline / edition strings, printed by the
  CLI, the window title, the notch and ``/api/status``.

Environment variables (checked in this order, first hit wins)
-------------------------------------------------------------
``JDIVE2_HOME`` → ``JDIVE_HOME`` → ``JMAK5_HOME`` → ``JMAK_HOME`` → ``~/.jdive2``

``JDIVE_PORT`` → ``JDIVE2_PORT`` → 8792
"""
from __future__ import annotations

import os

# ── brand ───────────────────────────────────────────────────────────────────
BRAND = "Jdive"
VERSION = "2.0.0 (macOS)"
EDITION = "v2"
TAGLINE = "AI Agent Automation Harness"

# ── data home ───────────────────────────────────────────────────────────────
DEFAULT_HOME = "~/.jdive2"
_HOME_ENVS = ("JDIVE2_HOME", "JDIVE_HOME", "JMAK5_HOME", "JMAK_HOME")

# ── port ────────────────────────────────────────────────────────────────────
DEFAULT_PORT = 8792          # v1 listens on 8791 — the two can run together
_PORT_ENVS = ("JDIVE_PORT", "JDIVE2_PORT")


def _expand(p: str) -> str:
    return os.path.abspath(os.path.expanduser(str(p or "")).strip() or DEFAULT_HOME)


def data_home() -> str:
    """Absolute path of the v2 data folder.  Never returns an empty string."""
    for key in _HOME_ENVS:
        v = (os.environ.get(key) or "").strip()
        if v:
            return _expand(v)
    return _expand(DEFAULT_HOME)


def port_from_env() -> int | None:
    """The port requested through the environment, or None."""
    for key in _PORT_ENVS:
        v = (os.environ.get(key) or "").strip()
        if not v:
            continue
        try:
            n = int(v)
        except ValueError:
            continue
        if 0 <= n <= 65535:
            return n
    return None


def port_default() -> int:
    """The port used when neither ``--port`` nor the environment says."""
    e = port_from_env()
    return DEFAULT_PORT if e is None else e


def env_flag(name: str, default: bool = False) -> bool:
    v = (os.environ.get(name) or "").strip().lower()
    if not v:
        return default
    return v not in ("0", "false", "no", "off", "")


def describe() -> dict:
    """Small dict used by ``/api/status``, the CLI banner and the notch."""
    return {
        "brand": BRAND, "version": VERSION, "edition": EDITION,
        "tagline": TAGLINE, "home": data_home(),
        "port": port_default(),
        "env": {k: os.environ.get(k) for k in _HOME_ENVS + _PORT_ENVS
                if os.environ.get(k)},
    }

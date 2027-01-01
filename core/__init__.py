"""Jdive v2 — core package: configuration, paths and capabilities.

Everything that used to be a hardcoded literal (the data folder, the port, the
brand strings) lives in :mod:`core.config`.  Nothing in this package imports
the rest of the app, so it is safe to import from anywhere — including the
first line of ``tools.py``.
"""
from .config import (            # noqa: F401
    BRAND, VERSION, TAGLINE, EDITION,
    data_home, port_default, port_from_env,
    env_flag, describe,
)

__all__ = ["BRAND", "VERSION", "TAGLINE", "EDITION", "data_home",
           "port_default", "port_from_env", "env_flag", "describe"]

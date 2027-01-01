"""
ptt — compatibility shim (Jdive v2)
=====================================
The real module now lives at :mod:`platforms.macos.ptt`.  Importing ``ptt`` returns that
very same module object (the ``sys.modules`` replacement idiom), so every
existing ``import ptt``, ``from ptt import *`` and private-name access
keeps working unchanged.
"""
import sys as _sys
from platforms.macos.ptt import *          # noqa: F401,F403  (keep linters quiet)
import importlib as _importlib

_impl = _importlib.import_module("platforms.macos.ptt")
_sys.modules[__name__] = _impl

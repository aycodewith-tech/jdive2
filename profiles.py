"""
profiles — compatibility shim (Jdive v2)
=====================================
The real module now lives at :mod:`core.profiles`.  Importing ``profiles`` returns that
very same module object (the ``sys.modules`` replacement idiom), so every
existing ``import profiles``, ``from profiles import *`` and private-name access
keeps working unchanged.
"""
import sys as _sys
from core.profiles import *          # noqa: F401,F403  (keep linters quiet)
import importlib as _importlib

_impl = _importlib.import_module("core.profiles")
_sys.modules[__name__] = _impl

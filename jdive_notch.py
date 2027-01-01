"""
jdive_notch — compatibility shim (Jdive v2)
=====================================
The real module now lives at :mod:`platforms.macos.notch`.  Importing ``jdive_notch`` returns that
very same module object (the ``sys.modules`` replacement idiom), so every
existing ``import jdive_notch``, ``from jdive_notch import *`` and private-name access
keeps working unchanged.
"""
import sys as _sys
from platforms.macos.notch import *          # noqa: F401,F403  (keep linters quiet)
import importlib as _importlib

_impl = _importlib.import_module("platforms.macos.notch")
_sys.modules[__name__] = _impl

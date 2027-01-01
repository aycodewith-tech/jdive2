"""platforms.macos — the macOS-only surfaces of Jdive v2.

* ``notch.py``   — the always-on-top pill/panel window at the top of the screen
* ``ptt.py``     — hold-to-talk: global key capture + Apple Speech transcription

Both are optional: ``app.py`` falls back to a plain window if the notch cannot
be created, and push-to-talk reports "unavailable" instead of failing.
"""
__all__ = ["notch", "ptt"]

"""platforms — native, OS-specific surfaces (Jdive v2).

Only ``platforms.macos`` exists today (notch window, push-to-talk).  The core
(``app.py`` · ``agent/`` · ``tools.py`` · ``core/``) never imports a platform
module unconditionally, so the agent loop stays portable.  (Note: the package
is called ``platforms`` — ``platform`` would shadow Python's stdlib module.)
"""

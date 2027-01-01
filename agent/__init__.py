"""
agent — the agent loop (Jdive v2)
=================================
``agent.loop`` is the old ``brain.py``: model calls, the tool loop, planning,
context and the system prompt.  It is kept separate from the HTTP server
(``app.py``), the tool registry (``tools.py``) and the macOS surfaces
(``platforms/macos/``) so the loop can be imported and tested on its own.

    from agent import AgentManager, EventBus, TaskPlan
    from agent.loop import build_system_prompt
"""
from .loop import *          # noqa: F401,F403
from . import loop           # noqa: F401

__all__ = ["loop", "AgentManager", "EventBus", "TaskPlan"]

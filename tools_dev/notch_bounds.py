"""Print the on-screen bounds of the Jdive notch window (Quartz window list).

    python3 tools_dev/notch_bounds.py
"""
import sys
import Quartz

want = [w.strip().lower() for w in sys.argv[1:]] or ["jdive", "python"]
for w in Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID):
    owner = (w.get("kCGWindowOwnerName") or "")
    name = (w.get("kCGWindowName") or "")
    if not any(k in owner.lower() or k in name.lower() for k in want):
        continue
    b = w.get("kCGWindowBounds") or {}
    print("%-12s layer=%-4s x=%-6.0f y=%-6.0f w=%-6.0f h=%-6.0f  %s"
          % (owner[:12], w.get("kCGWindowLayer"), b.get("X", 0), b.get("Y", 0),
             b.get("Width", 0), b.get("Height", 0), name[:40]))

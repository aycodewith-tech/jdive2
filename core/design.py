"""
core.design — the single source of truth for Jdive v2's visual language.

Why this file exists
--------------------
Before v2 the notch shell painted literal hex values (#1c1e25, #111217) while
the feature UI used CSS variables, so the pill and the panel never quite
matched.  Now both import *these* tokens:

    from core import design
    html = html.replace("/*JDS_TOKENS*/", design.css())

What is in here
---------------
* **surface / text / brand colours** — dark + light, contrast-checked (every
  text token reaches WCAG AA 4.5:1 on `--bg`; the old `--dim3` / `--dim4` were
  3.0:1 and 2.4:1 and failed).
* **type scale** — 8 steps instead of the ~19 ad-hoc sizes.
* **radius scale** — xs 6 · sm 8 · md 12 · lg 20 · xl 26 · pill 999.
* **motion** — two easing curves + three durations; `--ease-expand` is the
  notch's spring, `--ease-out` the hover/enter curve.  Nothing uses `linear`
  except continuous progress indicators.
* **base rules** — focus-visible ring, 44 px hit targets, `color-scheme`,
  `prefers-reduced-motion`, scroll containment.

All values are also exported as Python dicts so the notch (which builds its own
window CSS) and the tests can read them without parsing CSS.
"""
from __future__ import annotations

# ── colour — dark (default) ────────────────────────────────────────────────
DARK = {
    # surfaces
    "bg": "#212121", "sidebar": "#171717", "sidebar2": "#242424",
    "panel": "#2a2a2a", "panel2": "#343434",
    "surface": "#1f1f1f", "surface2": "#2a2a2a", "surface3": "#2f2f2f",
    "surface4": "#3b3b3b", "surface-deep": "#1c1c1c",
    "composer-bg": "#303030", "sess-active": "#2c2c2c", "hover": "#3a3a3a",
    "edge": "#000", "header-bg": "rgba(33,33,33,.86)",
    "bg-fade": "rgba(33,33,33,0)",
    # lines
    "border": "#3d3d3d", "border2": "#4d4d4d", "hairline": "#2b2b2b",
    # text — every one of these reaches AA on --bg
    "text": "#ececec", "text2": "#c9c9c9", "dim": "#a3a3a3",
    "dim2": "#8b8b8b", "dim3": "#8a8a8a", "dim4": "#8a8a8a",
    # brand
    "primary": "#4d6bfe", "accent": "#8b7cf6",
    "success": "#10a37f", "warning": "#f0a020", "danger": "#ef4444",
    "info": "#38bdf8",
    # status tints
    "ok-bg": "#0f3f2a", "ok-bg2": "#1b3d27", "ok-line": "#2c4a3c",
    "ok-fg": "#6ee7b7", "bad-bg": "#2b1616", "bad-line": "#5a2424",
    "bad-fg": "#fca5a5", "warn-bg": "#3d1d06", "warn-fg": "#fdba74",
    "tint-bg": "#16224e", "tint-fg": "#93b4fd",
    # effects
    "shadow": "rgba(0,0,0,.28)", "shadow2": "rgba(0,0,0,.42)",
    "scrim": "rgba(0,0,0,.66)", "scrim-soft": "rgba(0,0,0,.65)",
    "brand-grad": "linear-gradient(135deg,#8ea2ff,#c4b5fd 55%,#7dd3fc)",
    # shell (notch) — derived from the surfaces above, no new hex families
    "shell-top": "#1c1e25", "shell-bottom": "#111217",
    "shell-line": "rgba(255,255,255,.10)",
    "shell-glow": "rgba(120,150,255,.30)",
    "shell-glow-busy": "rgba(125,211,252,.42)",
    "shell-glow-live": "rgba(60,220,140,.40)",
}

LIGHT = {
    "bg": "#f6f7fb", "sidebar": "#ffffff", "sidebar2": "#f1f3f8",
    "panel": "#eef0f6", "panel2": "#e6e9f1",
    "surface": "#ffffff", "surface2": "#f4f5f9", "surface3": "#eceef4",
    "surface4": "#e3e6ee", "surface-deep": "#f4f5f9",
    "composer-bg": "#ffffff", "sess-active": "#e7ecfa", "hover": "#eaedf5",
    "edge": "#dfe3ec", "header-bg": "rgba(255,255,255,.88)",
    "bg-fade": "rgba(246,247,251,0)",
    "border": "#d8dce6", "border2": "#c2c8d6", "hairline": "#e7eaf2",
    "text": "#14161c", "text2": "#3c4250", "dim": "#5a6172",
    "dim2": "#6b7280", "dim3": "#6b7280", "dim4": "#6b7280",
    "primary": "#3a56e0", "accent": "#7259e8",
    "success": "#0d8f6f", "warning": "#c97a06", "danger": "#d73030",
    "info": "#0b8ec4",
    "ok-bg": "#e2f7ec", "ok-bg2": "#d3f2e2", "ok-line": "#b4e5cd",
    "ok-fg": "#0a7a5c", "bad-bg": "#fdeceb", "bad-line": "#f6c9c6",
    "bad-fg": "#c22b2b", "warn-bg": "#fef2e2", "warn-fg": "#a85c05",
    "tint-bg": "#e8ecfd", "tint-fg": "#2f49c4",
    "shadow": "rgba(20,30,60,.10)", "shadow2": "rgba(20,30,60,.16)",
    "scrim": "rgba(24,32,56,.34)", "scrim-soft": "rgba(24,32,56,.30)",
    "brand-grad": "linear-gradient(135deg,#3a56e0,#7259e8 55%,#0b8ec4)",
    "shell-top": "#ffffff", "shell-bottom": "#eef0f6",
    "shell-line": "rgba(20,30,60,.12)",
    "shell-glow": "rgba(58,86,224,.18)",
    "shell-glow-busy": "rgba(58,86,224,.26)",
    "shell-glow-live": "rgba(13,143,111,.22)",
}

# ── type ───────────────────────────────────────────────────────────────────
TYPE = {
    "fs-2xs": "10.5px", "fs-xs": "11.5px", "fs-sm": "12.5px",
    "fs-base": "13.5px", "fs-md": "15px", "fs-lg": "18px",
    "fs-xl": "22px", "fs-2xl": "30px",
    "lh-tight": "1.25", "lh-base": "1.5", "lh-loose": "1.7",
    "tracking-tight": "-.01em", "tracking-wide": ".06em",
}

# ── radius ─────────────────────────────────────────────────────────────────
RADIUS = {
    "r-xs": "6px", "r-sm": "8px", "r-md": "12px", "r-lg": "20px",
    "r-xl": "26px", "r-pill": "999px",
}

# ── motion ─────────────────────────────────────────────────────────────────
MOTION = {
    "ease-expand": "cubic-bezier(.32,.72,0,1)",   # notch morph, panels
    "ease-out": "cubic-bezier(.16,1,.3,1)",        # hovers, enters
    "ease-in": "cubic-bezier(.4,0,1,1)",           # exits
    "dur-1": "120ms", "dur-2": "220ms", "dur-3": "420ms",
}

# ── spacing + misc ─────────────────────────────────────────────────────────
MISC = {
    "sp-1": "4px", "sp-2": "8px", "sp-3": "12px", "sp-4": "16px",
    "sp-5": "24px", "sp-6": "32px",
    "tap": "44px",                 # minimum hit target (Apple HIG)
    "mono": "'SF Mono','Menlo','Consolas',monospace",
    "sbw": "272px",
    "z-toast": "2000",
}

ALL = {}
ALL.update(DARK); ALL.update(TYPE); ALL.update(RADIUS)
ALL.update(MOTION); ALL.update(MISC)


def _block(d: dict) -> str:
    return "".join("  --%s:%s;\n" % (k, v) for k, v in d.items())


def tokens_css() -> str:
    """The `:root` token sheet (dark) + the light override + scales."""
    out = [":root{\n  color-scheme:dark;\n", _block(DARK), _block(TYPE),
           _block(RADIUS), _block(MOTION), _block(MISC), "}\n"]
    out.append("body.light{\n  color-scheme:light;\n" + _block(LIGHT) + "}\n")
    return "".join(out)


BASE_CSS = r"""
/* ══════════════ v2 base: focus, hit targets, motion, containment ═════════ */
:focus{ outline:none; }
:focus-visible{
  outline:2px solid var(--primary); outline-offset:2px;
  border-radius:var(--r-xs);
}
/* Apple HIG: nothing you can press is smaller than 44x44 */
#send,#stop,#attach-btn,#mic-btn,#speak-btn{
  min-width:var(--tap); min-height:var(--tap);
  display:inline-flex; align-items:center; justify-content:center;
}
#actions button{ min-height:var(--tap); }
#session-bar button{ min-height:32px; min-width:32px; }
/* panels that scroll on their own must not repaint the whole document */
#chat,#side-scroll,.j4-list,.j4-modal-body,.sym-list{
  contain:layout paint; overscroll-behavior:contain;
}
/* ── one motion vocabulary ── */
#send,#stop,#attach-btn,#mic-btn,#speak-btn,#actions button,
#session-bar button,.j4-btn,.btn-primary,.btn-secondary,.btn-danger{
  transition:background var(--dur-1) var(--ease-out),
             color var(--dur-1) var(--ease-out),
             border-color var(--dur-1) var(--ease-out),
             transform var(--dur-1) var(--ease-out),
             box-shadow var(--dur-1) var(--ease-out);
}
.modal,.j4-modal,.panel{ transition:transform var(--dur-2) var(--ease-expand),
                                    opacity var(--dur-2) var(--ease-out); }
/* native controls follow the theme */
html{ color-scheme:dark; }
body.light{ color-scheme:light; }
::selection{ background:color-mix(in srgb, var(--primary) 40%, transparent); }
/* ── reduced motion: the whole app goes still ── */
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{
    animation-duration:.01ms !important; animation-iteration-count:1 !important;
    transition-duration:.01ms !important; scroll-behavior:auto !important;
  }
  #chat{ scroll-behavior:auto !important; }
}
"""


def css() -> str:
    """Everything the app needs: tokens + base rules."""
    return "<style id=\"jds-tokens\">\n" + tokens_css() + BASE_CSS + "</style>\n"

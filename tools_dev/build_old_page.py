#!/usr/bin/env python3
"""Rebuild Jdive v2's page on the ORIGINAL (v1) design, keeping the v2 features.

Input : ~/jdive/app.py   (v1 — the design the user wants back)
Output: /tmp/j2/newpage.txt  (the merged WEB_HTML block)

What is taken from v1  : every CSS rule, every element, every JS function,
                         the 24-grid stroke icon glyphs (ICON_PATHS).
What is added from v2  : markdown + single-bubble streaming, the local
                         chart/diagram renderer (no CDN), poll backoff,
                         the icon sprite (same glyphs, faster delivery),
                         the transparent glass theme, a11y rules.
Nothing from the v2 *design* (Prism 20-grid icons, token-ised type scale,
44px hit targets) is carried over.
"""
import os
import re

V1_PATH = os.path.expanduser("~/jdive/app.py")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/tmp/j2/newpage.txt"

v1 = open(V1_PATH, encoding="utf-8").read()
_s = v1.index("WEB_HTML = r'''")
_e = v1.index("</html>'''", _s) + len("</html>'''")
page = v1[_s:_e]

# ── 1 · <head> ─────────────────────────────────────────────────────────────
old = ('<meta name="viewport" content="width=device-width,initial-scale=1,'
       'viewport-fit=cover,user-scalable=no">')
assert old in page
page = page.replace(old, '<meta name="viewport" content="width=device-width,initial-scale=1,'
                         'viewport-fit=cover">\n<meta name="color-scheme" content="dark light">', 1)

for cdn in ('<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>\n',
            '<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>\n'):
    assert cdn in page, cdn
    page = page.replace(cdn, "", 1)

# ── 2 · CSS: the new themes + the v2 feature styles, appended ──────────────
NEW_CSS = r"""
/* ══════════════════════════════════════════════════════════════════════════
   Everything above this line is the ORIGINAL Jdive design, unchanged.
   Below: the feature styles (markdown, local charts, the glass theme) and the
   accessibility rules — none of them re-sizes or re-colours the old UI.
   ══════════════════════════════════════════════════════════════════════════ */
:root{ /* the feature panels (j4_ui.py) are written against these names */
  --fs-2xs:9px; --fs-xs:10.5px; --fs-sm:11.5px; --fs-base:13px;
  --fs-md:15px; --fs-lg:19px; --fs-xl:22px; --fs-2xl:30px;
  --r-xs:6px; --r-sm:8px; --r-md:12px; --r-lg:20px; --r-xl:26px; --r-pill:999px;
  --ease-expand:cubic-bezier(.32,.72,0,1); --ease-out:cubic-bezier(.16,1,.3,1);
  --dur-1:120ms; --dur-2:220ms; --dur-3:420ms;
  --sp-1:4px; --sp-2:8px; --sp-3:12px; --sp-4:16px; --sp-5:24px; --sp-6:32px;
  --tap:34px; --tracking-wide:.06em; }
:focus{ outline:none; }
:focus-visible{ outline:2px solid var(--primary); outline-offset:2px; border-radius:6px; }
#chat,#side-scroll,.j4-list,.j4-modal-body{ contain:layout paint; overscroll-behavior:contain; }
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{ animation-duration:.01ms !important; animation-iteration-count:1 !important;
    transition-duration:.01ms !important; scroll-behavior:auto !important; }
}

/* the two quiet greys of the old sheet sat at 3.0:1 / 2.4:1 — lifted to AA.
   Same hue, same place; only the footnote and the empty-chat line use them. */
:root{ --dim3:#8a8a8a; --dim4:#8a8a8a; }
body.light{ --dim3:#6b7280; --dim4:#6b7280; }

/* ── markdown inside a reply ─────────────────────────────────────────────── */
.msg.agent h2,.msg.agent h3,.msg.agent h4,.msg.agent h5{ margin:.7em 0 .35em; line-height:1.3;
  font-weight:700; color:var(--text); }
.msg.agent h2{ font-size:1.16em; } .msg.agent h3{ font-size:1.08em; }
.msg.agent h4,.msg.agent h5{ font-size:1em; }
.msg.agent p{ margin:.45em 0; }
.msg.agent p:first-child{ margin-top:0; } .msg.agent p:last-child{ margin-bottom:0; }
.msg.agent ul,.msg.agent ol{ margin:.35em 0 .7em; padding-left:1.25em; }
.msg.agent li{ margin:.2em 0; }
.msg.agent blockquote{ margin:.5em 0; padding:.15em 0 .15em .8em;
  border-left:2px solid var(--primary); color:var(--text2); }
.msg.agent hr{ border:none; border-top:1px solid var(--border); margin:.9em 0; }
.msg.agent a{ color:var(--tint-fg); text-decoration:underline; text-underline-offset:2px; }
.msg.agent strong{ color:var(--text); font-weight:700; }
.md-ic{ font-family:var(--mono); font-size:.92em; padding:1px 5px; border-radius:5px;
  background:var(--surface3); border:1px solid var(--border); color:var(--text2); }
.md-code{ position:relative; margin:.6em 0; padding:11px 13px; border-radius:12px;
  background:var(--surface-deep); border:1px solid var(--border); overflow-x:auto;
  font-family:var(--mono); font-size:11.5px; line-height:1.55; color:var(--text2); }
.md-code[data-lang]::before{ content:attr(data-lang); position:absolute; top:6px; right:10px;
  font-size:9px; letter-spacing:.06em; color:var(--dim2); text-transform:uppercase; }
.md-table{ border-collapse:collapse; margin:.6em 0; font-size:12.5px; width:100%; }
.md-table th,.md-table td{ border:1px solid var(--border); padding:5px 9px; text-align:left; }
.md-table th{ background:var(--surface3); font-weight:650; color:var(--text); }
#chat.streaming{ scroll-behavior:auto; }
.msg.agent.streaming{ animation:none; }
.msg.agent.streaming::after{ content:''; display:inline-block; width:7px; height:1.05em;
  margin-left:2px; vertical-align:-2px; background:var(--primary);
  animation:blink 1s ease-in-out infinite; border-radius:1px; }

/* ── local charts / diagrams (no CDN) ────────────────────────────────────── */
.viz-box{ width:100%; }
.viz-svg{ display:block; width:100%; height:auto; }
.viz-grid{ stroke:var(--border); stroke-width:1; stroke-dasharray:2 4; opacity:.55 }
.viz-axis{ stroke:var(--border2); stroke-width:1 }
.viz-tick{ fill:var(--dim2); font-size:10.5px; font-family:inherit }
.viz-slice{ fill:#fff; font-size:11px; font-weight:700; font-family:inherit }
.viz-line{ fill:none; stroke-width:2.2; stroke-linecap:round; stroke-linejoin:round }
.viz-legend{ display:flex; flex-wrap:wrap; gap:12px; padding:8px 2px 0; font-size:10.5px;
  color:var(--dim2) }
.viz-legend span{ display:inline-flex; align-items:center; gap:6px }
.viz-legend i{ width:9px; height:9px; border-radius:2px; display:inline-block }
.viz-empty,.viz-note{ color:var(--dim2); font-size:10.5px; margin:6px 0 0 }
.dg-edge{ fill:none; stroke:var(--dim2); stroke-width:1.4 }
.dg-node{ fill:var(--surface3); stroke:var(--border2); stroke-width:1.2 }
.dg-label{ fill:var(--text); font-size:11.5px; font-family:inherit }
.dg-src{ margin:0; padding:10px 12px; background:var(--surface2); border:1px solid var(--border);
  border-radius:8px; color:var(--text2); font-family:var(--mono);
  font-size:10.5px; white-space:pre-wrap; overflow-x:auto }
.viz-frame{ width:100%; height:420px; border:1px solid var(--border);
  border-radius:8px; background:var(--surface) }

/* ── toast with a stroke icon ────────────────────────────────────────────── */
#toast{ display:flex; align-items:center; gap:8px; }
#toast svg{ flex:0 0 15px; }
#toast.t-ok svg{ color:var(--success); } #toast.t-err svg{ color:var(--danger); }
#toast.t-mic svg{ color:var(--info); }

/* ══════════════════ TRANSPARENT GLASS THEME ══════════════════
   The sheet goes see-through; the things you have to read — chat bubbles,
   buttons, the composer, cards, dialogs — keep a surface of their own so
   nothing turns invisible. */
html.glass{ background:transparent; }
/* a browser tab has no desktop behind the page, so the glass gets a desk of
   its own to sit on — the native window stays fully see-through */
html.glass.glass-desk{ background:radial-gradient(1200px 700px at 18% -10%,#1b2231 0%,#0b0d12 62%); }
body.glass{
  --bg:rgba(20,22,28,.50); --sidebar:rgba(14,16,21,.50); --sidebar2:rgba(34,38,48,.58);
  --panel:rgba(28,31,39,.74); --panel2:rgba(40,44,55,.80);
  --surface:rgba(22,24,30,.58); --surface2:rgba(30,33,41,.68);
  --surface3:rgba(42,46,58,.80); --surface4:rgba(56,62,76,.86);
  --surface-deep:rgba(16,18,23,.62); --composer-bg:rgba(40,44,55,.82);
  --sess-active:rgba(48,54,70,.80); --hover:rgba(64,70,86,.74);
  --edge:rgba(0,0,0,.55); --header-bg:rgba(20,22,28,.34); --bg-fade:rgba(20,22,28,0);
  --border:rgba(255,255,255,.14); --border2:rgba(255,255,255,.24); --hairline:rgba(255,255,255,.07);
  --text:#f2f4f8; --text2:#d5dae5; --dim:#aab2c0; --dim2:#939bad; --dim3:#8f97a9; --dim4:#8f97a9;
  --ok-bg:rgba(15,63,42,.74); --ok-bg2:rgba(27,61,39,.80); --ok-line:rgba(44,74,60,.9);
  --ok-fg:#6ee7b7; --bad-bg:rgba(43,22,22,.76); --bad-line:rgba(90,36,36,.9); --bad-fg:#fca5a5;
  --warn-bg:rgba(61,29,6,.74); --warn-fg:#fdba74; --tint-bg:rgba(22,34,78,.72); --tint-fg:#93b4fd;
  --shadow:rgba(0,0,0,.34); --shadow2:rgba(0,0,0,.50);
  --scrim:rgba(0,0,0,.44); --scrim-soft:rgba(0,0,0,.40);
}
body.glass{ background:transparent !important; }
body.glass #sidebar,body.glass #header,body.glass #composer,body.glass .modal,
body.glass .msg.user,body.glass #toast,body.glass .j4-modal,body.glass .j4-card,
body.glass #footnote{ -webkit-backdrop-filter:blur(22px) saturate(150%);
  backdrop-filter:blur(22px) saturate(150%); }
/* the reply text sits straight on the glass — give it a whisper of its own */
body.glass .msg.agent{ background:rgba(18,20,26,.42); border-radius:12px;
  padding:8px 12px; margin-left:-12px; }
body.glass .msg.user{ background:rgba(58,64,80,.86); box-shadow:0 1px 0 rgba(0,0,0,.25); }
body.glass .msg.tool,body.glass .msg.phase{ background:rgba(18,20,26,.36); border-radius:8px; }
body.glass .msg.visual{ background:rgba(16,18,23,.72); }
body.glass #sidebar{ border-right:1px solid var(--border); }
body.glass #input{ background:transparent; }
body.glass .sess.active{ box-shadow:inset 0 0 0 1px var(--border2); }
body.glass #send{ color:#12141a; }               /* the glyph on the white send button */
body.glass .modal{ background:rgba(26,29,37,.86); }
body.glass #modals .modal-bg{ background:var(--scrim); }
"""

anchor = "</style>"
assert page.count(anchor) == 1
page = page.replace(anchor, NEW_CSS + "\n</style>", 1)

# ── 3 · the icon block: v1 glyphs, v2 delivery (one sprite + <use>) ────────
ICON_START = "/* ═══ Jdive icon set — plain stroke icons, no emoji in the chrome ═══ */"
ICON_END = "async function api(path, opts) {"
assert ICON_START in page and ICON_END in page
_i0 = page.index(ICON_START)
_i1 = page.index(ICON_END)
_old_icon_block = page[_i0:_i1]

_m = re.search(r"const ICON_PATHS = \{(.*?)\n\};", _old_icon_block, re.S)
assert _m, "v1 ICON_PATHS not found"
V1_GLYPHS = _m.group(1)

EXTRA_GLYPHS = """
  close:     '<path d="M6 6l12 12M18 6 6 18"/>',
  step:      '<path d="M9.2 5.6 16.4 12l-7.2 6.4z"/>',
  dot:       '<circle cx="12" cy="12" r="2.2" fill="currentColor" stroke="none"/>',
  spark:     '<path d="M12 3.2l2.1 6.5 6.5 2.1-6.5 2.1L12 20.8l-2.1-6.9-6.5-2.1 6.5-2.1z" fill="currentColor" stroke="none"/>',
  power:     '<path d="M12 3.4v8.2"/><path d="M7.6 6.9a7 7 0 1 0 8.8 0"/>',
  play:      '<path d="M8.2 5.6 18 12l-9.8 6.4z" fill="currentColor" stroke="none"/>',
  send:      '<path d="M12 19.2V5.2M6.4 10.8 12 5.2l5.6 5.6"/>',
  external:  '<path d="M14.2 4.2h5.6v5.6"/><path d="M19.8 4.2 10.6 13.4"/><path d="M18.4 14v4.4a1.6 1.6 0 0 1-1.6 1.6H5a1.6 1.6 0 0 1-1.6-1.6V6.8A1.6 1.6 0 0 1 5 5.2h4.2"/>',
  cheque:    '<rect x="3.2" y="6" width="17.6" height="12" rx="2"/><path d="M3.2 10h17.6M7 14.4h4"/>',
"""

NEW_ICON_JS = r"""/* ═══ Jdive icon set — the ORIGINAL 24-grid stroke glyphs ═══
   The drawings are the ones Jdive has always used.  Only the delivery is
   new: each glyph is one <symbol> in a single hidden sprite and ic() returns
   a two-line <use> reference, so the page carries no per-icon markup and no
   runtime emoji walker. */
const ICON_PATHS = {__GLYPHS__,
__EXTRA__
};
const ICON_DEFS = ICON_PATHS;          /* the v2 helpers refer to this name */
let _jiSprite = null;
function jiSprite(){
  if (_jiSprite) return _jiSprite;
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.id = 'ji-sprite';
  s.setAttribute('aria-hidden', 'true');
  s.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  let buf = '';
  for (const k in ICON_PATHS){
    buf += '<symbol id="ji-' + k + '" viewBox="0 0 24 24">' + ICON_PATHS[k] + '</symbol>';
  }
  s.innerHTML = buf;
  document.body.insertBefore(s, document.body.firstChild);
  _jiSprite = s;
  return s;
}
function ic(name, size){
  const n = size || 16;
  if (!ICON_PATHS[name]) return '';
  jiSprite();
  return '<svg class="ic-svg" width="' + n + '" height="' + n + '" viewBox="0 0 24 24" '
    + 'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
    + 'stroke-linejoin="round" aria-hidden="true" focusable="false">'
    + '<use href="#ji-' + name + '"/></svg>';
}
/* Jdive — swap an icon only when it really changes, so a polling loop can
   never make a button flash between two glyphs. */
function avSetIcon(el, name){
  if (!el) return;
  if (el.dataset.ic === name) return;
  el.dataset.ic = name;
  el.innerHTML = ic(name, 16);
}
/* how close to the bottom the chat is — streaming and new messages only
   auto-scroll when the user is already reading the latest line */
function nearBottom(){
  const c = $('chat');
  return (c.scrollHeight - c.scrollTop - c.clientHeight) < 140;
}

"""
NEW_ICON_JS = NEW_ICON_JS.replace("__GLYPHS__", V1_GLYPHS.strip("\n").rstrip(","))
NEW_ICON_JS = NEW_ICON_JS.replace("__EXTRA__", EXTRA_GLYPHS.strip("\n"))
page = page[: _i0] + NEW_ICON_JS + page[_i1:]

# ── 4 · toast(): icons + escaping ──────────────────────────────────────────
old_toast = """function toast(msg) {
  const t = $('toast'); t.textContent = msg; t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2000);
}"""
assert old_toast in page
new_toast = r"""const TOAST_ICON = {ok:'check', err:'warn', mic:'mic', info:'dot'};
let _toastTimer = null;
function toast(msg, kind) {
  const t = $('toast');
  let html = String(msg == null ? '' : msg);
  const lead = /^(<svg[\s\S]*?<\/svg>)\s*([\s\S]*)$/.exec(html);
  if (lead) html = lead[1] + '<span>' + esc(lead[2]) + '</span>';   /* ic() + text */
  else html = esc(html);
  const name = TOAST_ICON[kind];
  if (name && !lead) html = ic(name, 15) + '<span>' + html + '</span>';
  t.className = 'show' + (kind ? ' t-' + kind : '');
  t.innerHTML = html;
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { t.className = ''; }, 2400);
}"""
page = page.replace(old_toast, new_toast, 1)

# ── 5 · markdown + single-bubble streaming (v2 module, verbatim) ───────────
md_js = open(os.path.join(HERE, "md_module.js"), encoding="utf-8").read()
anchor = "function addMsg(role, text, extra) {"
assert anchor in page
page = page.replace(anchor, md_js + "\n" + anchor, 1)

old = """  d.className = 'msg ' + role + (extra ? ' ' + extra : '');
  d.textContent = text;
  c.appendChild(d); c.scrollTop = c.scrollHeight;
  return d;
}"""
new = """  d.className = 'msg ' + role + (extra ? ' ' + extra : '');
  if (html) d.innerHTML = text;                       /* already-built markup */
  else if (role === 'agent') { d.innerHTML = md(text); d.dataset.raw = text; }
  else d.textContent = text;
  c.appendChild(d);
  if (nearBottom()) c.scrollTop = c.scrollHeight;
  return d;
}"""
assert old in page
page = page.replace(old, new, 1)

# addMsg(role, text, extra, html) — the step / schedule lines carry an icon
old = "function addMsg(role, text, extra) {"
assert old in page
page = page.replace(old, "function addMsg(role, text, extra, html) {", 1)

old = """      addMsg('tool', `[${i}/${total}] ${mark} ${desc}`,
              state === 'ok' ? 'ok' : (state === 'fail' ? 'fail' : ''));"""
assert old in page
page = page.replace(old, """      addMsg('tool', `[${i}/${total}] ${mark} ${desc}`,
              state === 'ok' ? 'ok' : (state === 'fail' ? 'fail' : ''), true);""", 1)

old = """    addMsg('phase', `\U0001F4C5 Schedule fired: ${ev.agent}`);"""
assert old in page, "the schedule-fired line moved"
page = page.replace(old, """    addMsg('phase', `\U0001F4C5 <span>Schedule fired: ${esc(ev.agent)}</span>`, '', true);""", 1)

old = "function clearChat() { $('chat').innerHTML = ''; }"
new = """function clearChat() {
  $('chat').innerHTML = '';
  for (const k in chartInstances) delete chartInstances[k];   /* no leak on session switch */
}"""
assert old in page
page = page.replace(old, new, 1)

# handleEvent: stream / run_start / run_end / final_output
old = """    } else if (k === 'stream') { if (!superStrict) addMsg('agent', String(p)); }"""
assert old in page
page = page.replace(old, """    } else if (k === 'stream') { if (!superStrict) streamPush(String(p)); }""", 1)

old = """  else if (ev.type === 'run_start') {
    isRunning = true; $('send').disabled = true; $('stop').style.display = 'block';
    $('continue-bar').classList.remove('show');"""
assert old in page
page = page.replace(old, old + "\n    streamReset();", 1)

old = """  } else if (ev.type === 'run_end') {
    isRunning = false; $('send').disabled = false; $('stop').style.display = 'none';"""
assert old in page
page = page.replace(old, old + """
    if (streamNode) streamCommit((streamNode.dataset.raw || streamNode.textContent || '').trim());
    streamReset();""", 1)

# final_output — replace the v1 block with the v2 one
fs = page.index("  } else if (ev.type === 'final_output') {")
fe = page.index("  }\n}\n", fs) + len("  }\n")
new_final = """  } else if (ev.type === 'final_output') {
    const chat = $('chat');
    const finalText = String(ev.text || '').trim();
    let lastMsg = chat.lastElementChild;
    const lastIsAgent = lastMsg && lastMsg.classList.contains('agent');
    const lastRaw = lastIsAgent ? String(lastMsg.dataset.raw || lastMsg.textContent || '').trim() : '';
    if (finalText) {
      if (streamNode && lastMsg === streamNode) {
        streamCommit(finalText);
      } else if (!lastIsAgent || lastRaw !== finalText) {
        addMsg('agent', ev.text);
      }
    }
    if (finalText) speakIfWanted(finalText);
  }
"""
page = page[:fs] + new_final + page[fe:]

# poll(): backoff instead of a tight 100ms loop when the server is down
old = """async function poll() {
  try {
    const r = await api(`/api/poll?since=${lastId}&timeout=25`);
    try {
      if (r.events) for (const ev of r.events) handleEvent(ev);
    } finally {
      if (r.next_id) lastId = r.next_id;
    }
  } catch (e) {}
  setTimeout(poll, 100);
}"""
assert old in page
new = """let pollFails = 0;
async function poll() {
  let wait = 100;
  try {
    const r = await api(`/api/poll?since=${lastId}&timeout=25`);
    if (r && r.error) throw new Error(r.error);
    pollFails = 0;
    try {
      if (r.events) for (const ev of r.events) handleEvent(ev);
    } finally {
      if (r.next_id) lastId = r.next_id;
    }
  } catch (e) {
    pollFails = Math.min(pollFails + 1, 6);
    wait = Math.min(8000, 250 * Math.pow(2, pollFails - 1));
  }
  setTimeout(poll, wait);
}"""
page = page.replace(old, new, 1)

# ── 6 · local chart + diagram renderer (replaces chart.js + mermaid) ───────
vis_js = open(os.path.join(HERE, "vis_module.js"), encoding="utf-8").read()
vis_helpers = r"""/* avChart / avDiagram — called by addVisual() */
function avChart(el, cfg) { try { JD.chart(el, cfg); } catch (e) { el.innerHTML =
  '<p class="viz-empty">Chart error: ' + esc(e.message) + '</p>'; } }
function avDiagram(el, src) { try { JD.diagram(el, src); } catch (e) {
  JD.diagramFallback(el, src, 'This diagram'); } }

"""
a0 = page.index("function addVisual(viz) {")
# find the old addVisual body up to the next top-level function
a1 = page.index("async function handleFiles(files) {", a0)
new_addvisual = r"""function addVisual(viz) {
  const c = $('chat');
  const div = document.createElement('div');
  div.className = 'msg visual';
  div.innerHTML = viz.title ? '<h4>' + esc(viz.title) + '</h4>' : '';
  if (viz.type === 'chart') {
    const box = document.createElement('div');
    box.className = 'viz-box';
    box.id = 'chart-' + viz.id;
    div.appendChild(box);
    c.appendChild(div);
    chartInstances[viz.id] = box;
    avChart(box, {type: viz.chart_type || 'bar', data: viz.data || {},
                  options: viz.options || {}});
  } else if (viz.type === 'diagram') {
    const box = document.createElement('div');
    box.className = 'viz-box dg-box';
    div.appendChild(box);
    c.appendChild(div);
    avDiagram(box, viz.content || '');
  } else if (viz.type === 'html') {
    const iframe = document.createElement('iframe');
    iframe.sandbox = 'allow-scripts';
    iframe.srcdoc = viz.content || '';
    iframe.className = 'viz-frame';
    div.appendChild(iframe);
    c.appendChild(div);
  }
  if (nearBottom()) c.scrollTop = c.scrollHeight;
}

"""
page = page[:a0] + vis_js + "\n" + vis_helpers + new_addvisual + page[a1:]

# ── 7 · theme: dark -> light -> glass ──────────────────────────────────────
old = """let theme = 'dark';
function applyTheme(name, tellServer) {
  theme = (name === 'light') ? 'light' : 'dark';
  document.body.classList.toggle('light', theme === 'light');
  document.documentElement.style.colorScheme = theme;
  const b = $('theme-btn');
  if (b) { b.innerHTML = (theme === 'light' ? ic('moon', 14) : ic('sun', 14))
             + '<span>' + (theme === 'light' ? 'Dark' : 'Light') + '</span>';
           b.title = theme === 'light' ? 'Switch to the dark theme' : 'Switch to the light theme'; }
  try { localStorage.setItem('jmak-theme', theme); } catch (e) {}
  if (tellServer !== false) {
    api('/api/j4/appearance/set', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
    /* keep the legacy settings copy in step with the appearance store */
    api('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
  }
}
function toggleTheme() { applyTheme(theme === 'light' ? 'dark' : 'light'); toast(theme === 'light' ? 'Light theme' : 'Dark theme'); }"""
assert old in page
new = r"""let theme = 'dark';
const THEMES = ['dark', 'light', 'glass'];
const THEME_NEXT = {dark:'light', light:'glass', glass:'dark'};
const THEME_LABEL = {dark:'Light', light:'Glass', glass:'Dark'};
const THEME_NAME = {dark:'Dark theme', light:'Light theme', glass:'Transparent glass theme'};
function applyTheme(name, tellServer) {
  theme = THEMES.indexOf(name) >= 0 ? name : 'dark';
  const isLight = theme === 'light';
  document.body.classList.toggle('light', isLight);
  document.body.classList.toggle('glass', theme === 'glass');
  document.documentElement.classList.toggle('glass', theme === 'glass');
  /* a browser tab has no desktop behind it — give the glass a desk to sit on */
  const embedded = (window.parent && window.parent !== window);
  document.documentElement.classList.toggle('glass-desk', theme === 'glass' && !embedded);
  document.documentElement.style.colorScheme = isLight ? 'light' : 'dark';
  const b = $('theme-btn');
  if (b) { b.innerHTML = (isLight ? ic('moon', 14) : (theme === 'glass' ? ic('globe', 14) : ic('sun', 14)))
             + '<span>' + THEME_LABEL[theme] + '</span>';
           b.title = 'Theme: ' + THEME_NAME[theme] + ' — click for ' +
                     THEME_NAME[THEME_NEXT[theme]].toLowerCase(); }
  try { localStorage.setItem('jmak-theme', theme); } catch (e) {}
  try { window.dispatchEvent(new CustomEvent('jdive-theme', {detail: theme})); } catch (e) {}
  if (tellServer !== false) {
    api('/api/j4/appearance/set', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
    /* keep the legacy settings copy in step with the appearance store */
    api('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
  }
}
function toggleTheme() {
  const n = THEME_NEXT[theme] || 'dark';
  applyTheme(n);
  toast(THEME_NAME[n], n === 'light' ? 'ok' : 'info');
}"""
page = page.replace(old, new, 1)

# init(): no emoji walker, no mermaid
old = """async function init() {
  try { iconifyWatch(); } catch (e) {}
  try { avBoot(); } catch (e) {}"""
assert old in page
page = page.replace(old, """async function init() {
  try { jiSprite(); } catch (e) {}
  try { avBoot(); } catch (e) {}""", 1)
old = """  if (typeof mermaid !== 'undefined') { try { mermaid.initialize({startOnLoad: false}); } catch(e){} }
"""
assert old in page
page = page.replace(old, "", 1)


# ── 6b · Settings ▸ Voice: the notch's Record button switch ───────────────
old = """    <label class="check"><input type="checkbox" id="s-ptt-autosend" ${vs.ptt_auto_send !== false ? 'checked' : ''}>
      Send the message automatically when I release the button</label>"""
assert old in page
page = page.replace(old, old + """
    <label class="check"><input type="checkbox" id="s-ptt-autostop" ${vs.ptt_auto_stop !== false ? 'checked' : ''}>
      Notch Record button: send by itself when I stop talking</label>""", 1)

old = """        ptt_auto_send: !!($('s-ptt-autosend') || {}).checked,"""
assert old in page
page = page.replace(old, """        ptt_auto_send: !!($('s-ptt-autosend') || {}).checked,
        ptt_auto_stop: !!($('s-ptt-autostop') || {}).checked,""", 1)

# ── 7b · the appearance panel knows the glass theme ───────────────────────
old = "[['dark','Dark'],['light','Light'],['system','Match macOS']]"
assert old in page
page = page.replace(old, "[['dark','Dark'],['light','Light'],['glass','Glass'],['system','Match macOS']]", 1)

old = """function avThemeFor(t){
  if (t === 'system'){"""
assert old in page
page = page.replace(old, """function avThemeFor(t){
  if (t === 'glass') return 'glass';
  if (t === 'system'){""", 1)

# ── 8 · when a reply is read aloud ─────────────────────────────────────────
SPEAK_JS = r"""/* ── when a reply is read aloud ──────────────────────────────────────────
   In the notch (the pill on the menu bar) the answer is always spoken: the
   user asked by voice, the answer comes back by voice.  Click the notch to
   open the panel and the answer is printed instead — reading is a choice.
   In a plain browser window Jdive speaks when Voice mode is on.            */
function notchState(){
  try {
    if (window.parent && window.parent !== window && typeof window.parent.__jdiveState === 'function')
      return String(window.parent.__jdiveState() || '');
  } catch (e) {}
  return '';
}
function speakIfWanted(text){
  const t = String(text || '').trim();
  if (!t) return;
  const st = notchState();
  if (st) { if (st === 'pill') { try { speakReply(t); } catch (e) {} } return; }
  if (voiceMode && voiceSettings.auto_speak) speakReply(t);
}
function stopSpeaking(){ try { if (SS) SS.cancel(); } catch (e) {} }
/* the notch pill asks this every 400 ms to draw its Record / speak animation */
window.__jdiveVoiceState = function(){
  return {recording: !!(ptt && ptt.recording), partial: (ptt && ptt.partial) || '',
          speaking: !!(SS && (SS.speaking || SS.pending)), running: !!isRunning};
};

"""
anchor2 = "function toggleVoiceMode() {"
assert anchor2 in page
page = page.replace(anchor2, SPEAK_JS + anchor2, 1)

# ── 9 · emoji -> ic() across the whole page (JS-aware) ─────────────────────
import emoji_swap
page, hits, left = emoji_swap.swap_page(page)
print("emoji swapped:", hits, "| not converted:", sorted(set(left)) or "-")

# anything left inside the selftest's emoji range (a glyph in a comment) goes
import re as _re
_bad = _re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]')
_leak = _bad.findall(page)
page = _bad.sub('', page)
print("stripped leftovers:", sorted(set(_leak)) or "-")

open(OUT, "w", encoding="utf-8").write(page)
print("written", OUT, len(page), "bytes")

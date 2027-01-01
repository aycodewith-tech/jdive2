#!/usr/bin/env python3
"""emoji_swap — replace emoji in the Jdive page with direct ic() calls.

Why not a regex: the v2 swap mistook template literals for quoted strings and
left `' + ic('save') + '` as visible text inside buttons.  This scanner is a
small JS lexer — it knows whether it is inside '…', "…", a `…` template (and a
${…} hole inside one) or a comment, so every replacement lands in the right
syntax:

    '🎙 Listening…'        ->  '' + ic('mic') + ' Listening…'
    `Backup 💾`            ->  `Backup ${ic('save')}`
    <button>⚙ Settings</button>  ->  <button><svg …><use href="#ji-gear"/></svg> Settings</button>

Emoji that are really text — ● ↑ ↓ ← → · and friends — are never in the map
and are left alone.
"""
from __future__ import annotations

# emoji -> glyph name.  v1's own table first, then the wider v2 additions.
ICON = {
    '🗑': 'trash', '✏': 'edit', '✏️': 'edit', '📝': 'edit', '💾': 'save', '🎙': 'mic',
    '🎤': 'mic', '📎': 'clip', '🛑': 'stop', '🔔': 'bell', '⚙': 'gear', '⚙️': 'gear',
    '🔧': 'wrench', '🧠': 'brain', '📁': 'folder', '🤖': 'agents', '🌐': 'globe',
    '📊': 'chart', '📚': 'book', '🛡': 'shield', '🎭': 'mask', '♾': 'infinity',
    '🔥': 'flame', '👤': 'user', '☀': 'sun', '⚠': 'warn', '🎯': 'target',
    '⏪': 'history', '🖥': 'monitor', '💻': 'terminal', '🔎': 'search',
    '📥': 'download', '↻': 'refresh', '🔄': 'refresh', '＋': 'plus', '➕': 'plus',
    '📓': 'book', '📜': 'history', '📄': 'file', '📋': 'clip', '📂': 'folder',
    '🗂': 'folder', '🗄': 'save', '📅': 'calendar', '📈': 'chart', '🕘': 'history',
    '🔊': 'volume', '🔈': 'volume_off', '🔇': 'volume_off', '🩺': 'activity',
    '⚡': 'spark', '💡': 'bulb', '💥': 'flame', '🔒': 'lock', '🔓': 'unlock',
    '🔐': 'lock', '🔑': 'key', '🔌': 'plug', '🚀': 'rocket', '🌙': 'moon',
    '⏸': 'pause', '⏹': 'stop', '☰': 'menu', '🧹': 'trash', '🧑': 'user',
    '🤝': 'agents', '🎒': 'folder', '✅': 'check', '✎': 'edit', '✔': 'check',
    '✓': 'check', '✕': 'close', '✘': 'close', '×': 'close', '▶': 'play',
    '■': 'stop', '⏻': 'power', '⏺': 'dot', '▸': 'step', '✋': 'stop',
    '🔗': 'external', '📦': 'folder', '🪟': 'monitor', '⚑': 'warn',
    '⏱': 'history', '🖱': 'target', '🔹': 'dot', '💬': 'plot' if False else 'activity',
}
# never iconified — these are text, key names or separators
KEEP = set('●↑↓←→·•—–…⚠')

SVG = ('<svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" '
       'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true" focusable="false">'
       '<use href="#ji-%s"/></svg>')

EMOJI_RANGES = (
    (0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF), (0x2300, 0x23FF),
    (0x2190, 0x21FF), (0x25A0, 0x25FF), (0xFE0F, 0xFE0F), (0x2700, 0x27BF),
)


def _is_emoji(ch: str) -> bool:
    cp = ord(ch)
    for lo, hi in EMOJI_RANGES:
        if lo <= cp <= hi:
            return True
    return False


def static_svg(name: str) -> str:
    return SVG % name


def swap_html(html: str):
    """HTML (before <script>) — swap emoji for the literal <svg> markup."""
    out, hits, left = [], 0, []
    for ch in html:
        n = ICON.get(ch)
        if n:
            out.append(static_svg(n)); hits += 1
        elif _is_emoji(ch) and ch not in KEEP:
            left.append(ch); out.append(ch)
        else:
            out.append(ch)
    return "".join(out), hits, left


def swap_js(js: str):
    """A JS-aware pass.  Tracks '…' "…" `…` ${…} // … and /* … */."""
    out = []
    i, n = 0, len(js)
    mode = ['code']          # stack: code, sq, dq, tpl
    holes = []               # brace depth for each ${} hole
    hits, left = 0, []
    while i < n:
        c = js[i]
        m = mode[-1]
        if m == 'code':
            if c == "'":
                mode.append('sq'); out.append(c); i += 1; continue
            if c == '"':
                mode.append('dq'); out.append(c); i += 1; continue
            if c == '`':
                mode.append('tpl'); out.append(c); i += 1; continue
            if c == '/' and js[i:i + 2] == '//':
                j = js.find('\n', i)
                j = n if j < 0 else j
                seg = js[i:j]
                keep = "".join(ch for ch in seg
                               if not _is_emoji(ch) or ch in KEEP)
                out.append(keep); i = j; continue
            if c == '/' and js[i:i + 2] == '/*':
                j = js.find('*/', i + 2)
                j = n if j < 0 else j + 2
                seg = js[i:j]
                keep = "".join(ch for ch in seg
                               if not _is_emoji(ch) or ch in KEEP)
                out.append(keep); i = j; continue
            if holes and c == '{':
                holes[-1] += 1
            if holes and c == '}':
                holes[-1] -= 1
                if holes[-1] == 0:
                    holes.pop(); mode.pop()      # back into the template
            out.append(c); i += 1; continue
        if m in ('sq', 'dq'):
            q = "'" if m == 'sq' else '"'
            if c == '\\':
                out.append(js[i:i + 2]); i += 2; continue
            if c == q:
                mode.pop(); out.append(c); i += 1; continue
            nm = ICON.get(c)
            if nm:
                out.append(q + ' + ic(' + repr(nm).replace('"', "'") + ') + ' + q)
                hits += 1; i += 1; continue
            if _is_emoji(c) and c not in KEEP:
                left.append(c)
            out.append(c); i += 1; continue
        # template literal
        if c == '\\':
            out.append(js[i:i + 2]); i += 2; continue
        if c == '`':
            mode.pop(); out.append(c); i += 1; continue
        if c == '$' and js[i:i + 2] == '${':
            out.append('${'); mode.append('code'); holes.append(1); i += 2; continue
        nm = ICON.get(c)
        if nm:
            out.append('${ic(' + repr(nm).replace('"', "'") + ')}')
            hits += 1; i += 1; continue
        if _is_emoji(c) and c not in KEEP:
            left.append(c)
        out.append(c); i += 1
    return "".join(out), hits, left


def swap_page(page: str):
    """Split at the first <script> and swap both halves."""
    k = page.find("<script>")
    if k < 0:
        return swap_html(page)
    html, h1, l1 = swap_html(page[:k])
    js, h2, l2 = swap_js(page[k:])
    return html + js, h1 + h2, l1 + l2

"""Replace every emoji in app.py's chrome with a direct ic() call.

Rules
-----
* static HTML (before <script>)  -> literal <svg><use href="#ji-name"/></svg>
* JS comments                    -> emoji deleted, text kept
* toast('EMOJI ...')             -> toast('...', kind)   (kind = ok | err | mic)
* JS template literals           -> ${ic('name')}
* JS single-quoted strings       -> ' + ic('name') + '
"""
import re, sys

ICON = {
 '✕':'close','✘':'close','×':'close','✓':'check','✔':'check','✅':'check',
 '✎':'edit','✏':'edit','📝':'edit','⚡':'spark','🔥':'flame','⏻':'power',
 '☰':'menu','☀':'sun','▶':'play','■':'stop','📎':'clip','🎤':'mic','🎙':'mic',
 '🔊':'volume','🔇':'volume_off','🎯':'target','🗑':'trash','💾':'save',
 '🧠':'brain','⚙':'gear','👤':'user','📅':'calendar','⚠':'warn','🔌':'plug',
 '➕':'plus','＋':'plus','🔔':'bell','🤖':'agents','🌐':'globe','📊':'chart',
 '📚':'book','🛡':'shield','🎭':'mask','🖥':'monitor','💻':'terminal',
 '📁':'folder','📂':'folder','📄':'file','📋':'clip','🗄':'save','🔎':'search',
 '📥':'download','↻':'refresh','🔄':'refresh','⏪':'history','📓':'book',
 '🕘':'history','🔒':'lock','🔓':'unlock','🔑':'key','🚀':'rocket','🌙':'moon',
 '⏸':'pause','⏹':'stop','🧹':'trash','🔹':'dot','▸':'step','🧑':'user',
 '🩺':'activity','💡':'bulb','🔧':'wrench','📈':'chart','📜':'history',
 '🛑':'stop','⏺':'dot','💥':'flame','🔐':'lock','📦':'folder','🗂':'folder',
 '✋':'stop','🖱':'target','🪟':'monitor','🔗':'external','⚑':'warn','⏱':'history',
}
#  ⚠  kept OUT of the map on purpose:  ● (a text bullet in a <select> option),
#  ↑ ↓ ← → (keyboard key names), · (a plain separator) — those are text, not chrome.

RX = re.compile('[' + ''.join(re.escape(c) for c in ICON) + ']')

SVG = ('<svg class="ic-svg" width="16" height="16" viewBox="0 0 20 20" fill="none" '
       'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true" focusable="false">'
       '<use href="#ji-%s"/></svg>')

KIND = {'✕':'err','✘':'err','✓':'ok','✔':'ok','✅':'ok','🎙':'mic','🎤':'mic',
        '⚠':'err','🗑':'ok','💾':'ok','🔊':'mic','🔇':'mic','🎯':'info'}


def emoji_name(ch):
    return ICON.get(ch)


def close_paren(s, i):
    """index of the ')' that closes the '(' at s[i] — quote/paren aware."""
    depth, q, j = 0, None, i
    while j < len(s):
        c = s[j]
        if q:
            if c == '\\':
                j += 2; continue
            if c == q:
                q = None
        elif c in '\'"`':
            q = c
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return -1


def patch_toast(line):
    """toast('🎙 msg')  ->  toast('msg', 'mic')   (all toast( calls on the line)"""
    out, pos = '', 0
    while True:
        k = line.find('toast(', pos)
        if k < 0:
            out += line[pos:]
            return out
        end = close_paren(line, k + 5)
        if end < 0:
            out += line[pos:]
            return out
        call = line[k:end + 1]
        if RX.search(call):
            kind = None
            for ch, ic_name in ICON.items():
                if ch in call:
                    kind = KIND.get(ch)
                    break
            cleaned = RX.sub('', call)
            cleaned = re.sub(r"' +", "'", cleaned)
            cleaned = cleaned.replace('toast( ', 'toast(')
            # insert the kind argument just before the closing paren
            cleaned = cleaned[:-1] + (", '%s'" % kind if kind else '') + ')'
            out += line[pos:k] + cleaned
        else:
            out += line[pos:end + 1]
        pos = end + 1


def js_fix(line):
    """replace remaining emoji inside a JS line."""
    if 'toast(' in line:
        line = patch_toast(line)
    if not RX.search(line):
        return line
    # a comment line: drop the glyph, keep the words
    st = line.strip()
    if st.startswith('//') or st.startswith('*') or st.startswith('/*'):
        return re.sub(r'\s+', ' ', RX.sub('', line)).replace('  ', ' ')
    out, i = '', 0
    while i < len(line):
        ch = line[i]
        if ch in ICON:
            name = ICON[ch]
            # is the glyph inside a template literal opened earlier on this line?
            head = line[:i]
            ticks = head.count('`')
            if ticks % 2 == 1:
                rep = "${ic('%s')}" % name
            elif "'" in head or '"' in head:
                rep = "' + ic('%s') + '" % name
            else:
                rep = ''
            out += rep
            # swallow one following space so we do not double it
            if i + 1 < len(line) and line[i + 1] == ' ':
                i += 1
        else:
            out += ch
        i += 1
    return out


src = open('app.py', encoding='utf-8').read()
lines = src.split('\n')
script_at = next(i for i, l in enumerate(lines) if l.strip() == '<script>')
in_defs = False
changed = 0
for i, l in enumerate(lines):
    if l.startswith('const ICON_DEFS'):
        in_defs = True
    if in_defs:
        if l.startswith('};'):
            in_defs = False
        continue
    if not RX.search(l):
        continue
    if i < script_at:
        new = RX.sub(lambda m: SVG % ICON[m.group(0)], l)
    else:
        new = js_fix(l)
    if new != l:
        lines[i] = new
        changed += 1
open('app.py', 'w', encoding='utf-8').write('\n'.join(lines))
left = [ (i+1, l.strip()[:120]) for i, l in enumerate(lines)
         if RX.search(l) and (i >= script_at) ]
print("lines changed:", changed, "· JS lines still holding an emoji:", len(left))
for x in left[:10]:
    print("   ", x)

"""Swap emoji for ic() calls inside j4_ui.py (state-machine version).

Tracks the enclosing JS string delimiter so the replacement is always valid
JS:  `...` -> ${ic('x')}     '...' -> ' + ic('x') + '     "..." -> " + ic('x') + "
Agent / persona avatar data is left alone (it is user content, not chrome).
"""
import re

ICON = {
 '✕':'close','✘':'close','×':'close','✓':'check','✔':'check','✅':'check',
 '✎':'edit','✏':'edit','✏️':'edit','📝':'edit','⚡':'spark','🔥':'flame','⏻':'power',
 '☰':'menu','☀':'sun','▶':'play','■':'stop','📎':'clip','🎤':'mic','🎙':'mic',
 '🔊':'volume','🔇':'volume_off','🎯':'target','🗑':'trash','💾':'save',
 '🧠':'brain','⚙':'gear','⚙️':'gear','👤':'user','📅':'calendar','⚠':'warn','🔌':'plug',
 '➕':'plus','＋':'plus','🔔':'bell','🤖':'agents','🌐':'globe','📊':'chart',
 '📚':'book','🛡':'shield','🎭':'mask','🖥':'monitor','💻':'terminal',
 '📁':'folder','📂':'folder','📄':'file','📋':'clip','🗄':'save','🔎':'search',
 '📥':'download','↻':'refresh','🔄':'refresh','⏪':'history','📓':'book',
 '🕘':'history','🔒':'lock','🔓':'unlock','🔑':'key','🚀':'rocket','🌙':'moon',
 '⏸':'pause','⏹':'stop','🧹':'trash','🔹':'dot','▸':'step','🧑':'user',
 '🩺':'activity','💡':'bulb','🔧':'wrench','📈':'chart','📜':'history',
 '🛑':'stop','⏺':'dot','💥':'flame','🔐':'lock','📦':'folder','🗂':'folder',
 '↩':'history','✨':'spark','♾':'infinity','🤝':'agents','🎒':'folder',
 '🧭':'target','🔍':'search','🖱':'target','🪟':'monitor','🔗':'external',
 '⚑':'warn','⏱':'history','🗃':'folder','🖇':'clip','📌':'target','🧮':'sliders',
}
KIND = {'✕':'err','✘':'err','✓':'ok','✔':'ok','✅':'ok','🎙':'mic','🎤':'mic',
        '⚠':'err','💾':'ok','🔊':'mic','🔇':'mic'}
#  ● (port dot / bullet), ▲ ▼ ◀ ▶ inside prose, ↑↓←→ arrows: left as text.

RX = re.compile('[' + ''.join(re.escape(c) for c in ICON) + ']')
SKIP = ('a.emoji', 'p.emoji', 't.emoji', 'ae-emoji', 'pe-emoji', '||\'🤖\'',
        "||'🤖'", "||'🎭'", 'Emoji</label>')


def close_paren(s, i):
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
    """rewrite every toast(...) on the line: drop the emoji, pass a kind."""
    out, pos = '', 0
    while True:
        k = line.find('toast(', pos)
        if k < 0:
            out += line[pos:]; return out
        end = close_paren(line, k + 5)
        if end < 0:
            out += line[pos:]; return out
        call = line[k:end + 1]
        if RX.search(call):
            kinds = {KIND.get(ch) for ch in call if ch in ICON}
            kinds.discard(None)
            kind = next(iter(kinds)) if len(kinds) == 1 else None
            cleaned = RX.sub('', call)
            cleaned = cleaned.replace('toast( ', 'toast(')
            cleaned = re.sub(r"^toast\('\s*'\s*\+\s*", "toast(", cleaned)
            cleaned = re.sub(r"^toast\(\s*", "toast(", cleaned)
            cleaned = cleaned[:-1] + (", '%s'" % kind if kind else '') + ')'
            out += line[pos:k] + cleaned
        else:
            out += line[pos:end + 1]
        pos = end + 1


def dedupe_empty(line):
    line = re.sub(r"'' \+ ic\(", "ic(", line)
    line = re.sub(r"ic\('([a-z_]+)'\) \+ ''", "ic('\\1')", line)
    return line


def fix(line):
    if any(s in line for s in SKIP):
        return line
    if 'toast(' in line:
        line = patch_toast(line)
    if not RX.search(line):
        return line
    st = line.lstrip()
    if st.startswith('//') or st.startswith('*') or st.startswith('/*'):
        return re.sub(r' {2,}', ' ', RX.sub('', line))
    out, i, quote = [], 0, None
    while i < len(line):
        c = line[i]
        if quote:
            if c == '\\':
                out.append(line[i:i + 2]); i += 2; continue
            if c == quote:
                quote = None; out.append(c); i += 1; continue
            if c in ICON:
                name = ICON[c]
                if quote == '`':
                    out.append("${ic('%s')}" % name)
                else:
                    out.append("%s + ic('%s') + %s" % (quote, name, quote))
                if i + 1 < len(line) and line[i + 1] == ' ':
                    i += 1
                i += 1
                continue
            out.append(c); i += 1; continue
        if c in '\'"`':
            quote = c
        out.append(c); i += 1
    return dedupe_empty(''.join(out))


src = open('j4_ui.py', encoding='utf-8').read()
lines = src.split('\n')
changed = 0
for i, l in enumerate(lines):
    if RX.search(l):
        new = fix(l)
        if new != l:
            lines[i] = new
            changed += 1
open('j4_ui.py', 'w', encoding='utf-8').write('\n'.join(lines))
left = [(i + 1, l.strip()[:110]) for i, l in enumerate(lines) if RX.search(l)]
print("j4_ui lines changed:", changed, "· emoji lines left (data only):", len(left))
for x in left:
    print("   ", x)

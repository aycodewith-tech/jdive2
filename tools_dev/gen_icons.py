"""Generate the Jdive v2 'Prism' icon family and splice it into app.py."""
ICONS = {
 # name: inner SVG on a 20x20 grid — 1.6 stroke, geometric, a few filled accents
 "user": '<circle cx="10" cy="6.8" r="3.3"/><path d="M3.6 17.4c0-3.2 2.8-5 6.4-5s6.4 1.8 6.4 5"/>',
 "activity": '<path d="M2.4 10.5h3.3l2.1-6 3.7 12 2.1-6h4"/>',
 "book": '<path d="M4.2 4.6h9.6a1.8 1.8 0 0 1 1.8 1.8v9.8H5.6a1.8 1.8 0 0 1-1.4-1.8z"/><path d="M6.8 8.2h5.6M6.8 11.2h3.6"/>',
 "gear": '<rect x="6" y="6" width="8" height="8" rx="2.2"/><path d="M10 3v3M10 14v3M3 10h3M14 10h3M5 5l2.1 2.1M12.9 12.9 15 15M15 5l-2.1 2.1M7.1 12.9 5 15"/>',
 "skills": '<rect x="3" y="3" width="6.2" height="6.2" rx="1.8"/><rect x="10.8" y="3" width="6.2" height="6.2" rx="1.8"/><rect x="3" y="10.8" width="6.2" height="6.2" rx="1.8"/><path d="M13.9 11.2v5.2M11.3 13.8h5.2"/>',
 "calendar": '<rect x="3.2" y="4.8" width="13.6" height="12.4" rx="2.4"/><path d="M6.8 3v3.4M13.2 3v3.4M3.2 9h13.6"/>',
 "bulb": '<path d="M7.6 16.6h4.8M8.6 18.6h2.8"/><path d="M10 2.6c-3 0-5.2 2.1-5.2 4.9 0 1.9 1.1 3 2 3.9.5.5.8 1 .8 1.6h4.8c0-.6.3-1.1.8-1.6.9-.9 2-2 2-3.9 0-2.8-2.2-4.9-5.2-4.9z"/>',
 "agents": '<rect x="3.6" y="6.4" width="12.8" height="10.2" rx="3.2"/><path d="M10 3v3.4"/><circle cx="7.2" cy="11" r="1" fill="currentColor" stroke="none"/><circle cx="12.8" cy="11" r="1" fill="currentColor" stroke="none"/><path d="M8.2 13.9h3.6"/>',
 "branch": '<circle cx="5" cy="4.6" r="2"/><circle cx="5" cy="15.4" r="2"/><circle cx="14.8" cy="10" r="2"/><path d="M5 6.6v6.8M7 4.8h3.4a2.4 2.4 0 0 1 2.4 2.4v.9"/>',
 "brain": '<path d="M8.4 3.6A3.4 3.4 0 0 0 5 7a3.1 3.1 0 0 0-.6 5.4V15a3.4 3.4 0 0 0 4 3.4"/><path d="M11.6 3.6A3.4 3.4 0 0 1 15 7a3.1 3.1 0 0 1 .6 5.4V15a3.4 3.4 0 0 1-4 3.4"/><path d="M10 3v14.8"/>',
 "monitor": '<rect x="2.4" y="3.6" width="15.2" height="10.8" rx="2.2"/><path d="M7 17.6h6M10 14.4v3.2"/>',
 "shield": '<path d="M10 2.6 17 5.2v5.6c0 3.8-2.8 6.5-7 7.6-4.2-1.1-7-3.8-7-7.6V5.2z"/><path d="M7.4 10.2 9.3 12l3.4-3.6"/>',
 "globe": '<circle cx="10" cy="10" r="7.4"/><path d="M2.6 10h14.8M10 2.6c2.1 2.2 3.2 4.7 3.2 7.4s-1.1 5.2-3.2 7.4c-2.1-2.2-3.2-4.7-3.2-7.4S7.9 4.8 10 2.6z"/>',
 "terminal": '<rect x="2.4" y="3.6" width="15.2" height="12.8" rx="2.4"/><path d="M6 8.4 8.2 10.5 6 12.6M10.6 12.8h3.6"/>',
 "folder": '<path d="M2.6 6.6a2 2 0 0 1 2-2h3.6l1.8 2.2h5.4a2 2 0 0 1 2 2v5.6a2 2 0 0 1-2 2H4.6a2 2 0 0 1-2-2z"/>',
 "history": '<path d="M3 10a7 7 0 1 0 2.1-4.9"/><path d="M2.6 3.4v4.2h4.2"/><path d="M10 6.6v3.8l2.6 1.6"/>',
 "chart": '<rect x="3.4" y="10.6" width="3.2" height="6.4" rx="1.1"/><rect x="8.4" y="4.4" width="3.2" height="12.6" rx="1.1"/><rect x="13.4" y="8" width="3.2" height="9" rx="1.1"/>',
 "trash": '<path d="M3.4 6h13.2M8 3.6h4M5.4 6l.8 10.4a1.6 1.6 0 0 0 1.6 1.4h4.4a1.6 1.6 0 0 0 1.6-1.4L14.6 6"/><path d="M8.4 9.4v5.4M11.6 9.4v5.4"/>',
 "save": '<path d="M4 4.6A1.6 1.6 0 0 1 5.6 3h7l3.4 3.4v9A1.6 1.6 0 0 1 14.4 17H5.6A1.6 1.6 0 0 1 4 15.4z"/><path d="M7 3v4.6h5.4V3"/><rect x="6.6" y="11" width="6.8" height="6" rx="1"/>',
 "lock": '<rect x="3.6" y="8.6" width="12.8" height="8.8" rx="2.4"/><path d="M6.6 8.6V6.4a3.4 3.4 0 0 1 6.8 0v2.2"/><path d="M10 12v2.6"/>',
 "unlock": '<rect x="3.6" y="8.6" width="12.8" height="8.8" rx="2.4"/><path d="M6.6 8.6V6.4a3.4 3.4 0 0 1 6.4-1.6"/><path d="M10 12v2.6"/>',
 "plus": '<path d="M10 4v12M4 10h12"/>',
 "sliders": '<path d="M3 6.4h7.4M14.6 6.4h2.4M3 13.6h2.4M9.6 13.6h7.4"/><circle cx="12.6" cy="6.4" r="2"/><circle cx="7.6" cy="13.6" r="2"/>',
 "edit": '<path d="M3.6 16.4h3.2L16 7.2a2.2 2.2 0 0 0-3.2-3.2L3.6 13.2z"/><path d="M11.4 5.4 14.6 8.6"/>',
 "mic": '<rect x="7.6" y="2.6" width="4.8" height="9.4" rx="2.4"/><path d="M4.6 9.6a5.4 5.4 0 0 0 10.8 0M10 15v3M7.4 18h5.2"/>',
 "clip": '<path d="M15.4 9.8 8.8 16.4a4.2 4.2 0 0 1-6-6l7-7a2.9 2.9 0 0 1 4.1 4.1l-6.9 6.9a1.6 1.6 0 0 1-2.2-2.2l6.2-6.2"/>',
 "stop": '<rect x="4.6" y="4.6" width="10.8" height="10.8" rx="3.2" fill="currentColor" stroke="none"/>',
 "wrench": '<path d="M14.6 3.4a4 4 0 0 0-4.4 5.6L3.9 15.3a1.8 1.8 0 0 0 2.5 2.5l6.3-6.3a4 4 0 0 0 5-5.3l-2.4 2.4-1.9-1.9z"/>',
 "mask": '<path d="M2.8 6.4c2.6-1.2 5-1.8 7.2-1.8s4.6.6 7.2 1.8v3.6c0 3.4-2.9 5.8-5.1 6.6-1.4.5-2.8.5-4.2 0C5.7 15.8 2.8 13.4 2.8 10z"/><circle cx="7" cy="9.6" r=".85" fill="currentColor" stroke="none"/><circle cx="13" cy="9.6" r=".85" fill="currentColor" stroke="none"/><path d="M7.6 12.6c1.5.8 3.3.8 4.8 0"/>',
 "infinity": '<path d="M6.2 7.2c-2 0-3.6 1.2-3.6 2.8s1.6 2.8 3.6 2.8c3 0 4.6-5.6 7.6-5.6 2 0 3.6 1.2 3.6 2.8s-1.6 2.8-3.6 2.8c-3 0-4.6-5.6-7.6-5.6z"/>',
 "flame": '<path d="M10 2.6c2.4 3 4.2 4.9 4.2 7.4a4.2 4.2 0 0 1-8.4 0c0-1.7 1-3.2 2-4.6.5 1 1 1.5 1.5 1.8-.2-1.7.2-3.2.7-4.6z"/>',
 "sun": '<circle cx="10" cy="10" r="3.4"/><path d="M10 2.4v2M10 15.6v2M2.4 10h2M15.6 10h2M4.6 4.6l1.4 1.4M14 14l1.4 1.4M15.4 4.6 14 6M6 14l-1.4 1.4"/>',
 "warn": '<path d="M10 3.4 17.6 16.6H2.4z"/><path d="M10 8v3.6"/><circle cx="10" cy="14.2" r=".85" fill="currentColor" stroke="none"/>',
 "target": '<circle cx="10" cy="10" r="7"/><circle cx="10" cy="10" r="2.8"/><path d="M10 1.6v3M10 15.4v3M1.6 10h3M15.4 10h3"/>',
 "bell": '<path d="M15 8.4a5 5 0 0 0-10 0c0 4.2-1.6 5-1.6 5h13.2s-1.6-.8-1.6-5"/><path d="M8.4 16.4a2 2 0 0 0 3.2 0"/>',
 "moon": '<path d="M16.6 12.4A6.8 6.8 0 0 1 7.6 3.4 7 7 0 1 0 16.6 12.4z"/>',
 "volume": '<path d="M9.6 4.4 5.8 7.6H3v4.8h2.8l3.8 3.2z"/><path d="M12.8 7.8a3.2 3.2 0 0 1 0 4.4"/><path d="M15 5.4a6.4 6.4 0 0 1 0 9.2"/>',
 "volume_off": '<path d="M9.6 4.4 5.8 7.6H3v4.8h2.8l3.8 3.2z"/><path d="M12.8 8.4l3.6 3.2M16.4 8.4l-3.6 3.2"/>',
 "download": '<path d="M10 3v9.4M6.4 9.2 10 12.8l3.6-3.6"/><path d="M3.6 16.6h12.8"/>',
 "refresh": '<path d="M16.4 10a6.4 6.4 0 1 1-1.9-4.6"/><path d="M16.6 3.4v4.2h-4.2"/>',
 "search": '<circle cx="8.8" cy="8.8" r="5.4"/><path d="M12.8 12.8 16.8 16.8"/>',
 "pause": '<rect x="5.6" y="4.4" width="3" height="11.2" rx="1.2"/><rect x="11.4" y="4.4" width="3" height="11.2" rx="1.2"/>',
 "menu": '<path d="M3.6 6h12.8M3.6 10h12.8M3.6 14h12.8"/>',
 "file": '<path d="M5.4 3.4h5.8l3.4 3.4v9.8H5.4z"/><path d="M11.2 3.4v3.4h3.4"/>',
 "key": '<circle cx="6.6" cy="13.4" r="3.2"/><path d="M8.9 11.1 16 4M13.4 3.4 16.6 6.6M11 5.8 13.6 8.4"/>',
 "rocket": '<path d="M12.2 3.4c3.2.8 4.6 2.2 5.4 5.4-1.4 3-3.6 4.4-5.8 5.2l-2.2-2.2c.8-2.2 2.2-4.4 2.6-8.4z"/><path d="M8 12l-2.2 2.2M5.6 10l-1.8.8.8-2.2M9.4 15.4l-.8 2 2.2-.8"/>',
 "plug": '<path d="M7.4 2.6v3.8M12.6 2.6v3.8"/><path d="M4.8 6.4h10.4v2.4a5.2 5.2 0 0 1-10.4 0z"/><path d="M10 14v3.4"/>',
 "check": '<path d="M4 10.6 8.2 14.8 16 6.6"/>',
 # ── new in v2 (they replace the emoji that used to sit in the chrome) ────
 "close": '<path d="M5.4 5.4 14.6 14.6M14.6 5.4 5.4 14.6"/>',
 "play": '<path d="M6.6 4.2 15.2 10l-8.6 5.8z" fill="currentColor" stroke="none"/>',
 "power": '<path d="M10 2.6v6.2"/><path d="M6.2 4.8a6 6 0 1 0 7.6 0"/>',
 "send": '<path d="M10 16V4.2M5.4 8.6 10 4l4.6 4.6"/>',
 "step": '<path d="M7.4 4.6 13 10l-5.6 5.4"/>',
 "dot": '<circle cx="10" cy="10" r="1.8" fill="currentColor" stroke="none"/>',
 "external": '<path d="M11.4 4.2h4.4v4.4"/><path d="M15.8 4.2 9.4 10.6"/><path d="M15 11.4v3.4a1.6 1.6 0 0 1-1.6 1.6H4.8a1.6 1.6 0 0 1-1.6-1.6V6.2a1.6 1.6 0 0 1 1.6-1.6h3.4"/>',
 "spark": '<path d="M10 2.4 11.9 8.1 17.6 10 11.9 11.9 10 17.6 8.1 11.9 2.4 10 8.1 8.1z" fill="currentColor" stroke="none"/>',
}

HEAD = """/* ═══ Jdive v2 icon family — "Prism": 20x20 grid, 1.6 stroke, geometric ═══
   Every icon is a <symbol> in one hidden sprite; ic() returns a tiny <use>
   reference.  No runtime emoji converter: the source calls ic('name'). */
const ICON_DEFS = {
"""
TAIL = r"""};
let _jiSprite = null;
function jiSprite(){
  if (_jiSprite) return _jiSprite;
  const NS = 'http://www.w3.org/2000/svg';
  const s = document.createElementNS(NS, 'svg');
  s.id = 'ji-sprite';
  s.setAttribute('aria-hidden', 'true');
  s.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  let buf = '';
  for (const k in ICON_DEFS){
    buf += '<symbol id="ji-' + k + '" viewBox="0 0 20 20">' + ICON_DEFS[k] + '</symbol>';
  }
  s.innerHTML = buf;
  document.body.insertBefore(s, document.body.firstChild);
  _jiSprite = s;
  return s;
}
function ic(name, size, extra){
  const n = size || 16;
  if (!ICON_DEFS[name]) name = 'dot';
  return '<svg class="ic-svg' + (extra ? ' ' + extra : '') + '" width="' + n +
    '" height="' + n + '" viewBox="0 0 20 20" fill="none" stroke="currentColor" ' +
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" ' +
    'aria-hidden="true" focusable="false"><use href="#ji-' + name + '"/></svg>';
}
try { document.addEventListener('DOMContentLoaded', jiSprite); } catch (e) {}"""

body = HEAD + "".join("  %s: '%s',\n" % (k, v) for k, v in ICONS.items()) + TAIL

src = open('app.py', encoding='utf-8').read()
start = src.index("/* ═══ Jdive icon set — plain stroke icons, no emoji in the chrome ═══ */")
end = src.index("/* Jdive — swap an icon only when it really changes", start)
src = src[:start] + body + "\n" + src[end:]
src = src.replace("  try { iconifyWatch(); } catch (e) {}\n", "")
open('app.py', 'w', encoding='utf-8').write(src)
print("spliced", len(ICONS), "icons · iconify left:", src.count("iconify"))

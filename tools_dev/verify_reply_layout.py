"""Reply layout: a long multi-block answer must be ONE full-width column.

Before the fix .msg.agent was display:flex (row) and every markdown block
became its own flex item, so a long answer rendered side-by-side as columns.
This measures the real DOM after a real stream+finalise and asserts vertical
stacking, full reading width, and no horizontal overflow.

usage: python3 verify_reply_layout.py [base-url]
"""
import sys
from playwright.sync_api import sync_playwright

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8795").rstrip("/") + "/"
fail, rep = [], {}

LONG = """## Port congestion report

Rotterdam is running **four days** late on Asia–Europe strings, and Lagos is worse. Key points:

- Terminal 2 berth queue is at 9 vessels
- Reefer plugs are at `96%` occupancy
- Inland haulage is the real bottleneck, not the quay

1. Rotterdam — 4 days late
2. Antwerp — 2 days late
3. Lagos (Apapa) — 6 days late

| Lane | Transit | Delay |
|------|---------|-------|
| SHA–RTM | 26 d | +4 |
| RTM–LOS | 22 d | +6 |

> The delay is inland, not on the water.

```json
{"lane": "SHA-RTM", "days": 26, "delay": 4}
```

### What I recommend

Split the Lagos leg onto a feeder and pre-clear the manifests. See [the schedule](https://example.com/schedule) for the rest.

---

That is the whole picture, and it is deliberately long so the layout has to cope with headings, lists, a table, a quote, a code fence, a rule and two paragraphs all in one reply."""

INJECT = """(text) => {
  clearChat();
  handleEvent({type:'run_start'});
  const parts = text.split('\\n');
  for (const p of parts) handleEvent({type:'agent_event', kind:'stream', payload: p});
  handleEvent({type:'final_output', text: text});
  handleEvent({type:'run_end', success:true, tokens:{}});
}"""

MEASURE = """() => {
  const chat = document.getElementById('chat');
  const nodes = [...chat.querySelectorAll('.msg.agent')];
  const node = nodes[nodes.length - 1];
  if (!node) return {error: 'no agent message'};
  /* every visible block that carries text, whatever its nesting depth */
  const blocks = [...node.querySelectorAll('h2,h3,h4,p,ul,ol,table,pre,blockquote,hr')]
      .filter(e => !e.closest('li') || e.tagName === 'LI');
  const kids = [...node.children];
  const rects = blocks.map(e => {
    const r = e.getBoundingClientRect();
    return {tag: e.tagName.toLowerCase(), x: Math.round(r.x), right: Math.round(r.right),
            y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
  });
  /* "columns" = two blocks that start at the same height but sit side by side */
  const cols = [];
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i], b = rects[j];
    if (Math.abs(a.y - b.y) < 6 && Math.abs(a.x - b.x) > 12) cols.push([a.tag, b.tag, a.x, b.x]);
  }
  const xs = [...new Set(rects.map(r => r.x))];
  const cs = getComputedStyle(node);
  return {
    nodes: nodes.length,
    topLevelChildren: kids.map(k => k.className || k.tagName.toLowerCase()),
    flexDir: cs.flexDirection, display: cs.display,
    blocks: rects, blockCount: rects.length,
    distinctLeftEdges: xs, columnPairs: cols,
    nodeW: Math.round(node.getBoundingClientRect().width),
    nodeRight: Math.round(node.getBoundingClientRect().right),
    chatClientW: chat.clientWidth, chatScrollW: chat.scrollWidth,
    chatRight: Math.round(chat.getBoundingClientRect().right),
    docScrollW: document.documentElement.scrollWidth,
    docClientW: document.documentElement.clientWidth,
    bodyH: Math.round(node.getBoundingClientRect().height),
    hasTable: !!node.querySelector('table.md-table'),
    hasPre: !!node.querySelector('pre.md-code'),
    hasQuote: !!node.querySelector('blockquote'),
    hasList: !!node.querySelector('ul li') && !!node.querySelector('ol li'),
    hasRule: !!node.querySelector('hr'),
    bodyWrap: (() => {
      const b = node.querySelector('.msg-body');
      return b ? {ok: true, wrap: getComputedStyle(b).overflowWrap,
                  minW: getComputedStyle(b).minWidth} : {ok: false};
    })(),
    caretOnRow: getComputedStyle(node, '::after').content,
  };
}"""

STREAM_MEASURE = """() => {
  const chat = document.getElementById('chat');
  const nodes = [...chat.querySelectorAll('.msg.agent')];
  const node = nodes[nodes.length - 1];
  if (!node) return {error: 'no streaming node'};
  const b = node.querySelector('.msg-body');
  const a = getComputedStyle(b || node, '::after');
  const r = node.getBoundingClientRect();
  return {nodes: nodes.length, streaming: node.classList.contains('streaming'),
          text: (node.textContent || '').slice(0, 40), bodyOk: !!b,
          w: Math.round(r.width), chatW: chat.clientWidth,
          caretOnRow: getComputedStyle(node, '::after').content,
          caretContent: a.content, caretW: a.width,
          docScrollW: document.documentElement.scrollWidth,
          docClientW: document.documentElement.clientWidth};
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for vp_name, vp in (("wide", {"width": 1280, "height": 900}),
                        ("narrow", {"width": 390, "height": 780})):
        pg = br.new_page(viewport=vp)
        errs, perrs = [], []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perrs.append(str(e)))
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(800)

        for theme in ("dark", "light", "glass"):
            pg.evaluate("(t) => { document.body.classList.remove('light','glass');"
                        " if (t !== 'dark') document.body.classList.add(t); }", theme)
            pg.evaluate(INJECT, LONG)
            pg.wait_for_timeout(220)
            m = pg.evaluate(MEASURE)
            key = "%s/%s" % (vp_name, theme)
            rep[key] = m
            if m.get("error"):
                fail.append("%s: %s" % (key, m["error"])); continue
            if m["columnPairs"]:
                fail.append("%s: %d block(s) laid out side by side as columns: %s"
                            % (key, len(m["columnPairs"]), m["columnPairs"][:4]))
            if m["nodes"] != 1:
                fail.append("%s: %d reply bubbles for one answer (want 1)" % (key, m["nodes"]))
            if m["topLevelChildren"] != ["msg-body"]:
                fail.append("%s: .msg.agent children = %s (want ['msg-body'])" % (key, m["topLevelChildren"]))
            if not m["bodyWrap"]["ok"]:
                fail.append("%s: no .msg-body wrapper" % key)
            elif m["bodyWrap"]["wrap"] != "anywhere" or m["bodyWrap"]["minW"] != "0px":
                fail.append("%s: body wrap/min-width = %s" % (key, m["bodyWrap"]))
            if m["caretOnRow"] != "none":
                fail.append("%s: caret still on the flex row (content=%s)" % (key, m["caretOnRow"]))
            if m["flexDir"] != "row":
                fail.append("%s: agent row flex-direction changed to %s" % (key, m["flexDir"]))
            if len(m["distinctLeftEdges"]) != 1:
                fail.append("%s: blocks start at %d different x positions %s"
                            % (key, len(m["distinctLeftEdges"]), m["distinctLeftEdges"]))
            if m["docScrollW"] > m["docClientW"] + 1:
                fail.append("%s: page overflows horizontally (%s > %s)"
                            % (key, m["docScrollW"], m["docClientW"]))
            if m["nodeRight"] > m["chatRight"] + 2:
                fail.append("%s: bubble sticks out past the chat column (%s > %s)"
                            % (key, m["nodeRight"], m["chatRight"]))
            for need in ("hasTable", "hasPre", "hasQuote", "hasList", "hasRule"):
                if not m[need]:
                    fail.append("%s: markdown lost %s" % (key, need))
            # the body must use the reading width, not a sliver
            widest = max(b["right"] for b in m["blocks"]) - min(b["x"] for b in m["blocks"])
            if widest < m["nodeW"] * 0.55:
                fail.append("%s: content only uses %dpx of a %dpx bubble"
                            % (key, widest, m["nodeW"]))
            rep[key]["contentWidth"] = widest

        # ── streaming state: one node, caret lives inside the body ────────
        pg.evaluate("""() => { clearChat(); handleEvent({type:'run_start'});
          for (let i=0;i<6;i++) handleEvent({type:'agent_event', kind:'stream', payload:'chunk '+i+' some words'});
        }""")
        pg.wait_for_timeout(150)
        s = pg.evaluate(STREAM_MEASURE)
        rep["%s/stream" % vp_name] = s
        if s.get("error"):
            fail.append("%s stream: %s" % (vp_name, s["error"]))
        else:
            if not s["bodyOk"]: fail.append("%s stream: no .msg-body" % vp_name)
            if s["caretOnRow"] != "none":
                fail.append("%s stream: caret on row, not in body" % vp_name)
            if s["nodes"] != 1 or not s["streaming"]:
                fail.append("%s stream: %s nodes / streaming=%s" % (vp_name, s["nodes"], s["streaming"]))
            if s["caretContent"] in ("none", "normal") or s["caretW"] in ("0px", "auto", ""):
                fail.append("%s stream: caret missing (content=%s w=%s)"
                            % (vp_name, s["caretContent"], s["caretW"]))
            if s["docScrollW"] > s["docClientW"] + 1:
                fail.append("%s stream: horizontal overflow %s>%s" % (vp_name, s["docScrollW"], s["docClientW"]))

        # ── a long unbroken token must wrap, not stretch the bubble ───────
        pg.evaluate("""() => { clearChat(); addMsg('agent',
            'url: https://example.com/' + 'a'.repeat(300) + '\\n\\nand a word ' + 'b'.repeat(120)); }""")
        pg.wait_for_timeout(120)
        w = pg.evaluate("""() => { const n = document.querySelector('#chat .msg.agent');
          return {scrollW: document.getElementById('chat').scrollWidth,
                  clientW: document.getElementById('chat').clientWidth,
                  nodeW: Math.round(n.getBoundingClientRect().width)}; }""")
        rep["%s/longtoken" % vp_name] = w
        if w["scrollW"] > w["clientW"] + 1:
            fail.append("%s longtoken: chat scrolls sideways %s>%s" % (vp_name, w["scrollW"], w["clientW"]))

        if errs or perrs:
            fail.append("%s: console %s page %s" % (vp_name, errs[:3], perrs[:3]))
        pg.close()

    # ── the notch shell shows replies too?  (sanity: page still boots clean) ──
    br.close()

print("FAIL", fail)
for k, v in rep.items():
    if isinstance(v, dict) and "blocks" in v:
        print("%-16s blocks=%d edges=%s cols=%s contentW=%s/%s" %
              (k, v["blockCount"], v["distinctLeftEdges"], v["columnPairs"],
               v.get("contentWidth"), v["nodeW"]))
    else:
        print("%-16s %s" % (k, {kk: vv for kk, vv in v.items() if kk != "blocks"} if isinstance(v, dict) else v))
sys.exit(1 if fail else 0)

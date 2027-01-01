"""A REAL model answer (not synthetic) must render as one stacked column.

Sends a prompt that forces headings, a bullet list, a numbered list, a table
and a code fence, waits for the actual reply from the configured provider, then
measures the rendered blocks the same way verify_reply_layout.py does.

usage: python3 verify_real_reply.py [base-url]
"""
import sys, time, json
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8792").rstrip("/")
PROMPT = ("Reply in markdown only, no tools, no preamble. Give a short freight status report: "
          "a ## heading, one paragraph, a 3-item bullet list, a 3-item numbered list, "
          "a markdown table with 3 rows and 2 columns, and a fenced code block with one json line.")
fail, rep = [], {}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1340, "height": 950})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(BASE + "/", wait_until="load")
    pg.wait_for_timeout(2000)
    before = pg.evaluate("() => document.querySelectorAll('#chat .msg.agent').length")

    pg.click("#input"); pg.fill("#input", PROMPT); pg.click("#send")
    t0, text = time.time(), ""
    for _ in range(180):
        pg.wait_for_timeout(1000)
        st = pg.evaluate("""(n) => { const m = document.querySelectorAll('#chat .msg.agent');
          const last = m.length > n ? m[m.length - 1] : null;
          return {n: m.length, text: last ? last.innerText : '',
                  streaming: last ? last.classList.contains('streaming') : false,
                  running: (typeof isRunning !== 'undefined') ? isRunning : false}; }""", before)
        if st["n"] > before and not st["streaming"] and not st["running"] and st["text"].strip():
            text = st["text"]; break
    rep["seconds"] = round(time.time() - t0, 1)
    rep["reply_chars"] = len(text)
    if not text.strip():
        fail.append("no reply arrived in 180s")
    else:
        m = pg.evaluate("""() => {
          const chat = document.getElementById('chat');
          const node = [...chat.querySelectorAll('.msg.agent')].pop();
          const body = node.querySelector('.msg-body');
          const blocks = [...node.querySelectorAll('h2,h3,h4,p,ul,ol,table,pre,blockquote,hr')];
          const rects = blocks.map(e => { const r = e.getBoundingClientRect();
            return {tag: e.tagName.toLowerCase(), x: Math.round(r.x), y: Math.round(r.y),
                    right: Math.round(r.right), h: Math.round(r.height)}; });
          const cols = [];
          for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++)
            if (Math.abs(rects[i].y - rects[j].y) < 6 && Math.abs(rects[i].x - rects[j].x) > 12)
              cols.push([rects[i].tag, rects[j].tag, rects[i].x, rects[j].x]);
          return {wrapped: !!body, children: [...node.children].map(c => c.className),
                  blocks: rects.length, tags: rects.map(r => r.tag),
                  edges: [...new Set(rects.map(r => r.x))], cols: cols,
                  nodeW: Math.round(node.getBoundingClientRect().width),
                  nodeH: Math.round(node.getBoundingClientRect().height),
                  contentW: Math.round(Math.max(...rects.map(r => r.right)) -
                                       Math.min(...rects.map(r => r.x))),
                  table: !!node.querySelector('table.md-table'),
                  pre: !!node.querySelector('pre.md-code'),
                  ul: !!node.querySelector('ul li'), ol: !!node.querySelector('ol li'),
                  chatScrollW: chat.scrollWidth, chatClientW: chat.clientWidth,
                  docScrollW: document.documentElement.scrollWidth,
                  docClientW: document.documentElement.clientWidth};
        }""")
        rep["layout"] = m
        if not m["wrapped"]: fail.append("reply has no .msg-body wrapper")
        if m["children"] != ["msg-body"]: fail.append("children = %s" % m["children"])
        if m["cols"]: fail.append("%d block(s) side by side: %s" % (len(m["cols"]), m["cols"][:4]))
        if len(m["edges"]) != 1: fail.append("blocks start at %s" % m["edges"])
        if m["docScrollW"] > m["docClientW"] + 1:
            fail.append("page scrolls sideways %s>%s" % (m["docScrollW"], m["docClientW"]))
        if m["chatScrollW"] > m["chatClientW"] + 1:
            fail.append("chat scrolls sideways %s>%s" % (m["chatScrollW"], m["chatClientW"]))
        for k in ("table", "pre", "ul", "ol"):
            if not m[k]: fail.append("model reply had no %s (prompt asked for it)" % k)
        pg.locator("#chat .msg.agent").last.screenshot(path="/tmp/real_reply.png")
        if errs or perrs: fail.append("console %s page %s" % (errs[:3], perrs[:3]))
    b.close()

print(json.dumps(rep, indent=1)[:1200])
print("FAIL", fail)
sys.exit(1 if fail else 0)

"""Playwright check: markdown, single-node streaming, local chart + diagram."""
import json, sys
from playwright.sync_api import sync_playwright

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8792").rstrip("/") + "/"
rep, fail = {}, []

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errs, perrs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perrs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(900)

    # ── markdown ──────────────────────────────────────────────────────────
    rep["md"] = pg.evaluate("""() => {
      const out = md('**bold** and `code` and *em*\\n\\n- one\\n- two\\n\\n```js\\nlet x = 1 < 2;\\n```\\n\\n[link](https://example.com)');
      return {html: out.slice(0, 400), strong: out.includes('<strong>bold</strong>'),
              code: out.includes('md-ic'), ul: out.includes('<ul><li>one</li>'),
              pre: out.includes('md-code'), li: out.includes('&lt;') === false,
              link: out.includes('href="https://example.com"')};
    }""")
    m = rep["md"]
    if not (m["strong"] and m["code"] and m["ul"] and m["pre"] and m["link"]):
        fail.append("markdown pieces missing: %s" % m)

    rep["md_xss"] = pg.evaluate("""() => {
      const a = md('<img src=x onerror=alert(1)>');
      const b = md('[x](javascript:alert(1))');
      return {a, b, safe: !/<img/i.test(a) && !/href="javascript/i.test(b)};
    }""")
    if not rep["md_xss"]["safe"]: fail.append("markdown is not safe: %s" % rep["md_xss"])

    # ── streaming: many chunks, one bubble ────────────────────────────────
    pg.evaluate("""() => {
      clearChat();
      handleEvent({type:'run_start'});
      for (let i = 0; i < 12; i++) handleEvent({type:'agent_event', kind:'stream',
        payload: (i ? '\\n' : '') + 'line ' + i});
      handleEvent({type:'final_output', text: '**Done.**\\n\\n- a\\n- b'});
      handleEvent({type:'run_end', success:true, tokens:{}});
    }""")
    pg.wait_for_timeout(300)
    rep["stream"] = pg.evaluate("""() => {
      const nodes = [...document.querySelectorAll('#chat .msg.agent')];
      return {count: nodes.length, last: nodes.length ? nodes[nodes.length-1].innerHTML.slice(0,120) : '',
              hasStrong: nodes.length ? nodes[nodes.length-1].querySelectorAll('strong').length : 0,
              raw: nodes.length ? (nodes[nodes.length-1].dataset.raw||'').slice(0,30) : ''};
    }""")
    if rep["stream"]["count"] != 1: fail.append("streaming made %s bubbles (want 1)" % rep["stream"]["count"])
    if not rep["stream"]["hasStrong"]: fail.append("final answer not rendered as markdown")

    # ── charts (local renderer) ───────────────────────────────────────────
    rep["charts"] = pg.evaluate("""() => {
      const res = {};
      const types = [['bar',{labels:['a','b','c'],datasets:[{label:'s',data:[3,1,4]}]}],
                     ['line',{labels:['a','b','c'],datasets:[{label:'s',data:[3,1,4]}]}],
                     ['pie',{labels:['a','b'],datasets:[{data:[3,1]}]}],
                     ['doughnut',{labels:['a','b'],datasets:[{data:[3,1]}]}],
                     ['radar',{labels:['a','b','c'],datasets:[{label:'s',data:[3,1,4]}]}],
                     ['scatter',{datasets:[{label:'s',data:[[1,2],[3,4]]}]}]];
      types.forEach(([t, data]) => {
        const d = document.createElement('div'); d.style.width='600px';
        document.body.appendChild(d);
        avChart(d, {type:t, data:data});
        res[t] = {svg: !!d.querySelector('svg'), marks: d.querySelectorAll('path,rect,circle,polygon').length};
        d.remove();
      });
      return res;
    }""")
    for t, v in rep["charts"].items():
        if not v["svg"] or v["marks"] < 2:
            fail.append("chart %s did not render (%s)" % (t, v))
    if any("Chart" in e for e in errs): fail.append("chart console error: %s" % errs)

    # ── diagrams: flowchart + graceful fallback ───────────────────────────
    rep["diagram"] = pg.evaluate("""() => {
      const d = document.createElement('div'); d.style.width='600px';
      document.body.appendChild(d);
      avDiagram(d, 'flowchart TD\\n  A[Start] --> B{Check}\\n  B -->|yes| C[Ship]\\n  B -->|no| D[Retry]');
      const flow = {svg: !!d.querySelector('svg'), nodes: d.querySelectorAll('.dg-node').length,
                    edges: d.querySelectorAll('.dg-edge').length,
                    labels: [...d.querySelectorAll('.dg-label')].map(t => t.textContent)};
      const e = document.createElement('div'); document.body.appendChild(e);
      avDiagram(e, 'sequenceDiagram\\n  Alice->>Bob: hi');
      const fb = {pre: !!e.querySelector('.dg-src'), svg: !!e.querySelector('svg'),
                  note: (e.querySelector('.viz-note')||{}).textContent||''};
      d.remove(); e.remove();
      return {flow, fallback: fb};
    }""")
    d = rep["diagram"]
    if d["flow"]["nodes"] != 4: fail.append("flowchart nodes = %s" % d["flow"]["nodes"])
    if d["flow"]["edges"] < 3: fail.append("flowchart edges = %s" % d["flow"]["edges"])
    if not d["fallback"]["pre"]: fail.append("diagram fallback missing")

    # ── visuals inside the transcript (addVisual) ─────────────────────────
    pg.evaluate("""() => { addVisual({id:'t1', type:'chart', chart_type:'bar', title:'T',
        data:{labels:['x','y'], datasets:[{label:'v', data:[1,2]}]}}); }""")
    pg.wait_for_timeout(200)
    rep["addVisual"] = pg.evaluate("""() => {
      const el = document.querySelector('.msg.visual');
      return {has: !!el, svg: el ? !!el.querySelector('svg') : false,
              legend: el ? el.querySelectorAll('.viz-legend span').length : 0};
    }""")
    if not rep["addVisual"]["svg"]: fail.append("addVisual chart did not render")

    rep["console_errors"] = errs
    rep["page_errors"] = perrs
    if perrs: fail.append("page errors: %s" % perrs)
    b.close()

rep["FAIL"] = fail
print(json.dumps(rep, indent=1)[:3000])
sys.exit(1 if fail else 0)

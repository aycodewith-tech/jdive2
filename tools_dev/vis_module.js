/* ═══ Jdive v2 inline visuals — chart + diagram, no CDN, no network ═══════
   Chart.js and Mermaid used to be pulled from jsdelivr in <head>: ~1 MB that
   blocked first paint, loaded even when no visual was ever produced, and
   failed silently offline.  These two renderers are local, synchronous and
   theme-aware (they read the same CSS variables as everything else).
   Charts: bar · line · area · pie · doughnut · radar · scatter.
   Diagrams: mermaid flowchart/graph (TD, TB, LR) — anything else falls back
   to a legible source block instead of a blank box.                        */

const JD = {
  palette: ['--primary', '--accent', '--info', '--success', '--warning', '--danger'],
  color(i) {
    const v = getComputedStyle(document.body).getPropertyValue(
      this.palette[i % this.palette.length]).trim();
    return v || '#4d6bfe';
  },
  size(host, h) {
    const w = Math.max(320, Math.round((host.clientWidth || 620) - 2));
    return [w, h || 300];
  },
  esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g,
      c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  },
  num(v) {
    const n = Number(v);
    if (!isFinite(n)) return '';
    if (Math.abs(n) >= 1e9) return (n / 1e9).toFixed(1) + 'B';
    if (Math.abs(n) >= 1e6) return (n / 1e6).toFixed(1) + 'M';
    if (Math.abs(n) >= 1e3) return (n / 1e3).toFixed(1) + 'K';
    return String(Math.round(n * 100) / 100);
  },

  /* ── charts ─────────────────────────────────────────────────────────── */
  chart(host, cfg) {
    cfg = cfg || {};
    const type = String(cfg.type || 'bar').replace('doughnut', 'doughnut');
    const data = cfg.data || {};
    const labels = (data.labels || []).map(String);
    const ds = (data.datasets || []).filter(Boolean);
    if (!ds.length) { host.innerHTML = '<p class="viz-empty">No data.</p>'; return; }
    if (type === 'pie' || type === 'doughnut') return this.pie(host, ds[0], labels, type === 'doughnut');
    if (type === 'radar') return this.radar(host, ds, labels);
    if (type === 'scatter') return this.scatter(host, ds);
    return this.xy(host, ds, labels, type === 'line' || type === 'area');
  },

  frame(host, w, h, inner) {
    host.innerHTML = '<svg class="viz-svg" viewBox="0 0 ' + w + ' ' + h + '" width="100%" ' +
      'height="' + h + '" role="img">' + inner + '</svg>';
  },

  legend(items) {
    if (items.length < 2) return '';
    return '<div class="viz-legend">' + items.map((it, i) =>
      '<span><i style="background:' + it.color + '"></i>' + this.esc(it.label) + '</span>').join('') + '</div>';
  },

  xy(host, ds, labels, isLine) {
    const w = 640, h = 300, L = 52, R = 14, T = 14, B = 42;
    const n = Math.max(labels.length, ...ds.map(d => (d.data || []).length), 1);
    let max = -Infinity, min = Infinity;
    ds.forEach(d => (d.data || []).forEach(v => {
      const x = Number(v); if (isFinite(x)) { max = Math.max(max, x); min = Math.min(min, x); }
    }));
    if (!isFinite(max)) { max = 1; min = 0; }
    if (min > 0) min = 0;
    if (max === min) max = min + 1;
    const pad = (max - min) * 0.08; max += pad;
    const X = i => L + (i + 0.5) * ((w - L - R) / n);
    const Y = v => T + (h - T - B) * (1 - (Number(v) - min) / (max - min));
    const band = (w - L - R) / n;
    let s = '';
    for (let g = 0; g <= 4; g++) {
      const val = min + (max - min) * g / 4, y = Y(val);
      s += '<line class="viz-grid" x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (w - R) +
           '" y2="' + y.toFixed(1) + '"/>' +
           '<text class="viz-tick" x="' + (L - 8) + '" y="' + (y + 4).toFixed(1) +
           '" text-anchor="end">' + this.num(val) + '</text>';
    }
    labels.forEach((lb, i) => {
      if (n > 14 && i % 2) return;
      s += '<text class="viz-tick" x="' + X(i).toFixed(1) + '" y="' + (h - B + 18) +
           '" text-anchor="middle">' + this.esc(String(lb).slice(0, 12)) + '</text>';
    });
    s += '<line class="viz-axis" x1="' + L + '" y1="' + (h - B) + '" x2="' + (w - R) +
         '" y2="' + (h - B) + '"/>';
    const items = [];
    ds.forEach((d, di) => {
      const col = d.borderColor || d.backgroundColor || this.color(di);
      const fill = (typeof d.backgroundColor === 'string') ? d.backgroundColor : col;
      items.push({label: d.label || ('Series ' + (di + 1)), color: col});
      const vals = d.data || [];
      if (isLine) {
        let path = '', area = '', pen = false;
        vals.forEach((v, i) => {
          if (v === null || v === undefined) { pen = false; return; }
          const px = X(i).toFixed(1), py = Y(v).toFixed(1);
          path += (pen ? 'L' : 'M') + px + ' ' + py + ' ';
          if (!pen) area += 'M' + px + ' ' + (h - B) + ' L' + px + ' ' + py + ' ';
          else area += 'L' + px + ' ' + py + ' ';
          pen = true;
        });
        if (area) s += '<path class="viz-area" d="' + area + 'L' + X(vals.length - 1).toFixed(1) +
                       ' ' + (h - B) + ' Z" style="fill:' + fill + ';opacity:.14"/>';
        s += '<path class="viz-line" d="' + path +
             '" style="stroke:' + col + '"/>';
        vals.forEach((v, i) => {
          if (v === null || v === undefined) return;
          s += '<circle class="viz-dot" cx="' + X(i).toFixed(1) + '" cy="' + Y(v).toFixed(1) +
               '" r="3" style="fill:' + col + '"/>';
        });
      } else {
        const bw = Math.max(3, (band / ds.length) * 0.62);
        vals.forEach((v, i) => {
          const x = X(i) - (band / ds.length) * (ds.length - 1) / 2 + (di - (ds.length - 1) / 2) * (band / ds.length);
          const y = Y(v), y0 = Y(Math.max(min, 0));
          s += '<rect class="viz-bar" x="' + (x - bw / 2).toFixed(1) + '" y="' + Math.min(y, y0).toFixed(1) +
               '" width="' + bw.toFixed(1) + '" height="' + Math.max(1, Math.abs(y0 - y)).toFixed(1) +
               '" rx="3" style="fill:' + col + '"/>';
        });
      }
    });
    this.frame(host, w, h, s);
    host.insertAdjacentHTML('beforeend', this.legend(items));
  },

  pie(host, d, labels, hole) {
    const w = 640, h = 300, cx = w / 2, cy = h / 2, r = 104, r0 = hole ? r * 0.56 : 0;
    const vals = (d.data || []).map(v => Number(v) || 0);
    const total = vals.reduce((a, b) => a + b, 0) || 1;
    let a0 = -Math.PI / 2, s = '', items = [];
    vals.forEach((v, i) => {
      const a1 = a0 + (v / total) * Math.PI * 2;
      const col = (Array.isArray(d.backgroundColor) ? d.backgroundColor[i] : null) || this.color(i);
      items.push({label: labels[i] || ('#' + (i + 1)), color: col});
      const big = (a1 - a0) > Math.PI ? 1 : 0;
      const x0 = cx + r * Math.cos(a0), y0 = cy + r * Math.sin(a0);
      const x1 = cx + r * Math.cos(a1), y1 = cy + r * Math.sin(a1);
      let p = 'M' + x0.toFixed(1) + ' ' + y0.toFixed(1) +
              ' A' + r + ' ' + r + ' 0 ' + big + ' 1 ' + x1.toFixed(1) + ' ' + y1.toFixed(1);
      if (r0) {
        const x2 = cx + r0 * Math.cos(a1), y2 = cy + r0 * Math.sin(a1);
        const x3 = cx + r0 * Math.cos(a0), y3 = cy + r0 * Math.sin(a0);
        p += ' L' + x2.toFixed(1) + ' ' + y2.toFixed(1) +
             ' A' + r0 + ' ' + r0 + ' 0 ' + big + ' 0 ' + x3.toFixed(1) + ' ' + y3.toFixed(1) + ' Z';
      } else {
        p += ' L' + cx + ' ' + cy + ' Z';
      }
      s += '<path d="' + p + '" style="fill:' + col + ';stroke:var(--surface);stroke-width:2"/>';
      if (v / total > 0.06) {
        const am = (a0 + a1) / 2, rr = r0 ? (r + r0) / 2 : r * 0.68;
        s += '<text class="viz-slice" x="' + (cx + rr * Math.cos(am)).toFixed(1) + '" y="' +
             (cy + rr * Math.sin(am) + 4).toFixed(1) + '" text-anchor="middle">' +
             Math.round(v / total * 100) + '%</text>';
      }
      a0 = a1;
    });
    this.frame(host, w, h, s);
    host.insertAdjacentHTML('beforeend', this.legend(items));
  },

  radar(host, ds, labels) {
    const w = 640, h = 300, cx = w / 2, cy = h / 2, r = 108;
    const n = Math.max(labels.length, 1);
    let max = 1;
    ds.forEach(d => (d.data || []).forEach(v => { max = Math.max(max, Number(v) || 0); }));
    const pt = (i, v) => {
      const a = -Math.PI / 2 + (i / n) * Math.PI * 2, rr = r * (Number(v) || 0) / max;
      return [(cx + rr * Math.cos(a)).toFixed(1), (cy + rr * Math.sin(a)).toFixed(1)];
    };
    let s = '';
    for (let g = 1; g <= 4; g++) {
      const pts = [];
      for (let i = 0; i < n; i++) pts.push(pt(i, max * g / 4).join(','));
      s += '<polygon class="viz-grid" points="' + pts.join(' ') + '"/>';
    }
    for (let i = 0; i < n; i++) {
      const [x, y] = pt(i, max);
      s += '<line class="viz-grid" x1="' + cx + '" y1="' + cy + '" x2="' + x + '" y2="' + y + '"/>';
      const lx = cx + (r + 22) * Math.cos(-Math.PI / 2 + (i / n) * Math.PI * 2);
      const ly = cy + (r + 22) * Math.sin(-Math.PI / 2 + (i / n) * Math.PI * 2);
      s += '<text class="viz-tick" x="' + lx.toFixed(1) + '" y="' + (ly + 4).toFixed(1) +
           '" text-anchor="middle">' + this.esc(String(labels[i] || '').slice(0, 12)) + '</text>';
    }
    const items = [];
    ds.forEach((d, di) => {
      const col = d.borderColor || d.backgroundColor || this.color(di);
      items.push({label: d.label || ('Series ' + (di + 1)), color: col});
      const pts = (d.data || []).map((v, i) => pt(i, v).join(',')).join(' ');
      s += '<polygon points="' + pts + '" style="fill:' + col + ';fill-opacity:.18;stroke:' + col +
           ';stroke-width:2"/>';
    });
    this.frame(host, w, h, s);
    host.insertAdjacentHTML('beforeend', this.legend(items));
  },

  scatter(host, ds) {
    const w = 640, h = 300, L = 52, R = 14, T = 14, B = 42;
    let xs = [], ys = [];
    ds.forEach(d => (d.data || []).forEach(p => {
      const x = Array.isArray(p) ? Number(p[0]) : Number(p.x);
      const y = Array.isArray(p) ? Number(p[1]) : Number(p.y);
      if (isFinite(x) && isFinite(y)) { xs.push(x); ys.push(y); }
    }));
    if (!xs.length) { host.innerHTML = '<p class="viz-empty">No points.</p>'; return; }
    const x0 = Math.min(...xs), x1 = Math.max(...xs) || x0 + 1;
    const y0 = Math.min(...ys), y1 = Math.max(...ys) || y0 + 1;
    const X = v => L + (w - L - R) * (v - x0) / (x1 - x0 || 1);
    const Y = v => T + (h - T - B) * (1 - (v - y0) / (y1 - y0 || 1));
    let s = '';
    for (let g = 0; g <= 4; g++) {
      const val = y0 + (y1 - y0) * g / 4, y = Y(val);
      s += '<line class="viz-grid" x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (w - R) +
           '" y2="' + y.toFixed(1) + '"/><text class="viz-tick" x="' + (L - 8) + '" y="' +
           (y + 4).toFixed(1) + '" text-anchor="end">' + this.num(val) + '</text>';
    }
    for (let g = 0; g <= 4; g++) {
      const val = x0 + (x1 - x0) * g / 4;
      s += '<text class="viz-tick" x="' + X(val).toFixed(1) + '" y="' + (h - B + 18) +
           '" text-anchor="middle">' + this.num(val) + '</text>';
    }
    const items = [];
    ds.forEach((d, di) => {
      const col = d.backgroundColor || d.borderColor || this.color(di);
      items.push({label: d.label || ('Series ' + (di + 1)), color: col});
      (d.data || []).forEach(p => {
        const x = Array.isArray(p) ? Number(p[0]) : Number(p.x);
        const y = Array.isArray(p) ? Number(p[1]) : Number(p.y);
        if (!isFinite(x) || !isFinite(y)) return;
        s += '<circle cx="' + X(x).toFixed(1) + '" cy="' + Y(y).toFixed(1) +
             '" r="4" style="fill:' + col + ';opacity:.85"/>';
      });
    });
    this.frame(host, w, h, s);
    host.insertAdjacentHTML('beforeend', this.legend(items));
  },

  /* ── diagrams: mermaid flowchart / graph, laid out locally ──────────── */
  diagram(host, src) {
    const text = String(src || '').trim();
    const lines = text.split(/\r?\n/).map(l => l.trim()).filter(l => l && !l.startsWith('%%'));
    const head = lines[0] || '';
    const m = /^(flowchart|graph)\s+(TD|TB|BT|LR|RL)?/i.exec(head);
    if (!m) return this.diagramFallback(host, text, 'this diagram type');
    const dir = (m[2] || 'TD').toUpperCase();
    const LR = dir === 'LR' || dir === 'RL';

    const nodes = new Map(), edges = [];
    const idOf = raw => (raw || '').trim();
    function node(raw) {
      let s = raw.trim(), id = s, label = s, shape = 'rect';
      const mm = /^([A-Za-z0-9_\-]+)\s*(\(\((.*)\)\)|\[(.*)\]|\{(.*)\}|\((.*)\)|>(.*)\])/.exec(s);
      if (mm) {
        id = mm[1];
        label = mm[3] || mm[4] || mm[5] || mm[6] || mm[7] || id;
        shape = mm[2].startsWith('((') ? 'circle' : mm[2].startsWith('{') ? 'diamond'
              : mm[2].startsWith('(') ? 'round' : 'rect';
        label = label.replace(/^"|"$/g, '');
      }
      if (!nodes.has(id)) nodes.set(id, {id, label, shape, rank: 0});
      return id;
    }
    for (let i = 1; i < lines.length; i++) {
      let ln = lines[i];
      if (/^subgraph\b/i.test(ln) || /^end$/i.test(ln) || /^classDef\b/i.test(ln) ||
          /^class\b/i.test(ln) || /^style\b/i.test(ln) || /^click\b/i.test(ln)) continue;
      /* split on the arrows, keeping the labels:  A -->|yes| B --> C */
      const parts = ln.split(/\s*(-->|---|-\.->|==>|--\s|--x|--o)\s*/);
      if (parts.length === 1) { node(ln); continue; }
      let prev = null;
      for (let k = 0; k < parts.length; k++) {
        let seg = (parts[k] || '').trim();
        const isArrow = /^(-->|---|-\.->|==>|--x|--o|--)$/.test(seg) || /^--\s/.test(seg);
        if (isArrow) continue;
        seg = seg.replace(/^\|[^|]*\|\s*/, '').replace(/\|[^|]*\|$/, '').trim();
        if (!seg) continue;
        const id = node(seg);
        if (prev !== null && prev !== id) edges.push([prev, id]);
        prev = id;
      }
    }
    if (!nodes.size) return this.diagramFallback(host, text, 'this diagram');

    /* layered layout: longest path from the sources */
    const indeg = new Map(), adj = new Map();
    nodes.forEach((_, id) => { indeg.set(id, 0); adj.set(id, []); });
    edges.forEach(([a, b]) => { adj.get(a).push(b); indeg.set(b, (indeg.get(b) || 0) + 1); });
    let frontier = [...nodes.keys()].filter(id => !indeg.get(id));
    if (!frontier.length) frontier = [nodes.keys().next().value];
    const seen = new Set();
    let rank = 0;
    while (frontier.length) {
      const next = [];
      frontier.forEach(id => {
        if (seen.has(id)) return;
        seen.add(id);
        nodes.get(id).rank = rank;
        (adj.get(id) || []).forEach(n => { if (!seen.has(n)) next.push(n); });
      });
      frontier = [...new Set(next)];
      rank++;
      if (rank > 40) break;
    }
    nodes.forEach(n => { if (!seen.has(n.id)) n.rank = 0; });

    const layers = new Map();
    nodes.forEach(n => {
      if (!layers.has(n.rank)) layers.set(n.rank, []);
      layers.get(n.rank).push(n);
    });
    const NW = 132, NH = 42, GX = 74, GY = 26;
    const maxInLayer = Math.max(...[...layers.values()].map(a => a.length));
    const W = LR ? (layers.size * (NW + GX) + GX)
                 : (maxInLayer * (NW + 34) + 40);
    const H = LR ? (maxInLayer * (NH + GY) + GY + 20)
                 : (layers.size * (NH + GY) + GY + 20);
    const W2 = Math.max(360, W), H2 = Math.max(120, H);
    const pos = new Map();
    layers.forEach((arr, r) => {
      arr.forEach((n, i) => {
        const total = arr.length;
        if (LR) pos.set(n.id, {x: GX + r * (NW + GX), y: (H2 / (total + 1)) * (i + 1) - NH / 2});
        else pos.set(n.id, {x: (W2 / (total + 1)) * (i + 1) - NW / 2, y: GY + r * (NH + GY)});
      });
    });

    let s = '<defs><marker id="jd-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" ' +
            'markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" ' +
            'fill="var(--dim2)"/></marker></defs>';
    edges.forEach(([a, b]) => {
      const p = pos.get(a), q = pos.get(b);
      if (!p || !q) return;
      const x1 = p.x + NW / 2, y1 = p.y + NH / 2, x2 = q.x + NW / 2, y2 = q.y + NH / 2;
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      const d = LR ? 'M' + x1 + ' ' + y1 + ' C' + mx + ' ' + y1 + ' ' + mx + ' ' + y2 + ' ' + x2 + ' ' + y2
                   : 'M' + x1 + ' ' + y1 + ' C' + x1 + ' ' + my + ' ' + x2 + ' ' + my + ' ' + x2 + ' ' + y2;
      s += '<path class="dg-edge" d="' + d + '" marker-end="url(#jd-arrow)"/>';
    });
    nodes.forEach(n => {
      const p = pos.get(n.id);
      const label = this.esc(String(n.label).slice(0, 22));
      if (n.shape === 'diamond') {
        s += '<polygon class="dg-node" points="' +
             [[p.x + NW / 2, p.y], [p.x + NW, p.y + NH / 2], [p.x + NW / 2, p.y + NH], [p.x, p.y + NH / 2]]
               .map(a => a.join(',')).join(' ') + '"/>';
      } else {
        const r = n.shape === 'circle' ? NH / 2 : n.shape === 'round' ? 16 : 8;
        s += '<rect class="dg-node" x="' + p.x + '" y="' + p.y + '" width="' + NW +
             '" height="' + NH + '" rx="' + r + '"/>';
      }
      s += '<text class="dg-label" x="' + (p.x + NW / 2) + '" y="' + (p.y + NH / 2 + 4) +
           '" text-anchor="middle">' + label + '</text>';
    });
    host.innerHTML = '<svg class="viz-svg dg-svg" viewBox="0 0 ' + W2 + ' ' + H2 +
      '" width="100%" height="' + Math.min(520, H2) + '" role="img">' + s + '</svg>';
  },

  diagramFallback(host, text, what) {
    host.innerHTML = '<pre class="dg-src">' + this.esc(text) + '</pre>' +
      '<p class="viz-note">' + this.esc(what) + ' is shown as source — the local ' +
      'renderer lays out flowcharts and graphs only.</p>';
  }
};

/* avChart / avDiagram — called by addVisual() */
function avChart(el, cfg) { try { JD.chart(el, cfg); } catch (e) { el.innerHTML =
  '<p class="viz-empty">Chart error: ' + esc(e.message) + '</p>'; } }
function avDiagram(el, src) { try { JD.diagram(el, src); } catch (e) {
  JD.diagramFallback(el, src, 'This diagram'); } }

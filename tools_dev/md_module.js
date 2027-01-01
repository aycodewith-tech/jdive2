/* ═══ Jdive v2 markdown + streaming ══════════════════════════════════════
   The old addMsg() set textContent, so **bold**, `code`, lists and fenced
   blocks rendered literally.  `md()` is a small, safe renderer: it escapes
   first, then converts; only http(s) links are allowed, so nothing that
   arrives from a model can inject markup.                                  */

function mdInline(t) {
  let s = esc(t);
  s = s.replace(/`([^`\n]+)`/g, '<code class="md-ic">$1</code>');
  s = s.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/__([^_\n]+)__/g, '<strong>$1</strong>');
  s = s.replace(/(^|[\s(])\*([^*\n]+)\*/g, '$1<em>$2</em>');
  s = s.replace(/\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g,
    '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  return s;
}

function md(src) {
  let s = String(src == null ? '' : src).replace(/\r\n/g, '\n');
  const fences = [];
  s = s.replace(/```([A-Za-z0-9_+-]*)\n?([\s\S]*?)```/g, function (m, lang, code) {
    fences.push('<pre class="md-code"' + (lang ? ' data-lang="' + esc(lang) + '"' : '') +
                '><code>' + esc(code.replace(/\n$/, '')) + '</code></pre>');
    return '\u0000' + (fences.length - 1) + '\u0000';
  });
  const lines = s.split('\n');
  const out = [];
  let para = [], list = null;
  function flushPara() {
    if (para.length) { out.push('<p>' + para.map(mdInline).join('<br>') + '</p>'); para = []; }
  }
  function flushList() {
    if (list) { out.push('<' + list.t + '>' + list.items.map(
      it => '<li>' + mdInline(it) + '</li>').join('') + '</' + list.t + '>'); list = null; }
  }
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i], t = ln.trim();
    const fence = /^\u0000(\d+)\u0000$/.exec(t);
    if (fence) { flushPara(); flushList(); out.push(fences[Number(fence[1])]); continue; }
    if (!t) { flushPara(); flushList(); continue; }
    let m;
    if ((m = /^(#{1,6})\s+(.*)$/.exec(t))) {
      flushPara(); flushList();
      const lv = Math.min(4, m[1].length + 1);
      out.push('<h' + lv + '>' + mdInline(m[2]) + '</h' + lv + '>');
      continue;
    }
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(t)) { flushPara(); flushList(); out.push('<hr>'); continue; }
    if ((m = /^&gt;\s?(.*)$/.exec(esc(t))) || (m = /^>\s?(.*)$/.exec(t))) {
      flushPara(); flushList();
      out.push('<blockquote>' + mdInline(m[1]) + '</blockquote>');
      continue;
    }
    if ((m = /^[-*+]\s+(.*)$/.exec(t))) {
      flushPara();
      if (!list || list.t !== 'ul') { flushList(); list = {t: 'ul', items: []}; }
      list.items.push(m[1]); continue;
    }
    if ((m = /^\d+[.)]\s+(.*)$/.exec(t))) {
      flushPara();
      if (!list || list.t !== 'ol') { flushList(); list = {t: 'ol', items: []}; }
      list.items.push(m[1]); continue;
    }
    if (/^\|.*\|$/.test(t) && i + 1 < lines.length && /^\|[\s:|-]+\|$/.test(lines[i + 1].trim())) {
      flushPara(); flushList();
      const head = t.slice(1, -1).split('|').map(c => mdInline(c.trim()));
      i++; const rows = [];
      i++;
      while (i < lines.length && /^\|.*\|$/.test(lines[i].trim())) {
        rows.push(lines[i].trim().slice(1, -1).split('|').map(c => mdInline(c.trim())));
        i++;
      }
      i--;
      out.push('<table class="md-table"><thead><tr><th>' + head.join('</th><th>') +
        '</th></tr></thead><tbody>' + rows.map(r => '<tr><td>' + r.join('</td><td>') +
        '</td></tr>').join('') + '</tbody></table>');
      continue;
    }
    flushList();
    para.push(t);
  }
  flushPara(); flushList();
  return out.join('');
}

/* ── streaming into ONE bubble ───────────────────────────────────────────
   Every chunk used to create a new .msg.agent node with its own slide-in
   animation.  Now the run keeps one node, appends to it, and only commits
   the markdown when the answer is final.                                  */
let streamNode = null, streamBuf = '';

function streamReset() {
  streamNode = null; streamBuf = '';
  const c = $('chat'); if (c) c.classList.remove('streaming');
}

function streamPush(chunk) {
  const c = $('chat');
  if (!streamNode || !streamNode.isConnected) {
    streamNode = addMsg('agent', '', 'streaming');
    streamNode.dataset.raw = '';
    streamBuf = '';
    c.classList.add('streaming');
    streamNode.style.animation = 'none';         /* created once, grows in place */
  }
  streamBuf += (streamBuf && !/\n$/.test(streamBuf) ? '\n' : '') + chunk;
  streamNode.textContent = streamBuf;
  streamNode.dataset.raw = streamBuf;
  if (nearBottom()) c.scrollTop = c.scrollHeight;
}

function streamCommit(finalText) {
  const c = $('chat');
  if (streamNode && streamNode.isConnected) {
    streamNode.innerHTML = md(finalText);
    streamNode.dataset.raw = finalText;
    streamNode.classList.remove('streaming');
    streamNode.classList.add('done');
    if (nearBottom()) c.scrollTop = c.scrollHeight;
    try { if (voiceMode && voiceSettings.auto_speak) speakReply(finalText); } catch (e) {}
    streamReset();
    return true;
  }
  streamReset();
  return false;
}

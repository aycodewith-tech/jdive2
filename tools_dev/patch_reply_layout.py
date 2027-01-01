"""Fix: a long reply rendered as side-by-side columns.

.msg.agent is display:flex (row) because of the ::before avatar.  addMsg()
put the markdown straight into that node, so every block (p, ul, table, pre)
became its own flex item and they all sat in a row.  Wrapping the content in
one .msg-body child makes the flex row have exactly two items: avatar + body.
"""
import re, sys, pathlib

P = pathlib.Path(__file__).resolve().parent.parent / "app.py"
s = P.read_text()
orig = s
applied = []


def sub(old, new, label, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit("PATCH FAIL %s: found %d occurrences, expected %d" % (label, n, count))
    s = s.replace(old, new)
    applied.append(label)


# ── 1. CSS: the wrapper ──────────────────────────────────────────────────
sub(""".msg.agent{ align-self:flex-start; display:flex; gap:12px; align-items:flex-start;
  max-width:100%; padding:2px 0; }""",
    """.msg.agent{ align-self:flex-start; display:flex; gap:12px; align-items:flex-start;
  max-width:100%; padding:2px 0; }
/* the reply text is ONE flex item: avatar (::before) + .msg-body.  Without this
   wrapper every markdown block became its own flex item and a long answer was
   laid out as side-by-side columns.  min-width:0 + overflow-wrap let a long
   token (a bare URL) wrap instead of stretching the row. */
.msg-body{ flex:1 1 auto; min-width:0; max-width:100%; overflow-wrap:anywhere;
  word-break:break-word; }
.msg-body > :first-child{ margin-top:0; }
.msg-body > :last-child{ margin-bottom:0; }""", "css:msg-body")

# ── 2. CSS: the streaming caret belongs to the body, not the flex row ────
sub(""".msg.agent.streaming::after{ content:''; display:inline-block; width:7px; height:1.05em;
  margin-left:2px; vertical-align:-2px; background:var(--primary);
  animation:blink 1s ease-in-out infinite; border-radius:1px; }""",
    """.msg.agent.streaming .msg-body::after{ content:''; display:inline-block; width:7px;
  height:1.05em; margin-left:2px; vertical-align:-2px; background:var(--primary);
  animation:blink 1s ease-in-out infinite; border-radius:1px; }""", "css:stream-caret")

# ── 3. CSS: code keeps its own scroll, tables scroll inside a wrapper ─────
sub(""".md-code{ position:relative; margin:.6em 0; padding:11px 13px; border-radius:12px;
  background:var(--surface-deep); border:1px solid var(--border); overflow-x:auto;
  font-family:var(--mono); font-size:11.5px; line-height:1.55; color:var(--text2); }""",
    """.md-code{ position:relative; margin:.6em 0; padding:11px 13px; border-radius:12px;
  background:var(--surface-deep); border:1px solid var(--border); overflow-x:auto;
  font-family:var(--mono); font-size:11.5px; line-height:1.55; color:var(--text2);
  white-space:pre; max-width:100%; }
.md-tw{ max-width:100%; overflow-x:auto; margin:.6em 0; }   /* wide table scrolls, page does not */""",
    "css:md-code+tablewrap")

sub(""".md-table{ border-collapse:collapse; margin:.6em 0; font-size:12.5px; width:100%; }""",
    """.md-table{ border-collapse:collapse; margin:.6em 0; font-size:12.5px; width:100%; }
.md-tw > .md-table{ margin:0; }""", "css:md-table-in-wrap")

# ── 4. md(): emit the table inside the scroll wrapper ────────────────────
sub("""      out.push('<table class="md-table"><thead><tr><th>' + head.join('</th><th>') +
        '</th></tr></thead><tbody>' + rows.map(r => '<tr><td>' + r.join('</td><td>') +
        '</td></tr>').join('') + '</tbody></table>');""",
    """      out.push('<div class="md-tw"><table class="md-table"><thead><tr><th>' +
        head.join('</th><th>') + '</th></tr></thead><tbody>' +
        rows.map(r => '<tr><td>' + r.join('</td><td>') + '</td></tr>').join('') +
        '</tbody></table></div>');""", "js:md-table-wrap")

# ── 5. addMsg(): agent text goes into .msg-body ──────────────────────────
sub("""  if (html) d.innerHTML = text;                       /* already-built markup */
  else if (role === 'agent') { d.innerHTML = md(text); d.dataset.raw = text; }
  else d.textContent = text;""",
    """  if (html) d.innerHTML = text;                       /* already-built markup */
  else if (role === 'agent') {
    const body = document.createElement('div');
    body.className = 'msg-body';
    body.innerHTML = md(text);
    d.appendChild(body);
    d.dataset.raw = text;
  }
  else d.textContent = text;""", "js:addMsg-agent-body")

# ── 6. streamPush(): append into the body, not the flex row ──────────────
sub("""  streamBuf += (streamBuf && !/\\n$/.test(streamBuf) ? '\\n' : '') + chunk;
  streamNode.textContent = streamBuf;
  streamNode.dataset.raw = streamBuf;""",
    """  streamBuf += (streamBuf && !/\\n$/.test(streamBuf) ? '\\n' : '') + chunk;
  const sb = streamNode.querySelector('.msg-body');
  if (sb) sb.textContent = streamBuf; else streamNode.textContent = streamBuf;
  streamNode.dataset.raw = streamBuf;""", "js:streamPush-body")

# ── 7. streamCommit(): commit markdown into the body ─────────────────────
sub("""  if (streamNode && streamNode.isConnected) {
    streamNode.innerHTML = md(finalText);
    streamNode.dataset.raw = finalText;""",
    """  if (streamNode && streamNode.isConnected) {
    const sb = streamNode.querySelector('.msg-body');
    if (sb) sb.innerHTML = md(finalText); else streamNode.innerHTML = md(finalText);
    streamNode.dataset.raw = finalText;""", "js:streamCommit-body")

P.write_text(s)
print("PATCH OK app.py  %d -> %d bytes" % (len(orig), len(s)))
for a in applied:
    print("  ✓", a)

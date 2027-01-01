"""Splice the markdown + streaming module into app.py (idempotent)."""
js = open('tools_dev/md_module.js', encoding='utf-8').read()
s = open('app.py', encoding='utf-8').read()

if 'function mdInline' not in s:
    anchor = "function nearBottom(){"
    assert anchor in s
    s = s.replace(anchor, js + "\n" + anchor, 1)

    old = """  if (html) d.innerHTML = text; else d.textContent = text;"""
    new = """  if (html) d.innerHTML = text;
  else if (role === 'agent') { d.innerHTML = md(text); d.dataset.raw = text; }
  else d.textContent = text;"""
    assert old in s; s = s.replace(old, new, 1)

    old = """    } else if (k === 'stream') { if (!superStrict) addMsg('agent', String(p)); }"""
    new = """    } else if (k === 'stream') { if (!superStrict) streamPush(String(p)); }"""
    assert old in s; s = s.replace(old, new, 1)

    old = """  else if (ev.type === 'run_start') {
    isRunning = true; $('send').disabled = true; $('stop').style.display = 'block';
    $('continue-bar').classList.remove('show');"""
    new = """  else if (ev.type === 'run_start') {
    isRunning = true; $('send').disabled = true; $('stop').style.display = 'block';
    $('continue-bar').classList.remove('show');
    streamReset();"""
    assert old in s; s = s.replace(old, new, 1)

    old = """  } else if (ev.type === 'run_end') {
    isRunning = false; $('send').disabled = false; $('stop').style.display = 'none';"""
    new = """  } else if (ev.type === 'run_end') {
    isRunning = false; $('send').disabled = false; $('stop').style.display = 'none';
    if (streamNode) streamCommit((streamNode.dataset.raw || streamNode.textContent || '').trim());
    streamReset();"""
    assert old in s; s = s.replace(old, new, 1)

    old_start = s.index("  } else if (ev.type === 'final_output') {")
    old_end = s.index("  }\n}\n", old_start) + len("  }\n")
    new_final = """  } else if (ev.type === 'final_output') {
    const chat = $('chat');
    const finalText = String(ev.text || '').trim();
    let lastMsg = chat.lastElementChild;
    const lastIsAgent = lastMsg && lastMsg.classList.contains('agent');
    const lastRaw = lastIsAgent ? String(lastMsg.dataset.raw || lastMsg.textContent || '').trim() : '';
    if (finalText) {
      if (streamNode && lastMsg === streamNode) {
        streamCommit(finalText);
      } else if (!lastIsAgent || lastRaw !== finalText) {
        addMsg('agent', ev.text);
      }
    }
    if (finalText && voiceMode && voiceSettings.auto_speak) speakReply(finalText);
  }
"""
    s = s[:old_start] + new_final + s[old_end:]

    old = """async function poll() {
  try {
    const r = await api(`/api/poll?since=${lastId}&timeout=25`);
    try {
      if (r.events) for (const ev of r.events) handleEvent(ev);
    } finally {
      if (r.next_id) lastId = r.next_id;
    }
  } catch (e) {}
  setTimeout(poll, 100);
}"""
    new = """let pollFails = 0;
async function poll() {
  let wait = 100;
  try {
    const r = await api(`/api/poll?since=${lastId}&timeout=25`);
    if (r && r.error) throw new Error(r.error);
    pollFails = 0;
    try {
      if (r.events) for (const ev of r.events) handleEvent(ev);
    } finally {
      if (r.next_id) lastId = r.next_id;
    }
  } catch (e) {
    pollFails = Math.min(pollFails + 1, 6);
    wait = Math.min(8000, 250 * Math.pow(2, pollFails - 1));
  }
  setTimeout(poll, wait);
}"""
    assert old in s; s = s.replace(old, new, 1)

open('app.py', 'w', encoding='utf-8').write(s)
print("md present:", 'function mdInline' in s, "| streamPush:", s.count('streamPush'))

#!/usr/bin/env python3
"""Build platforms/macos/notch.py = the ORIGINAL Jdive notch (v1) + the new
Record/Stop pill.

v1's notch is the design the user wants back: a 330x40 pill at the top of the
screen that opens into a 470x640 panel holding the real UI, then 940x784.
What changes is the pill's controls:

    before   [ ⻑ New ]  [ ⤢ Bigger ]  [ ⌃ Notch ]     (hidden while collapsed)
    now      [ ● Record ]  [ ■ Stop ]                  (always visible)

Record is a tap: the microphone opens, the pill shows a small waveform, and
when the words stop coming the message is sent by itself (PttEngine's
auto-stop).  Stop cancels whatever is happening — the recording, the run, or
the voice.  Replies are spoken by the notch; open the panel and they are
printed instead.
"""
import os

SRC = os.path.expanduser("~/jdive/jdive_notch.py")
DST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "platforms", "macos", "notch.py")

s = open(SRC, encoding="utf-8").read()

# ── 1 · the shell's styles: the record / stop controls + the glass skin ────
old = """#grip{position:absolute;right:0;bottom:0;width:22px;height:22px;z-index:6;"""
new = r'''/* ══ the pill's own controls: Record + Stop ══════════════════════════════
   The v1 notch kept its buttons hidden until the panel opened.  These two are
   the point of the pill, so they are always visible.                        */
#tools{opacity:1 !important;transform:none !important;pointer-events:auto !important;gap:6px}
#tools button{width:26px;height:26px;border-radius:9px;border:1px solid rgba(255,255,255,.12);
  background:rgba(255,255,255,.07);color:#dfe6f5;display:grid;place-items:center;
  transition:background .14s ease,color .14s ease,transform .14s ease,border-color .14s ease}
#tools button svg{width:14px;height:14px;display:block}
#tools button:hover{background:rgba(255,255,255,.16);color:#fff}
#tools button:active{transform:scale(.92)}
#b-rec{position:relative}
body.recording #b-rec{background:rgba(255,86,86,.26);border-color:rgba(255,96,96,.66);color:#ffdada;
  box-shadow:0 0 0 3px rgba(255,86,86,.14)}
body.recording #b-rec::after{content:'';position:absolute;top:-3px;right:-3px;width:7px;height:7px;
  border-radius:50%;background:#ff5f5f;box-shadow:0 0 8px rgba(255,95,95,.9);
  animation:recdot 1.05s ease-in-out infinite}
@keyframes recdot{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.35;transform:scale(.72)}}
body.busy #b-stop{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.30);color:#fff}
body.speaking #b-stop{background:rgba(52,208,127,.20);border-color:rgba(52,208,127,.55);color:#c8ffe6}

/* the little waveform: it only exists while something is being heard or said */
#wave{display:flex;align-items:flex-end;gap:2px;height:14px;flex:0 0 auto;
  opacity:0;transition:opacity .18s ease;margin-right:2px}
#wave i{display:block;width:2px;height:4px;border-radius:1px;background:#8ea2ff;
  transform-origin:50% 100%}
body.recording #wave,body.speaking #wave{opacity:1}
body.recording #wave i{background:#ff7b7b;animation:wv .86s ease-in-out infinite}
body.speaking #wave i{background:#5fe3a1;animation:wv .62s ease-in-out infinite}
#wave i:nth-child(2){animation-delay:.10s}
#wave i:nth-child(3){animation-delay:.20s}
#wave i:nth-child(4){animation-delay:.30s}
#wave i:nth-child(5){animation-delay:.40s}
@keyframes wv{0%,100%{height:4px}50%{height:14px}}

/* the whole pill breathes while it listens / answers */
body.recording #island{border-color:rgba(255,96,96,.42);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.06),inset 0 1px 0 rgba(255,255,255,.05),
             0 0 0 1px rgba(255,86,86,.22),0 8px 26px rgba(255,60,60,.14)}
body.speaking #island{border-color:rgba(52,208,127,.40);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.06),inset 0 1px 0 rgba(255,255,255,.05),
             0 0 0 1px rgba(52,208,127,.18),0 8px 26px rgba(52,208,127,.12)}
body.recording .orb{background:radial-gradient(circle at 33% 27%,#ffc9c9 0%,#ff6b6b 48%,#c3405a 100%);
  box-shadow:0 0 14px rgba(255,90,90,.6),inset 0 0 0 1px rgba(255,255,255,.16);
  animation:orb 1.05s ease-in-out infinite}
body.speaking .orb{background:radial-gradient(circle at 33% 27%,#c7ffe6 0%,#34d07f 48%,#1f9d76 100%);
  box-shadow:0 0 14px rgba(52,208,127,.6),inset 0 0 0 1px rgba(255,255,255,.16)}
body.recording .sdot{background:#ff6b6b;box-shadow:0 0 10px rgba(255,107,107,.9)}
body.speaking .sdot{background:#34d07f;box-shadow:0 0 10px rgba(52,208,127,.85)}

/* ══ transparent glass ══ (mirrors the page's body.glass) */
body.glass #island{background:linear-gradient(180deg,rgba(28,30,38,.50),rgba(12,14,19,.44));
  border-color:rgba(255,255,255,.16);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.07),inset 0 1px 0 rgba(255,255,255,.06),
             0 14px 38px rgba(0,0,0,.36);
  -webkit-backdrop-filter:blur(26px) saturate(160%);backdrop-filter:blur(26px) saturate(160%)}
body.glass #stage,body.glass #frame{background:transparent}
body.glass #tools button{background:rgba(255,255,255,.10);border-color:rgba(255,255,255,.18)}

@media (prefers-reduced-motion:reduce){
  *{animation-duration:.01ms !important;animation-iteration-count:1 !important;
    transition-duration:.01ms !important}
}

#grip{position:absolute;right:0;bottom:0;width:22px;height:22px;z-index:6;'''
assert old in s
s = s.replace(old, new, 1)

# ── 2 · the pill's markup ───────────────────────────────────────────────────
old = """    <div id="tools">
      <button id="b-new" title="New chat">＋</button>
      <button id="b-size" title="Bigger / smaller">⤢</button>
      <button id="b-min" title="Back to the notch">⌃</button>
    </div>"""
new = """    <div id="wave" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
    <div id="tools">
      <button id="b-rec" title="Record — tap to talk, tap again to send">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M9 21h6"/></svg>
      </button>
      <button id="b-stop" title="Stop — cancel the recording, the run or the voice">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="2.6"/></svg>
      </button>
    </div>"""
assert old in s
s = s.replace(old, new, 1)

# the pill's bar title — it now means "open", not "the notch"
s = s.replace('<div id="bar" title="Jdive — click to open">',
              '<div id="bar" title="Jdive — click to open the panel">', 1)

# ── 3 · the shell's script ──────────────────────────────────────────────────
i0 = s.index('SHELL_JS = r"""')
i1 = s.index('"""', i0 + len('SHELL_JS = r"""')) + 3
NEW_JS = r'''SHELL_JS = r"""
(function(){
  'use strict';
  var SKIN = __SKIN__;
  var FRAME = {pill:[470,600],panel:[470,600],wide:null};
  var state='pill', busy=false, needs=false, ptt='', who='';
  var recording=false, speaking=false, partial='', glass=false;
  /* a Record tap lights the pill immediately — opening the microphone can take
     a moment (the first time macOS shows its permission sheet), so the pill
     remembers the tap until the engine confirms or gives up */
  var wantRec = 0;

  function $(id){ return document.getElementById(id); }
  function fr(){ return $('frame'); }
  function doc(){ try{ return fr().contentDocument; }catch(e){ return null; } }
  function win(){ try{ return fr().contentWindow; }catch(e){ return null; } }
  function api(){ try{ return (window.pywebview && window.pywebview.api) || null; }catch(e){ return null; } }

  function sizeFrame(s){
    var f=fr(); if(!f) return; var d=FRAME[s];
    if(!d){ f.style.width='100%'; f.style.height='100%'; }
    else { f.style.width=d[0]+'px'; f.style.height=d[1]+'px'; }
  }

  function skin(){
    var d=doc(); if(!d||!d.head) return false;
    if(!d.getElementById('jdive-skin')){
      try{
        var st=d.createElement('style');
        st.id='jdive-skin'; st.textContent=SKIN;
        d.head.appendChild(st);
      }catch(e){ return false; }
    }
    try{ d.documentElement.setAttribute('data-jdive','notch'); }catch(e){}
    /* Escape anywhere in the panel collapses back to the notch.  A dialog of
       the page's own keeps the key — closing that comes first. */
    try{
      if(!d.__jdiveEsc){
        d.__jdiveEsc = true;
        d.addEventListener('keydown', function(e){
          if(e.key==='Escape' && state!=='pill' &&
             !(d.body && d.body.classList.contains('modal-open'))){
            e.stopPropagation(); setState('pill');
          }
        }, true);
      }
    }catch(e){}
    return true;
  }

  function focusComposer(){
    try{
      var d=doc(); if(!d) return;
      var a=d.activeElement;
      if(a && a.tagName && a.tagName!=='BODY') return;   /* user is busy typing */
      var i=d.getElementById('input');
      if(i && i.offsetParent!==null) i.focus();
    }catch(e){}
  }

  function paint(){
    var t='idle';
    if(recording) t = partial ? partial.slice(-30) : 'listening…';
    else if(busy) t='thinking…';
    else if(speaking) t='speaking…';
    else if(ptt) t=ptt;
    else if(needs) t='needs you';
    else if(who) t=who;
    var el=$('stxt');
    if(el && el.textContent!==t) el.textContent=t;
    document.body.classList.toggle('busy', !!busy);
    document.body.classList.toggle('live', !!needs);
    document.body.classList.toggle('recording', !!recording);
    document.body.classList.toggle('speaking', !!speaking);
    document.body.classList.toggle('glass', !!glass);
  }

  function setState(s, quiet){
    if(!FRAME.hasOwnProperty(s)) s='pill';
    var was=state;
    state=s;
    var b=document.body;
    b.classList.remove('st-pill','st-panel','st-wide');
    b.classList.add('st-'+s);
    sizeFrame(s);
    if(!quiet){ var a=api(); if(a&&a.set_state){ try{ a.set_state(s); }catch(e){} } }
    if(was==='pill' && s!=='pill') setTimeout(focusComposer, 260);
    paint();
  }

  /* ── the voice state lives in the page; the pill only shows it ───────── */
  function poll(){
    try{
      var w=win(), d=doc();
      if(d&&d.body&&w){
        var st=null;
        try{ if(typeof w.__jdiveVoiceState==='function') st=w.__jdiveVoiceState(); }catch(e){}
        if(st){
          var live=!!st.recording;
          if(live){ wantRec=0; }
          else if(wantRec && (Date.now()-wantRec) > 9000){ wantRec=0; }
          recording = live || !!wantRec;
          speaking=!!st.speaking; busy=!!st.running;
          partial=String(st.partial||'');
        } else {
          var stopEl=d.getElementById('stop');
          busy=!!(stopEl && w.getComputedStyle(stopEl).display!=='none');
          recording=false; speaking=false;
        }
        needs=!!d.body.classList.contains('modal-open');
        glass=!!d.body.classList.contains('glass');
      }
    }catch(e){}
    paint();
  }

  function readStatus(){
    try{
      fetch('/api/status').then(function(r){ return r.json(); }).then(function(d){
        var p=(d&&d.profile)?String(d.profile):'';
        who=(p&&p!=='Default')?p:'';
        paint();
      }).catch(function(){});
    }catch(e){}
  }

  /* ── record: one tap starts, the end of the sentence ends it ─────────── */
  function startRecording(){
    var w=win();
    if(!w){ return; }
    recording=true; partial=''; wantRec=Date.now(); paint();
    try{
      if(typeof w.pttStart==='function'){ w.pttStart('notch'); return; }
    }catch(e){}
    /* no push-to-talk in the page yet — fall back to its own mic toggle */
    try{ if(typeof w.toggleMic==='function') w.toggleMic(); }catch(e){}
  }

  function finishRecording(){
    var w=win();
    wantRec=0; recording=false; paint();
    try{ if(w && typeof w.pttStop==='function') w.pttStop(); }catch(e){}
  }

  function stopEverything(){
    var w=win();
    if(recording){                       /* cancel — nothing is sent */
      wantRec=0; recording=false; partial=''; paint();
      try{ fetch('/api/ptt/cancel', {method:'POST',
             headers:{'Content-Type':'application/json'}, body:'{}'}); }catch(e){}
      try{ if(w && typeof w.pttRender==='function') w.pttRender(); }catch(e){}
      return;
    }
    if(speaking){
      try{ if(w && typeof w.stopSpeaking==='function') w.stopSpeaking(); }catch(e){}
      speaking=false; paint(); return;
    }
    if(busy){
      try{ if(w && typeof w.stopRun==='function') w.stopRun(); }catch(e){}
      busy=false; paint(); return;
    }
    try{ if(w && typeof w.stopSpeaking==='function') w.stopSpeaking(); }catch(e){}
    paint();
  }

  /* hold-to-talk pushes come from Python as window.__jmakPttPush(state) —
     forward them into the frame so its mic UI still lights up, and show the
     state in the notch itself. */
  window.__jdiveSetState=function(s, quiet){ setState(String(s), quiet===true); };
  /* The first click on an inactive window never reaches the page, so Cocoa's
     click monitor hands the point over here: press the button under it, or
     open the panel when the click landed anywhere else on the pill. */
  window.__jdiveTap=function(x, y){
    var el = null;
    try{ el = document.elementFromPoint(x, y); }catch(e){}
    var b = (el && el.closest) ? el.closest('button') : null;
    if(b){ try{ b.click(); }catch(e){} return true; }
    if(state === 'pill') setState('panel');
    return false;
  };
  /* the page asks the shell whether the panel is open: closed (pill) = the
     answer is spoken; open = it is printed. */
  window.__jdiveState=function(){ return state; };

  window.__jmakPttPush=function(st){
    try{ var w=fr().contentWindow; if(w&&w.__jmakPttPush) w.__jmakPttPush(st); }catch(e){}
    var s=(st&&st.state)?String(st.state):'';
    if(s==='recording'||s==='starting'){ recording=true; }
    else if(s==='idle'||s==='finishing'){ recording=false; }
    ptt=(s==='recording'||s==='listening')?'listening…':(s==='processing')?'transcribing…':'';
    paint();
  };

  function boot(){
    var bar=$('bar');
    bar.addEventListener('click', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      if(state==='pill') setState('panel');
    });
    bar.addEventListener('mousedown', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      if(state==='pill') return;
      var a=api(); if(a&&a.drag_begin){ try{ a.drag_begin(); }catch(err){} }
    });
    $('b-rec').addEventListener('click', function(e){
      e.stopPropagation();
      if(recording) finishRecording(); else startRecording();
    });
    $('b-stop').addEventListener('click', function(e){
      e.stopPropagation(); stopEverything();
    });
    var g=$('grip');
    if(g) g.addEventListener('mousedown', function(e){
      e.preventDefault(); e.stopPropagation();
      var a=api(); if(a&&a.resize_begin){ try{ a.resize_begin(); }catch(err){} }
    });
    fr().addEventListener('load', function(){ skin(); poll(); });
    document.addEventListener('keydown', function(e){
      if(e.key==='Escape' && state!=='pill') setState('pill');
    });
    setState('pill', true);
    skin(); poll(); readStatus();
    setInterval(poll, 400);
    setInterval(function(){ skin(); readStatus(); }, 15000);
    /* the panel can grow back to the wide size with a double-click on the bar */
    bar.addEventListener('dblclick', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      if(state==='panel') setState('wide');
    });
  }

  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
"""'''
s = s[:i0] + NEW_JS + s[i1:]

# ── 4 · the skin painted inside the frame: glass goes see-through ──────────
old = """#toast{ font-size:12px; }
\"\"\""""
new = """#toast{ font-size:12px; }
/* transparent glass: the frame must not paint its own sheet, so the notch
   shell (and the desktop behind it) shows through */
html.glass,html.glass body,body.glass{ background:transparent !important; }
html.glass #sidebar,body.glass #sidebar{ background:rgba(14,16,21,.52) !important; }
\"\"\""""
assert old in s
s = s.replace(old, new, 1)

# ── 5 · the module docstring now describes what this file really is ───────
old_doc_end = s.index('from __future__ import annotations')
doc = '''"""
Jdive — platforms/macos/notch.py — the macOS notch window
=========================================================

This is Jdive's ORIGINAL notch — the pill that hangs from the top of the
screen, in the macOS notch / Dynamic-Island position, and grows into a rounded
panel that holds the whole feature set.

How it works
------------
* The real UI (``app.py``'s page + ``j4_ui.py``) is loaded **unchanged**
  inside a same-origin frame, so every panel, route, tool and line of logic is
  exactly the same code the full-size window runs.
* This module only decides
      1. how big the native window is  (pill -> panel -> wide), and
      2. how the little shell around that frame is painted.
* Three sizes::

      pill   330 x 40     the notch itself — brand, status, Record, Stop
      panel  470 x 640    the app, compact, hanging from the notch
      wide   940 x 784    the app with room to breathe (drag the corner)

The pill's two buttons are the whole point of it:

      Record  (mic)   one tap opens the microphone, a small waveform runs while
                      words are coming in, and when they stop the message is
                      sent by itself (see ptt.PttEngine._auto_stop_watch)
      Stop    (square) cancels whatever is happening — the recording (nothing
                      is sent), the running agent, or the voice

Replies are **spoken** while the notch is collapsed.  Click the notch to open
the panel and the same reply is printed instead — reading is a choice.

Transparent glass: when the page is in the glass theme the shell's own sheet
goes translucent and the frame paints nothing, so the desktop shows through.

The window itself is a borderless, transparent, always-on-top NSWindow whose
level sits above the menu bar, so the pill looks like part of the display.
"""
'''
s = doc + s[old_doc_end:]


# ── 6 · the first click must press Record / Stop, not open the panel ───────
_old = """                        self.set_state("panel")
                        # tell the shell — on a worker thread: evaluate_js waits
                        # on the main loop, so it must never run on the main thread
                        try:
                            if self.win is not None:
                                threading.Thread(
                                    target=lambda: self.win.evaluate_js(
                                        "window.__jdiveSetState && window.__jdiveSetState('panel', true)"),
                                    daemon=True, name="jdive-shell-push").start()
                        except Exception as e2:
                            _warn("shell push: %s: %s" % (type(e2).__name__, e2))
                        return None                        # consumed — no double open"""
_new = """                        # Hand the point to the shell: Record / Stop take the
                        # click, anywhere else opens the panel.  On a worker
                        # thread — evaluate_js waits on the main loop, so it
                        # must never run on the main thread.
                        _cx = float(loc.x)
                        _cy = h - float(loc.y)
                        try:
                            if self.win is not None:
                                threading.Thread(
                                    target=lambda: self.win.evaluate_js(
                                        "window.__jdiveTap ? window.__jdiveTap(%s,%s) : null"
                                        % (_cx, _cy)),
                                    daemon=True, name="jdive-shell-tap").start()
                            else:
                                self.set_state("panel")
                        except Exception as e2:
                            _warn("shell tap: %s: %s" % (type(e2).__name__, e2))
                            self.set_state("panel")
                        return None                        # consumed — the shell decided"""
assert _old in s, "v1 click monitor text not found"
s = s.replace(_old, _new, 1)


# ── 7 · the notch can be parked anywhere with two env vars ─────────────────
_old = """    sw, sh = notch.geom()
    w0, h0 = SIZES["pill"]
    x0 = max(0, int(round((sw - w0) / 2.0)))
    y0 = int(TOP_INSET)"""
_new = """    sw, sh = notch.geom()
    w0, h0 = SIZES["pill"]
    # JDIVE_NOTCH_X / JDIVE_NOTCH_Y park the pill somewhere else (a second
    # display, off the centre — handy when another app owns the notch spot)
    try:
        _ex = os.environ.get("JDIVE_NOTCH_X")
        _ey = os.environ.get("JDIVE_NOTCH_Y")
        x0 = int(float(_ex)) if _ex else max(0, int(round((sw - w0) / 2.0)))
        y0 = int(float(_ey)) if _ey else int(TOP_INSET)
    except Exception:
        x0 = max(0, int(round((sw - w0) / 2.0)))
        y0 = int(TOP_INSET)"""
assert _old in s, "run_notch_window geometry not found"
s = s.replace(_old, _new, 1)
if "import os" not in s.split("from __future__")[1][:400]:
    s = s.replace("import sys\nimport threading\nimport time",
                  "import os\nimport sys\nimport threading\nimport time", 1)
open(DST, "w", encoding="utf-8").write(s)
import ast
ast.parse(s)
print("wrote", DST, len(s), "bytes — parses OK")

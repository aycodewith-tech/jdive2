"""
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
      panel  470 x 640    the minimal app, hanging from the notch
      wide   940 x 784    the full app display (drag the corner to go bigger)

The pill's two buttons are the whole point of it:

      Record  (mic)   one tap opens the microphone, a small waveform runs while
                      words are coming in, and when they stop the message is
                      sent by itself (see ptt.PttEngine._auto_stop_watch)
      Stop    (square) cancels whatever is happening — the recording (nothing
                      is sent), the running agent, or the voice

The panel adds the two buttons the old notch had — ``⤢`` Expand (minimal
panel <-> full app display) and ``⌃`` Back-to-notch (panel or full app ->
the pill).  Both are deliberately absent from the pill: the pill is only
Record + Stop.

**Tapping the bar** does the rest: in the notch it opens the panel, and in the
panel or the full app it goes straight back to the notch.  Dragging the bar
still moves the window (a press that travels more than a few pixels is a drag,
not a tap), a double-click on the panel's bar grows it to the full app, and
Escape always collapses to the pill.

Replies are **spoken** while the notch is collapsed.  Click the notch to open
the panel and the same reply is printed instead — reading is a choice.

Transparent glass: when the page is in the glass theme the shell's own sheet
goes translucent and the frame paints nothing, so the desktop shows through.

The window itself is a borderless, transparent, always-on-top NSWindow whose
level sits above the menu bar, so the pill looks like part of the display.
"""
from __future__ import annotations

import os
import sys
import threading
import time

# ── geometry ────────────────────────────────────────────────────────────────
SIZES = {
    "pill":  (330, 40),
    "panel": (470, 640),
    "wide":  (940, 784),
}
FRAME_SIZES = {                 # the frame keeps a fixed size -> zero reflow
    "pill":  (470, 600),        #   while the notch animates open
    "panel": (470, 600),
    "wide":  None,              # 100% x 100% (the user can drag it bigger)
}
MIN_SIZE = (420, 380)
TOP_INSET = 0.0                 # 0 = flush with the top edge, like a real notch
ANIM = 0.22                     # seconds for a pill <-> panel move
FPS = 90                        # animation / drag tracking rate

# ── the shell (pill chrome + frame) ─────────────────────────────────────────
SHELL_CSS = r"""
*{box-sizing:border-box;-webkit-user-select:none;user-select:none}
html,body{margin:0;padding:0;height:100%;background:transparent;
  overflow:hidden;overflow:clip}   /* clip (not just hidden): focusing the
  frame's composer must never scroll the shell out from under the notch */
body{font:13px/1.25 -apple-system,BlinkMacSystemFont,'SF Pro Text','Helvetica Neue',system-ui,sans-serif;
  color:#eef1f7;-webkit-font-smoothing:antialiased;cursor:default}

#island{position:absolute;inset:0;display:flex;flex-direction:column;overflow:hidden;overflow:clip;
  background:linear-gradient(180deg,#1c1e25 0%,#111217 100%);
  border:1px solid rgba(255,255,255,.10);border-top:none;
  border-radius:0 0 26px 26px;
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.06),inset 0 1px 0 rgba(255,255,255,.05);
  transition:border-radius .26s cubic-bezier(.32,.72,0,1);}
body.st-pill #island{border-radius:0 0 20px 20px}

#glow{position:absolute;left:50%;top:-6px;width:220px;height:70px;transform:translateX(-50%);
  pointer-events:none;transition:opacity .35s ease,background .35s ease;
  background:radial-gradient(ellipse at 50% 0%,rgba(120,150,255,.30),rgba(120,150,255,0) 70%);
  opacity:.8}
body.st-pill #glow{opacity:.55}
body.busy #glow{opacity:1;
  background:radial-gradient(ellipse at 50% 0%,rgba(125,211,252,.42),rgba(125,211,252,0) 70%)}
body.live #glow{opacity:1;
  background:radial-gradient(ellipse at 50% 0%,rgba(60,220,140,.40),rgba(60,220,140,0) 70%)}

#bar{position:relative;z-index:5;flex:0 0 auto;height:40px;display:flex;align-items:center;
  gap:9px;padding:0 12px 0 15px;cursor:pointer}
body.st-panel #bar,body.st-wide #bar{cursor:pointer}
#brand{display:flex;align-items:center;gap:7px;pointer-events:none;flex:0 0 auto}
.orb{width:15px;height:15px;border-radius:50%;flex:0 0 15px;
  background:radial-gradient(circle at 33% 27%,#a8c8ff 0%,#5b8cff 48%,#7c4dff 100%);
  box-shadow:0 0 12px rgba(91,140,255,.5),inset 0 0 0 1px rgba(255,255,255,.16)}
body.busy .orb{animation:orb 1.15s ease-in-out infinite}
@keyframes orb{0%,100%{transform:scale(1);box-shadow:0 0 10px rgba(91,140,255,.45),inset 0 0 0 1px rgba(255,255,255,.16)}
  50%{transform:scale(.82);box-shadow:0 0 18px rgba(125,211,252,.9),inset 0 0 0 1px rgba(255,255,255,.2)}}
.nm{font-size:13px;font-weight:650;letter-spacing:.2px;line-height:1;
  background:linear-gradient(92deg,#f2f6ff,#bfd2ff 55%,#dccbff);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
#stat{display:flex;align-items:center;gap:6px;min-width:0;overflow:hidden;
  font-size:11.5px;color:#8d96a8;letter-spacing:.1px}
.sdot{width:6px;height:6px;border-radius:50%;flex:0 0 6px;background:#3d4759;
  transition:background .2s ease,box-shadow .2s ease}
body.busy .sdot{background:#5b8cff;box-shadow:0 0 10px rgba(91,140,255,.9);
  animation:blink 1.15s ease-in-out infinite}
body.live .sdot{background:#34d07f;box-shadow:0 0 10px rgba(52,208,127,.85)}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.35}}
#stxt{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.grow{flex:1 1 auto;min-width:4px}

#tools{display:flex;align-items:center;gap:5px;flex:0 0 auto;
  opacity:0;transform:translateY(-2px);pointer-events:none;
  transition:opacity .2s ease,transform .2s ease}
body.st-panel #tools,body.st-wide #tools{opacity:1;transform:none;pointer-events:auto}
#tools button{width:23px;height:23px;padding:0;border-radius:7px;cursor:pointer;
  border:1px solid rgba(255,255,255,.10);background:rgba(255,255,255,.055);
  color:#c9d2e2;font-size:11.5px;line-height:1;display:grid;place-items:center;
  font-family:inherit;transition:background .14s ease,color .14s ease,transform .14s ease}
#tools button:hover{background:rgba(255,255,255,.14);color:#fff}
#tools button:active{transform:scale(.9)}

#stage{position:relative;flex:1 1 auto;min-height:0;overflow:hidden;
  background:#14151a;border-top:1px solid rgba(255,255,255,.07);
  transition:opacity .16s ease}
body.st-pill #stage{opacity:0;pointer-events:none}
#frame{position:absolute;left:0;top:0;width:470px;height:600px;border:0;display:block;
  background:#14151a}
body.st-wide #frame{width:100%;height:100%}

/* ══ the pill's own controls: Record + Stop ══════════════════════════════
   The v1 notch kept its buttons hidden until the panel opened.  These two are
   the point of the pill, so they are always visible.                        */
#tools{opacity:1 !important;transform:none !important;pointer-events:auto !important;gap:6px}
#tools button{width:26px;height:26px;border-radius:9px;border:1px solid rgba(255,255,255,.12);
  background:rgba(255,255,255,.07);color:#dfe6f5;display:grid;place-items:center;
  transition:background .14s ease,color .14s ease,transform .14s ease,border-color .14s ease}
#tools button svg{width:14px;height:14px;display:block}
#tools button:hover{background:rgba(255,255,255,.16);color:#fff}
#tools button:active{transform:scale(.92)}
/* the expand button: it opens the full app (the wide state) and puts it back.
   It lives in the panel, never in the pill — the pill stays Record + Stop.  */
#tools #b-size,#tools #b-notch{display:none}
body.st-panel #tools #b-size,body.st-wide #tools #b-size,
body.st-panel #tools #b-notch,body.st-wide #tools #b-notch{display:grid}
#b-notch:hover{background:rgba(255,255,255,.20);color:#fff}
#b-size .ic-collapse{display:none}
body.st-wide #b-size .ic-expand{display:none}
body.st-wide #b-size .ic-collapse{display:block}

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

#grip{position:absolute;right:0;bottom:0;width:22px;height:22px;z-index:6;
  cursor:nwse-resize;opacity:0;transition:opacity .18s ease;pointer-events:none}
body.st-wide #grip{opacity:.5;pointer-events:auto}
#grip:hover{opacity:1}
#grip::after{content:'';position:absolute;right:6px;bottom:6px;width:8px;height:8px;
  border-right:1.5px solid rgba(255,255,255,.55);
  border-bottom:1.5px solid rgba(255,255,255,.55);border-radius:0 0 3px 0}
"""

SHELL_JS = r"""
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
    var bs=$('b-size');
    if(bs) bs.title = (s==='wide') ? 'Collapse — back to the minimal panel'
                                   : 'Expand — open the full app';
    var barEl=$('bar');
    if(barEl) barEl.title = (s==='pill') ? 'Jdive — click to open the panel'
                                         : 'Click to go back to the notch · drag to move';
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
    /* the bar is the top of the app: in the notch it opens the panel, in the
       panel / the full app it goes back to the notch. */
    var onBar = false;
    try{ onBar = !!(el && el.closest && el.closest('#bar')); }catch(e){}
    if(onBar || state === 'pill'){ setState(state === 'pill' ? 'panel' : 'pill' ); return true; }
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
    var down=null;                  /* where the press started — a drag is not a tap */
    bar.addEventListener('click', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      if(down){
        var dx=e.clientX-down.x, dy=e.clientY-down.y;
        if(dx*dx+dy*dy > 36) return;          /* dragged the notch — keep it open */
      }
      /* tap the top of the notch -> the panel · tap the top of the panel or
         the full app -> back to the notch */
      setState(state==='pill' ? 'panel' : 'pill');
    });
    bar.addEventListener('mousedown', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      down={x:e.clientX, y:e.clientY};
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
    /* the expand button: minimal panel <-> the full app display (wide) */
    $('b-size').addEventListener('click', function(e){
      e.stopPropagation();
      setState(state==='wide' ? 'panel' : 'wide');
    });
    /* the way back: the full app / the panel -> the notch pill */
    $('b-notch').addEventListener('click', function(e){
      e.stopPropagation();
      setState('pill');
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
    /* double-click on the bar still grows the panel to the full app (from the
       panel only — in the full app a double tap is just two back-to-notch
       taps, which land on the same state). */
    bar.addEventListener('dblclick', function(e){
      if(e.target.closest && e.target.closest('button')) return;
      if(state==='panel') setState('wide');
    });
  }

  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
"""

SHELL_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Jdive</title>
<style>__CSS__</style>
</head>
<body class="st-pill">
<div id="island">
  <div id="glow"></div>
  <div id="bar" title="Jdive — click to open the panel">
    <div id="brand"><span class="orb"></span><span class="nm">Jdive</span></div>
    <div id="stat"><span class="sdot"></span><span id="stxt">idle</span></div>
    <div class="grow"></div>
    <div id="wave" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
    <div id="tools">
      <button id="b-rec" title="Record — tap to talk, tap again to send">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M9 21h6"/></svg>
      </button>
      <button id="b-stop" title="Stop — cancel the recording, the run or the voice">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="2.6"/></svg>
      </button>
      <button id="b-size" title="Expand — open the full app">
        <svg class="ic-expand" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7"/></svg>
        <svg class="ic-collapse" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 10h-6V4M4 14h6v6M14 10l6-6M10 14l-6 6"/></svg>
      </button>
      <button id="b-notch" title="Back to the notch — collapse to the pill">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 5.5h14"/><path d="M7.5 15l4.5-4.5L16.5 15"/></svg>
      </button>
    </div>
  </div>
  <div id="stage">
    <iframe id="frame" src="/" allow="microphone; camera; clipboard-write; autoplay; fullscreen"></iframe>
  </div>
  <div id="grip" title="Drag to resize"></div>
</div>
<script>__JS__</script>
</body>
</html>
"""

# ── the compact skin painted over the real UI (inside the frame) ────────────
APP_SKIN_CSS = r"""
/* ══ Jdive notch skin — compact, tight, notch-shaped ══════════════════════
   Presentation only.  Every rule below is a size/spacing tweak; not one
   selector changes behaviour, hides a feature or touches the logic.        */
html,body{ background:#14151a; }
body{ font-size:13px; }
#header{ padding:6px 8px; gap:6px; }
#header > button{ padding:4px 8px; font-size:11.5px; border-radius:8px; }
#header-title .t{ font-size:12.5px; }
#header-title .dot{ width:17px; height:17px; font-size:10px; }
#chat{ padding:12px 12px 4px; gap:12px; }
#chat:empty::before{ font-size:15px; }
.msg{ font-size:13px; line-height:1.55; }
.msg.user{ max-width:92%; }
.msg.tool{ font-size:11px; }
#composer{ border-radius:17px; padding:7px 9px 5px; }
#input{ font-size:13px; }
#input-area{ padding:4px 8px 8px; }
#footnote{ display:none; }
#sidebar{ width:246px; flex:0 0 246px; }
#side-head{ padding:11px 10px 4px; }
#brand h1{ font-size:16px; }
#new-chat{ margin:8px 10px 10px; padding:8px 10px; font-size:12.5px; }
#actions button{ padding:6px 9px; font-size:12px; gap:6px; }
#device-bar{ font-size:10.5px; }
.modal{ padding:14px 15px; border-radius:16px; }
.modal h3{ font-size:15px; margin-bottom:12px; }
.modal h4{ margin:14px 0 8px; }
.modal p{ font-size:12.5px; line-height:1.5; margin-bottom:12px; }
.modal label{ font-size:12px; margin-bottom:5px; }
.modal input[type=text],.modal input[type=password],.modal input[type=number],
.modal textarea,.modal select{ font-size:12.5px; padding:8px 10px; }
.j4-item{ padding:8px 8px; }
.j4-body{ font-size:12.5px; }
.j4-tab{ font-size:11.5px; padding:5px 10px; }
#toast{ font-size:12px; }
/* transparent glass: the frame must not paint its own sheet, so the notch
   shell (and the desktop behind it) shows through */
html.glass,html.glass body,body.glass{ background:transparent !important; }
html.glass #sidebar,body.glass #sidebar{ background:rgba(14,16,21,.52) !important; }
"""


def shell_html() -> str:
    """The page the notch window loads: pill chrome + the real app in a frame."""
    import json as _json
    return (SHELL_HTML
            .replace("__CSS__", SHELL_CSS)
            .replace("__JS__", SHELL_JS.replace("__SKIN__", _json.dumps(APP_SKIN_CSS))))


# ── main-thread plumbing ────────────────────────────────────────────────────
_MAIN_CALL = None


def _main_call_class():
    """A tiny NSObject that can run a Python callable on the main thread."""
    global _MAIN_CALL
    if _MAIN_CALL is None:
        import AppKit

        class MainCall(AppKit.NSObject):
            def call_(self, _):
                fn = getattr(self, "fn", None)
                if fn is not None:
                    try:
                        fn()
                    except Exception as e:
                        _warn("main call failed: %s: %s" % (type(e).__name__, e))

        _MAIN_CALL = MainCall
    return _MAIN_CALL


def _appkit():
    import AppKit
    return AppKit


_TICK_CLS = None


def _tick_class():
    """The NSTimer target — one ObjC class for the whole process."""
    global _TICK_CLS
    if _TICK_CLS is None:
        import AppKit

        class JdiveTick(AppKit.NSObject):
            def tick_(self, timer):
                notch = getattr(self, "notch", None)
                keep = False
                if notch is not None:
                    try:
                        keep = notch._tick()
                    except Exception as e:
                        _warn("tick: %s: %s" % (type(e).__name__, e))
                        keep = False
                if not keep:
                    try:
                        timer.invalidate()
                    except Exception:
                        pass

        _TICK_CLS = JdiveTick
    return _TICK_CLS


def _warn(msg):
    try:
        print("[Jdive] notch: " + str(msg), file=sys.stderr, flush=True)
    except Exception:
        pass


class _Api:
    """What the shell sees as ``window.pywebview.api``."""

    def __init__(self, notch):
        self._n = notch

    def set_state(self, state, size=None):
        return self._n.set_state(state, size)

    def drag_begin(self):
        return self._n.begin("drag")

    def resize_begin(self):
        return self._n.begin("resize")

    def info(self):
        return self._n.info()



# ── native panels (alert / confirm / prompt / open / save) ──────────────────
# WKWebView + pywebview present their own panels (NSAlert, NSOpenPanel,
# NSSavePanel) at NSModalPanelWindowLevel (8).  The notch window lives at
# NSPopUpMenuWindowLevel (101) and covers the same screen area, so those
# panels were created *behind* the app window: the user saw nothing while the
# page waited for an answer.  Jdive's own questions are drawn inside the page
# now (jdDialog in app.py); this keeps every remaining native panel — the
# open/save file pickers, any system alert — above the notch while it is up.
# The timer runs in NSRunLoopCommonModes, which keeps ticking inside a modal
# session, so the panel is lifted the moment it appears.
LIFT_BELOW = 101          # anything below the notch window
LIFT_TO = 130             # safely above the notch, below the HUD overlay
_LIFT = {"cls": None, "seen": set()}


def _lift_class():
    """One NSObject whose tick lifts a visible modal panel of this process."""
    if _LIFT["cls"] is not None:
        return _LIFT["cls"]
    import AppKit

    class DialogLift(AppKit.NSObject):
        def tick_(self, timer):
            try:
                app = AppKit.NSApp()
                if app is None:
                    return
                for win in (app.windows() or []):
                    try:
                        num = int(win.windowNumber())
                        if num in _LIFT["seen"]:
                            continue
                        if not win.isVisible():
                            continue
                        lvl = win.level()
                        if lvl is None or lvl >= LIFT_BELOW:
                            continue
                        cls = str(win.className())
                        # only the modal panels macOS shows for the web view —
                        # never a plain NSPanel / tooltip / HUD of another feature
                        if cls not in ("_NSAlertPanel", "NSOpenPanel", "NSSavePanel",
                                       "NSPrintPanel"):
                            continue
                        win.setLevel_(LIFT_TO)
                        _LIFT["seen"].add(num)
                        _warn("lifted native panel %s (#%s) %s -> %s"
                              % (cls, num, lvl, LIFT_TO))
                    except Exception:
                        pass
            except Exception:
                pass

    _LIFT["cls"] = DialogLift
    return DialogLift

class NotchWindow:
    """Owns the native NSWindow: its level, its frame and the smooth resize."""

    def __init__(self, web=None, title="Jdive"):
        self.web = web
        self.title = title
        self.win = None
        self.native = None
        self.state = "pill"
        self.errors = []
        self._lift_target = None
        self._lift_timer = None
        self._drag = None
        self._resize = None
        self._anim = None
        self._timer = None
        self._keep = None            # keeps the NSTimer target alive
        self._monitor = None         # local mouse-down monitor

    # ── geometry ────────────────────────────────────────────────────────────
    def geom(self):
        try:
            import AppKit
            f = AppKit.NSScreen.mainScreen().frame()
            return float(f.size.width), float(f.size.height)
        except Exception:
            return 1440.0, 900.0

    def info(self):
        try:
            fr = self.native.frame()
            frame = [float(fr.origin.x), float(fr.origin.y),
                     float(fr.size.width), float(fr.size.height)]
        except Exception:
            frame = None
        return {"state": self.state, "frame": frame, "errors": self.errors[-4:]}

    # ── main-thread plumbing ────────────────────────────────────────────────
    @staticmethod
    def _on_main(fn):
        """Run ``fn`` on the Cocoa main thread — inline if we are already
        there, otherwise queued on the main run loop (works both before and
        after the loop starts)."""
        try:
            import AppKit  # noqa: F401
            if threading.current_thread() is threading.main_thread():
                try:
                    fn()
                except Exception as e:
                    _warn("main call failed: %s: %s" % (type(e).__name__, e))
                    return False
                return True
            holder = _main_call_class().alloc().init()
            holder.fn = fn
            holder.performSelectorOnMainThread_withObject_waitUntilDone_(
                "call:", None, False)
            return True
        except Exception as e:
            _warn("_on_main %s: %s" % (type(e).__name__, e))
        return False

    def _safe(self, label, fn):
        try:
            fn()
        except Exception as e:
            msg = "%s: %s: %s" % (label, type(e).__name__, e)
            self.errors.append(msg)
            _warn(msg)

    # ── attach ──────────────────────────────────────────────────────────────
    def attach(self, win):
        """Called from the pywebview start hook, once the window exists."""
        self.win = win
        deadline = time.time() + 10.0
        while time.time() < deadline:
            try:
                self.native = getattr(win, "native", None)
            except Exception:
                self.native = None
            if self.native is not None:
                break
            time.sleep(0.02)
        if self.native is None:
            self._warn("no native window")
            return False
        self._on_main(self._configure)
        return True

    def _configure(self):
        """Make the window a notch: borderless, transparent, above the menu bar."""
        try:
            import AppKit
        except Exception as e:
            self._warn("AppKit: %s" % e)
            return
        w = self.native
        if w is None:
            return
        cv = None
        try:
            cv = w.contentView()
        except Exception:
            pass
        # a titled window has a 28px dead strip at the top that eats clicks —
        # borderless is the only way the pill reacts everywhere
        self._safe("style", lambda: w.setStyleMask_(AppKit.NSWindowStyleMaskBorderless))
        try:
            if cv is not None and w.contentView() is None:
                w.setContentView_(cv)
        except Exception:
            pass
        self._safe("clear", lambda: w.setOpaque_(False))
        self._safe("bg", lambda: w.setBackgroundColor_(AppKit.NSColor.clearColor()))
        self._safe("shadow", lambda: w.setHasShadow_(True))
        self._safe("level", lambda: w.setLevel_(AppKit.NSPopUpMenuWindowLevel))
        self._safe("spaces", lambda: w.setCollectionBehavior_(
            AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces |
            AppKit.NSWindowCollectionBehaviorStationary |
            AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary))
        self._safe("movable", lambda: w.setMovableByWindowBackground_(False))
        self._safe("anim-behaviour", lambda: w.setAnimationBehavior_(
            AppKit.NSWindowAnimationBehaviorNone))
        self._safe("title", lambda: w.setTitle_(self.title))
        self._safe("place", lambda: self._place(animate=False, force_top=TOP_INSET))
        self._safe("monitor", self._install_click_monitor)
        self._safe("dialog-lift", self._install_dialog_lift)
        try:
            fr = w.frame()
            _warn("ready — %.0fx%.0f at (%.0f,%.0f) level %s"
                  % (fr.size.width, fr.size.height, fr.origin.x, fr.origin.y, w.level()))
        except Exception:
            pass

    def _install_dialog_lift(self):
        """Keep macOS's own panels (file pickers, alerts) above the notch."""
        try:
            import AppKit
            cls = _lift_class()
            self._lift_target = cls.alloc().init()
            t = AppKit.NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
                0.1, self._lift_target, b"tick:", None, True)
            AppKit.NSRunLoop.mainRunLoop().addTimer_forMode_(
                t, AppKit.NSRunLoopCommonModes)
            self._lift_timer = t
        except Exception as e:
            _warn("dialog lift: %s: %s" % (type(e).__name__, e))

    def _install_click_monitor(self):
        """Open the notch on the very first click.

        macOS normally spends the first click on an inactive window just to
        activate it.  The local monitor sees the mouse-down *before* dispatch,
        so the pill opens either way — and it only ever acts on the pill, never
        on the panel (the page keeps handling every other click itself).
        """
        if self._monitor is not None:
            return
        import AppKit

        def handler(event):
            try:
                if self.state == "pill" and event.window() == self.native:
                    loc = event.locationInWindow()
                    h = float(self.native.frame().size.height)
                    if loc.y >= h - 44.0:                 # the bar / the pill
                        try:
                            self.native.makeKeyAndOrderFront_(None)
                            AppKit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
                        except Exception:
                            pass
                        # Hand the point to the shell: Record / Stop take the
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
                        return None                        # consumed — the shell decided
            except Exception as e:
                _warn("click monitor: %s: %s" % (type(e).__name__, e))
            return event

        self._monitor = AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            AppKit.NSEventMaskLeftMouseDown, handler)

    # ── frame maths ─────────────────────────────────────────────────────────
    def _target(self, state=None, size=None, force_top=None):
        """The frame the window should have — keeps its centre and its top."""
        tw, th = tuple(size) if size else SIZES.get(state or self.state, SIZES["pill"])
        sw, sh = self.geom()
        try:
            cur = self.native.frame()
            cx = cur.origin.x + cur.size.width / 2.0
            top = sh - (cur.origin.y + cur.size.height)
        except Exception:
            cx, top = sw / 2.0, TOP_INSET
        if force_top is not None:
            top = force_top
        tw = max(120.0, min(float(sw), float(tw)))
        th = max(30.0, min(float(sh), float(th)))
        top = max(0.0, min(top, max(0.0, sh - th)))
        x = max(0.0, min(sw - tw, cx - tw / 2.0))
        return (x, sh - top - th, tw, th)          # Cocoa: bottom-left origin

    def _place(self, animate=True, state=None, size=None, force_top=None):
        if self.native is None:
            return
        try:
            cur = self.native.frame()
            x0, y0 = float(cur.origin.x), float(cur.origin.y)
            w0, h0 = float(cur.size.width), float(cur.size.height)
        except Exception:
            x0 = y0 = w0 = h0 = 0.0
        x1, y1, w1, h1 = self._target(state, size, force_top)
        if (not animate) or abs(w1 - w0) < 1 and abs(h1 - h0) < 1:
            self._anim = None
            import AppKit
            self.native.setFrame_display_(AppKit.NSMakeRect(x1, y1, w1, h1), True)
            return
        self._anim = {"x0": x0, "y0": y0, "w0": w0, "h0": h0,
                      "x1": x1, "y1": y1, "w1": w1, "h1": h1,
                      "t0": time.time(), "dur": ANIM}
        self._start_ticker()

    # ── the mouse / animation ticker ────────────────────────────────────────
    def _start_ticker(self):
        if self._timer is not None:
            try:
                self._timer.invalidate()
            except Exception:
                pass
        target = _tick_class().alloc().init()
        target.notch = self
        self._keep = target                      # the timer keeps it alive too
        try:
            self._timer = _appkit().NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                1.0 / float(FPS), target, "tick:", None, True)
        except Exception as e:
            _warn("timer: %s" % e)

    def _tick(self):
        """One step: advance the size animation and/or follow the mouse."""
        keep = False
        if self._anim is not None:
            keep = self._anim_step()
        if self._drag is not None or self._resize is not None:
            try:
                from AppKit import NSEvent
                if NSEvent.pressedMouseButtons() == 0:
                    self._drag = self._resize = None
                else:
                    self._mouse_step()
                    keep = True
            except Exception as e:
                _warn("mouse: %s" % e)
                self._drag = self._resize = None
        return keep

    def _anim_step(self):
        a = self._anim
        if not a:
            return False
        p = (time.time() - a["t0"]) / max(0.001, a["dur"])
        if p > 1.0:
            p = 1.0
        e = 1.0 - (1.0 - p) ** 3                # ease-out cubic — settles softly
        x = a["x0"] + (a["x1"] - a["x0"]) * e
        y = a["y0"] + (a["y1"] - a["y0"]) * e
        w = a["w0"] + (a["w1"] - a["w0"]) * e
        h = a["h0"] + (a["h1"] - a["h0"]) * e
        try:
            import AppKit
            self.native.setFrame_display_(AppKit.NSMakeRect(x, y, w, h), True)
        except Exception as e2:
            _warn("anim: %s" % e2)
            self._anim = None
            return False
        if p >= 1.0:
            self._anim = None
            return False
        return True

    def _mouse_step(self):
        from AppKit import NSEvent
        cur = NSEvent.mouseLocation()
        sw, sh = self.geom()
        if self._drag is not None:
            d = self._drag
            f0 = d["f0"]
            x = f0.origin.x + (cur.x - d["m0"].x)
            y = f0.origin.y + (cur.y - d["m0"].y)
            x = max(0.0, min(sw - f0.size.width, x))
            y = max(0.0, min(sh - f0.size.height, y))
            import AppKit
            self.native.setFrameOrigin_(AppKit.NSMakePoint(x, y))
            return
        r = self._resize
        f0 = r["f0"]
        nw = f0.size.width + (cur.x - r["m0"].x)
        nh = f0.size.height - (cur.y - r["m0"].y)
        nw = max(MIN_SIZE[0], min(sw - f0.origin.x, nw))
        nh = max(MIN_SIZE[1], min(sh, nh))
        top = f0.origin.y + f0.size.height
        import AppKit
        self.native.setFrame_display_(AppKit.NSMakeRect(f0.origin.x, top - nh, nw, nh), True)

    # ── API ─────────────────────────────────────────────────────────────────
    def set_state(self, state, size=None):
        if state not in SIZES:
            state = "pill"
        self.state = state
        size = tuple(size) if size else None
        self._on_main(lambda: self._place(True, state, size))
        return {"ok": True, "state": state}

    def begin(self, kind):
        """Start a mouse-driven drag (move the notch) or resize (drag corner)."""
        self._on_main(lambda: self._begin_main(kind))
        return {"ok": True}

    def _begin_main(self, kind):
        try:
            from AppKit import NSEvent
        except Exception as e:
            _warn("NSEvent: %s" % e)
            return
        if self.native is None:
            return
        base = {"m0": NSEvent.mouseLocation(), "f0": self.native.frame()}
        self._anim = None
        self._drag = dict(base) if kind == "drag" else None
        self._resize = dict(base) if kind == "resize" else None
        self._start_ticker()


# ── pywebview start-up ──────────────────────────────────────────────────────
def _post_start(notch):
    """Runs on a worker thread once pywebview's loop is live."""
    deadline = time.time() + 10.0
    while time.time() < deadline:
        if notch.native is not None:
            break
        try:
            notch.native = getattr(notch.win, "native", None)
        except Exception:
            notch.native = None
        time.sleep(0.05)
    notch._on_main(notch._configure)


def run_notch_window(web, url, title=None):
    """Open Jdive in its notch window.  Blocks until the window is closed."""
    import webview
    base = url.rstrip("/")
    shell = base + "/jdive"
    title = title or "Jdive — AI Agent Automation Harness"
    notch = NotchWindow(web=web, title=title)
    sw, sh = notch.geom()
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
        y0 = int(TOP_INSET)
    win = webview.create_window(
        title, shell,
        width=w0, height=h0, x=x0, y=y0,
        min_size=(200, 30),
        frameless=True, transparent=True, on_top=True,
        resizable=False, easy_drag=False, shadow=False,
        focus=True, background_color="#000000",
        text_select=True, confirm_close=False,
        js_api=_Api(notch))
    notch.win = win
    try:
        if web is not None:
            web.window = win
            web.notch = notch
    except Exception:
        pass
    try:
        webview.start(func=_post_start, args=(notch,), gui="cocoa", debug=False)
    except TypeError as e:
        _warn("webview.start(func=…) fell back: %s" % e)
        webview.start()
    finally:
        try:
            if web is not None:
                web.ptt.shutdown()
        except Exception:
            pass
    return 0

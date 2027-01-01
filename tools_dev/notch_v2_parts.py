"""Write the Jdive v2 notch shell (spec: pill 260x36 · panel 480x470 · voice 500x340 · wide 940x784)."""
import io, re

GEOMETRY = r'''# ── geometry ────────────────────────────────────────────────────────────────
#  Three states, one surface (see the ASCII spec in Jdive_NOTES.md):
#
#     pill   260 x  36   r18   brand + token burn + mic + status dot
#     panel  480 x 470   r24   what the agent is doing right now
#     voice  500 x 340   r24   listening: waveform + transcript
#     wide   940 x 784   r24   the whole app (the iframe, loaded on demand)
#
SIZES = {
    "pill":  (260, 36),
    "panel": (480, 470),
    "voice": (500, 340),
    "wide":  (940, 784),
}
#  The iframe is only shown in `wide`, so it never reflows while the notch
#  morphs: the shell hides it in the other states instead of resizing it.
FRAME_SIZES = {"pill": None, "panel": None, "voice": None, "wide": None}
MIN_SIZE = (640, 420)           # only `wide` is resizable
TOP_INSET = 8.0                 # 8 px below the menu bar / physical notch
ANIM = 0.22                     # seconds per morph  (--dur-2)
FPS = 90                        # animation / drag tracking rate
'''

SHELL_CSS = r'''SHELL_CSS = r"""
/* ═══ Jdive v2 notch shell ═══════════════════════════════════════════════
   Everything below reads the SAME tokens as the app UI (core/design.py is
   prepended by shell_html()), so the pill and the panel are one surface.   */
*{box-sizing:border-box;-webkit-user-select:none;user-select:none}
html,body{margin:0;padding:0;height:100%;background:transparent;overflow:hidden}
body{font:var(--fs-sm)/1.3 -apple-system,BlinkMacSystemFont,'SF Pro Text','Helvetica Neue',system-ui,sans-serif;
  color:var(--text);-webkit-font-smoothing:antialiased;cursor:default}

#island{position:absolute;inset:0;display:flex;flex-direction:column;overflow:hidden;
  background:linear-gradient(180deg,var(--shell-top) 0%,var(--shell-bottom) 100%);
  border:1px solid var(--shell-line);border-top:none;
  border-radius:0 0 var(--r-lg) var(--r-lg);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.06),inset 0 1px 0 rgba(255,255,255,.05),
             0 12px 32px rgba(0,0,0,.45);
  transition:border-radius var(--dur-2) var(--ease-expand);}
/* real vibrancy when the engine can do it, silent fallback when it cannot */
@supports (backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px)){
  #island{background:color-mix(in srgb,var(--shell-top) 78%,transparent);
    -webkit-backdrop-filter:blur(24px) saturate(1.4);backdrop-filter:blur(24px) saturate(1.4);}
}
body.st-pill #island{border-radius:0 0 var(--r-pill) var(--r-pill)}
body.st-pill #island{border:1px solid var(--shell-line);border-top:none}

#glow{position:absolute;left:50%;top:-6px;width:220px;height:70px;transform:translateX(-50%);
  pointer-events:none;transition:opacity var(--dur-3) var(--ease-out);
  background:radial-gradient(ellipse at 50% 0%,var(--shell-glow),transparent 70%);
  opacity:.8}
body.st-pill #glow{opacity:.55}
body.busy #glow{opacity:1;background:radial-gradient(ellipse at 50% 0%,var(--shell-glow-busy),transparent 70%)}
body.live #glow{opacity:1;background:radial-gradient(ellipse at 50% 0%,var(--shell-glow-live),transparent 70%)}

/* ── the pill / title bar (36 px) ─────────────────────────────────────── */
#bar{position:relative;z-index:5;flex:0 0 auto;height:36px;display:flex;align-items:center;
  gap:8px;padding:0 10px 0 12px;cursor:pointer}
body.st-panel #bar,body.st-voice #bar,body.st-wide #bar{height:44px;padding:0 12px 0 14px}
#brand{display:flex;align-items:center;gap:7px;pointer-events:none;flex:0 0 auto}
.orb{width:14px;height:14px;border-radius:var(--r-pill);flex:0 0 14px;
  background:radial-gradient(circle at 33% 27%,#a8c8ff 0%,#5b8cff 48%,#7c4dff 100%);
  box-shadow:0 0 12px rgba(91,140,255,.5),inset 0 0 0 1px rgba(255,255,255,.16);
  transition:transform var(--dur-2) var(--ease-expand),box-shadow var(--dur-2) var(--ease-out)}
body.busy .orb{animation:orb 1.15s var(--ease-expand) infinite}
body.err .orb{background:radial-gradient(circle at 33% 27%,#ffb4b4,#ef4444 60%,#7f1d1d);
  box-shadow:0 0 12px rgba(239,68,68,.6),inset 0 0 0 1px rgba(255,255,255,.16)}
body.strict .orb{outline:1.5px solid var(--warning);outline-offset:1.5px}
@keyframes orb{0%,100%{transform:scale(1)}50%{transform:scale(.82)}}
.nm{font-size:var(--fs-sm);font-weight:650;letter-spacing:.2px;line-height:1;
  background:var(--brand-grad);-webkit-background-clip:text;background-clip:text;
  -webkit-text-fill-color:transparent}
body.st-pill .nm{font-size:var(--fs-sm)}
#burn{display:flex;align-items:center;gap:4px;font-size:var(--fs-2xs);color:var(--dim2);
  font-variant-numeric:tabular-nums;flex:0 0 auto}
#burn b{color:var(--text2);font-weight:600}
#stat{display:flex;align-items:center;gap:6px;min-width:0;overflow:hidden;
  font-size:var(--fs-xs);color:var(--dim2);letter-spacing:.1px}
.sdot{width:6px;height:6px;border-radius:var(--r-pill);flex:0 0 6px;background:#3d4759;
  transition:background var(--dur-2) var(--ease-out),box-shadow var(--dur-2) var(--ease-out)}
body.busy .sdot{background:var(--primary);box-shadow:0 0 10px var(--primary);animation:blink 1.15s var(--ease-expand) infinite}
body.live .sdot{background:var(--success);box-shadow:0 0 10px var(--success)}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.35}}
#stxt{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.grow{flex:1 1 auto;min-width:4px}

#tools{display:flex;align-items:center;gap:4px;flex:0 0 auto;
  opacity:0;transform:translateY(-2px);pointer-events:none;
  transition:opacity var(--dur-2) var(--ease-out),transform var(--dur-2) var(--ease-out)}
body.st-panel #tools,body.st-voice #tools,body.st-wide #tools{opacity:1;transform:none;pointer-events:auto}
/* hover on the pill reveals the single most useful action (120 ms ease-out) */
body.st-pill:hover #tools{opacity:1;transform:none;pointer-events:auto}
#tools button,#pill-open{width:26px;height:26px;padding:0;border-radius:var(--r-sm);cursor:pointer;
  border:1px solid var(--shell-line);background:rgba(255,255,255,.055);
  color:var(--text2);line-height:1;display:grid;place-items:center;font-family:inherit;
  transition:background var(--dur-1) var(--ease-out),color var(--dur-1) var(--ease-out),
             transform var(--dur-1) var(--ease-out)}
#tools button:hover,#pill-open:hover{background:rgba(255,255,255,.14);color:var(--text)}
#tools button:active,#pill-open:active{transform:scale(.9)}

/* ── panel body ───────────────────────────────────────────────────────── */
#stage{position:relative;flex:1 1 auto;min-height:0;overflow:hidden;display:none}
body.st-wide #stage,body.st-panel #stage,body.st-voice #stage{display:block}
#frame{position:absolute;inset:0;width:100%;height:100%;border:0;display:none;
  background:var(--bg)}
body.st-wide #frame{display:block}

/* panel (480x470) and voice (500x340) are drawn here, not in the frame */
#panel,#voice{position:absolute;inset:0;display:none;flex-direction:column;min-height:0}
body.st-panel #panel{display:flex}
body.st-voice #voice{display:flex}
body.st-wide #panel,body.st-wide #voice{display:none}

#p-head{padding:0 16px 6px;border-bottom:1px solid var(--shell-line)}
#p-title{font-size:var(--fs-md);font-weight:650;letter-spacing:var(--tracking-tight);
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#p-sub{font-size:var(--fs-2xs);color:var(--dim2);margin-top:2px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.badge{display:inline-flex;align-items:center;gap:3px;font-size:var(--fs-2xs);
  font-weight:700;letter-spacing:var(--tracking-wide);padding:2px 6px;border-radius:var(--r-xs);
  border:1px solid var(--warn-bg);color:var(--warning);background:var(--warn-bg);
  vertical-align:middle;margin-left:6px}
#p-act{flex:1 1 auto;min-height:0;overflow-y:auto;padding:10px 16px 4px}
.lbl{font-size:var(--fs-2xs);letter-spacing:var(--tracking-wide);color:var(--dim2);
  text-transform:uppercase;font-weight:700;margin:0 0 6px}
.step{display:flex;align-items:flex-start;gap:8px;padding:4px 0;font-size:var(--fs-xs);
  color:var(--text2);line-height:1.35}
.step .ic-svg{flex:0 0 14px;margin-top:1px;opacity:.9}
.step.running{color:var(--text)}
.step.running .ic-svg{color:var(--primary)}
.step.ok .ic-svg{color:var(--success)}
.step.fail .ic-svg{color:var(--danger)}
.step .n{color:var(--dim2);font-variant-numeric:tabular-nums;flex:0 0 auto}
.step .d{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#p-empty{font-size:var(--fs-xs);color:var(--dim2);padding:14px 0}

#p-tok{flex:0 0 auto;padding:10px 16px;border-top:1px solid var(--shell-line);
  background:rgba(255,255,255,.02)}
#p-tok .row{display:flex;align-items:baseline;gap:8px;font-size:var(--fs-xs);color:var(--dim2)}
#p-tok .big{font-size:var(--fs-md);font-weight:700;color:var(--text);font-variant-numeric:tabular-nums}
#p-tok .sub{font-size:var(--fs-2xs);color:var(--dim2);margin-top:3px}
#p-tok .bar{height:3px;border-radius:var(--r-pill);background:rgba(255,255,255,.08);
  margin-top:7px;overflow:hidden}
#p-tok .bar i{display:block;height:100%;width:0%;border-radius:var(--r-pill);
  background:linear-gradient(90deg,var(--primary),var(--accent));
  transition:width var(--dur-3) var(--ease-out)}

#p-foot{flex:0 0 auto;display:grid;grid-template-columns:repeat(4,1fr);gap:6px;
  padding:10px 12px 12px;border-top:1px solid var(--shell-line)}
#p-foot button{height:var(--tap);min-height:var(--tap);border-radius:var(--r-md);cursor:pointer;
  border:1px solid var(--shell-line);background:rgba(255,255,255,.05);color:var(--text2);
  font-family:inherit;font-size:var(--fs-2xs);font-weight:600;display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:3px;
  transition:background var(--dur-1) var(--ease-out),color var(--dur-1) var(--ease-out),
             border-color var(--dur-1) var(--ease-out),transform var(--dur-1) var(--ease-out)}
#p-foot button:hover{background:rgba(255,255,255,.11);color:var(--text)}
#p-foot button:active{transform:scale(.97)}
#p-foot button.danger{color:var(--bad-fg);border-color:var(--bad-line);background:var(--bad-bg)}
#p-foot button.danger:hover{background:color-mix(in srgb,var(--danger) 26%,transparent)}
#p-foot button[disabled]{opacity:.42;cursor:default}

/* ── voice state (500x340) ────────────────────────────────────────────── */
#v-head{display:flex;align-items:center;gap:8px;padding:0 18px 8px}
#v-dot{width:8px;height:8px;border-radius:var(--r-pill);background:var(--success);
  box-shadow:0 0 10px var(--success);animation:blink 1.2s var(--ease-expand) infinite}
#v-state{font-size:var(--fs-xs);font-weight:700;letter-spacing:var(--tracking-wide)}
#v-lang{margin-left:auto;font-size:var(--fs-2xs);color:var(--dim2);letter-spacing:var(--tracking-wide)}
#v-wave{display:flex;align-items:center;justify-content:center;gap:3px;height:76px;
  padding:0 18px;flex:0 0 auto}
#v-wave i{display:block;width:3px;border-radius:var(--r-pill);background:var(--primary);
  opacity:.85;height:10%;animation:wave 1.1s var(--ease-expand) infinite}
@keyframes wave{0%,100%{height:12%;opacity:.55}50%{height:88%;opacity:1}}
body:not(.rec) #v-wave i{animation-play-state:paused;height:14%;opacity:.35}
#v-body{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;padding:0 18px}
#v-tr{flex:1 1 auto;min-height:0;overflow-y:auto;font-size:var(--fs-base);line-height:var(--lh-base);
  color:var(--text);white-space:pre-wrap;word-break:break-word;
  border-top:1px solid var(--shell-line);padding-top:10px}
#v-tr:empty::before{content:'listening…';color:var(--dim2)}
#v-foot{flex:0 0 auto;display:grid;grid-template-columns:1fr 1fr 1.2fr;gap:8px;
  padding:10px 18px 14px}
#v-foot button{height:var(--tap);border-radius:var(--r-md);cursor:pointer;font-family:inherit;
  font-size:var(--fs-xs);font-weight:600;border:1px solid var(--shell-line);
  background:rgba(255,255,255,.05);color:var(--text2);display:flex;align-items:center;
  justify-content:center;gap:6px;
  transition:background var(--dur-1) var(--ease-out),color var(--dur-1) var(--ease-out),
             transform var(--dur-1) var(--ease-out)}
#v-foot button:hover{background:rgba(255,255,255,.11);color:var(--text)}
#v-foot button:active{transform:scale(.97)}
#v-foot button.go{background:var(--primary);border-color:var(--primary);color:#fff}
#v-foot button.go:hover{background:color-mix(in srgb,var(--primary) 86%,white)}
#v-hint{text-align:center;font-size:var(--fs-2xs);color:var(--dim2);padding:0 18px 10px}

/* focus ring — same as the app (2 px primary, 2 px offset) */
:focus-visible{outline:2px solid var(--primary);outline-offset:2px;border-radius:var(--r-xs)}

#grip{position:absolute;right:0;bottom:0;width:22px;height:22px;z-index:6;
  cursor:nwse-resize;opacity:0;transition:opacity var(--dur-2) var(--ease-out);
  pointer-events:none}
body.st-wide #grip{opacity:.5;pointer-events:auto}
#grip:hover{opacity:1}
#grip::after{content:'';position:absolute;right:6px;bottom:6px;width:8px;height:8px;
  border-right:1.5px solid rgba(255,255,255,.55);
  border-bottom:1.5px solid rgba(255,255,255,.55);border-radius:0 0 3px 0}

.ic-svg{vertical-align:-2px;fill:none;stroke:currentColor;stroke-width:1.6;
  stroke-linecap:round;stroke-linejoin:round;pointer-events:none}

/* ── reduced motion: no morphing, no pulsing, no waveform ─────────────── */
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation-duration:.01ms !important;animation-iteration-count:1 !important;
    transition-duration:.01ms !important}
  #v-wave i{animation:none;height:30%;opacity:.5}
  body.busy .orb{animation:none}
}
@media (prefers-color-scheme:light){
  body{--shell-top:#ffffff;--shell-bottom:#eef0f6;--text:#14161c;--text2:#3c4250;
       --dim2:#6b7280;--shell-line:rgba(20,30,60,.12)}
}
"""
'''

SHELL_JS = r'''SHELL_JS = r"""
(function(){
  'use strict';
  var S = { state:'pill', running:false, strict:false, err:false, needs:false,
            steps:[], tokens:{burn:0,total:0,cost:0,calls:0,session:0},
            voice:{state:'idle',recording:false,partial:'',last:'',lang:'',key:''},
            title:'', model:'', profile:'', dataAt:0 };

  function $(id){ return document.getElementById(id); }
  function fr(){ return $('frame'); }
  function doc(){ try{ return fr().contentDocument; }catch(e){ return null; } }
  function api(){ try{ return (window.pywebview && window.pywebview.api) || null; }catch(e){ return null; } }
  function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){
      return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]; }); }
  function num(n){
    n = Number(n)||0;
    if (n >= 1e6) return (n/1e6).toFixed(1)+'M';
    if (n >= 1e3) return (n/1e3).toFixed(1)+'K';
    return String(Math.round(n));
  }

  /* ── icons: same Prism family as the app, one <symbol> sprite ───────── */
  var ICONS = __ICONS__;
  function sprite(){
    if (document.getElementById('ji-sprite')) return;
    var NS='http://www.w3.org/2000/svg', s=document.createElementNS(NS,'svg');
    s.id='ji-sprite'; s.setAttribute('aria-hidden','true');
    s.style.cssText='position:absolute;width:0;height:0;overflow:hidden';
    var buf='';
    for (var k in ICONS) buf += '<symbol id="ji-'+k+'" viewBox="0 0 20 20">'+ICONS[k]+'</symbol>';
    s.innerHTML = buf; document.body.insertBefore(s, document.body.firstChild);
  }
  function ic(name, size){
    var n = size||15;
    return '<svg class="ic-svg" width="'+n+'" height="'+n+'" viewBox="0 0 20 20" '+
      'aria-hidden="true" focusable="false"><use href="#ji-'+name+'"/></svg>';
  }

  /* ── the iframe is created on the first expansion, never at boot ────── */
  var frameReady = false;
  function ensureFrame(){
    if (frameReady) return;
    var f = fr();
    if (!f) return;
    frameReady = true;
    f.src = '/';
    f.addEventListener('load', function(){ focusComposerSoon(); });
  }
  function focusComposerSoon(){
    setTimeout(function(){
      try{
        var d = doc(); if (!d) return;
        var a = d.activeElement;
        if (a && a.tagName && a.tagName !== 'BODY') return;
        var i = d.getElementById('input');
        if (i && i.offsetParent !== null) i.focus();
      }catch(e){}
    }, 260);
  }

  /* ── state switching ─────────────────────────────────────────────────── */
  function setState(s, quiet){
    if (!SIZES_KEYS[s]) s = 'pill';
    var was = S.state; S.state = s;
    var b = document.body;
    b.classList.remove('st-pill','st-panel','st-voice','st-wide');
    b.classList.add('st-'+s);
    if (s === 'wide') ensureFrame();
    if (!quiet){ var a = api(); if (a && a.set_state){ try{ a.set_state(s); }catch(e){} } }
    if (was !== 'wide' && s === 'wide') focusComposerSoon();
    paint();
  }
  var SIZES_KEYS = {pill:1,panel:1,voice:1,wide:1};

  /* ── paint ───────────────────────────────────────────────────────────── */
  function paint(){
    var b = document.body;
    b.classList.toggle('busy', !!S.running);
    b.classList.toggle('live', !!S.needs);
    b.classList.toggle('strict', !!S.strict);
    b.classList.toggle('err', !!S.err);
    b.classList.toggle('rec', !!(S.voice && S.voice.recording));

    /* pill line: token burn + a one-word status */
    var burn = $('burn');
    if (burn) burn.innerHTML = '<b>'+num(S.tokens.burn)+'</b>/m';
    var t = 'idle';
    if (S.err) t = 'error';
    else if (S.running) t = 'working…';
    else if (S.voice && S.voice.recording) t = 'listening…';
    else if (S.needs) t = 'needs you';
    else if (S.profile) t = S.profile;
    var st = $('stxt');
    if (st && st.textContent !== t) st.textContent = t;

    if (S.state === 'panel') paintPanel();
    if (S.state === 'voice') paintVoice();
  }

  function paintPanel(){
    var ti = $('p-title');
    if (ti) ti.innerHTML = esc(S.title || 'Jdive') +
      (S.strict ? '<span class="badge">'+ic('spark',11)+' STRICT</span>' : '');
    var sub = $('p-sub');
    if (sub) sub.textContent = [S.model || 'no model set',
                                S.profile ? ('profile · ' + S.profile) : '',
                                S.running ? 'running' : 'idle']
                               .filter(Boolean).join(' · ');

    var act = $('p-act');
    if (act){
      var rows = S.steps || [];
      if (!rows.length){
        act.innerHTML = '<p class="lbl">Activity</p>' +
          '<div id="p-empty">Nothing running. Ask Jdive something and the steps appear here.</div>';
      } else {
        var h = '<p class="lbl">Activity</p>';
        rows.forEach(function(s, k){
          var name = s.state === 'ok' ? 'check' : (s.state === 'fail' ? 'close' :
                     (s.state === 'running' ? 'step' : 'dot'));
          if (s.state === 'running') name = 'step';
          h += '<div class="step '+esc(s.state)+(k===rows.length-1?' last':'')+'">' +
               ic(name,14) + '<span class="n">['+s.i+'/'+s.total+']</span>' +
               '<span class="d">'+esc(s.desc)+'</span></div>';
        });
        act.innerHTML = h;
      }
    }

    var tk = $('p-tok');
    if (tk){
      var pct = Math.min(100, Math.round((S.tokens.burn / 8000) * 100));
      tk.innerHTML =
        '<div class="row"><span class="big">'+num(S.tokens.burn)+'</span>'+
        '<span>tok / min</span><span class="grow"></span>'+
        '<span>'+num(S.tokens.total)+' this run</span></div>'+
        '<div class="sub">$'+(Number(S.tokens.cost)||0).toFixed(4)+' · '+
        (S.tokens.calls||0)+' calls · '+num(S.tokens.session)+' in this session</div>'+
        '<div class="bar"><i style="width:'+pct+'%"></i></div>';
    }

    var hs = $('p-stop');
    if (hs) hs.disabled = !S.running;
  }

  function paintVoice(){
    var v = S.voice || {};
    var stt = $('v-state');
    if (stt) stt.textContent = v.recording ? 'LISTENING' :
      (v.state === 'processing' ? 'TRANSCRIBING' : 'READY');
    var lang = $('v-lang');
    if (lang) lang.textContent = (v.lang || 'en-US').toUpperCase();
    var tr = $('v-tr');
    if (tr){
      var text = v.partial || v.last || '';
      if (tr.textContent !== text) tr.textContent = text;
    }
  }

  /* ── server → shell ──────────────────────────────────────────────────── */
  function apply(d){
    if (!d) return;
    var n = d.notch || {};
    S.running = !!n.running;
    S.strict = !!n.strict;
    S.model = n.model || S.model;
    S.title = n.title || S.title;
    S.profile = d.profile || '';
    S.steps = n.steps || [];
    if (n.tokens) S.tokens = n.tokens;
    if (n.voice) {
      var v = n.voice;
      S.voice = { state:v.state||'idle', recording:!!v.recording,
                  partial:v.partial||'', last:v.last||'', lang:v.lang||'en-US',
                  key:v.key||'', auto_send:!!v.auto_send };
    }
    var fin = n.finished;
    S.err = !!(fin && fin.success === false);
    S.needs = !!(fin && fin.incomplete);
    S.dataAt = Date.now();
    paint();
  }

  function readStatus(){
    try{
      fetch('/api/status', {cache:'no-store'}).then(function(r){ return r.json(); })
        .then(apply).catch(function(){});
    }catch(e){}
  }

  /* hold-to-talk pushes arrive from Python */
  window.__jmakPttPush = function(st){
    try{ var w = fr().contentWindow; if (w && w.__jmakPttPush) w.__jmakPttPush(st); }catch(e){}
    var state = (st && st.state) ? String(st.state) : '';
    if (state === 'recording' || st && st.recording){
      S.voice.recording = true;
      if (st && st.partial) S.voice.partial = st.partial;
      if (S.state !== 'voice') setState('voice');
    } else if (state === 'processing') {
      S.voice.recording = false;
      if (st && st.partial) S.voice.partial = st.partial;
    } else if (st && (st.last_text || st.final_seq)) {
      S.voice.recording = false;
      S.voice.last = st.last_text || S.voice.last;
      if (st.push_final && S.state === 'voice'){ /* leave the text up to read */ }
    }
    paint();
  };

  window.__jdiveSetState = function(s, quiet){ setState(String(s), quiet === true); };

  /* ── actions ─────────────────────────────────────────────────────────── */
  function hardStop(){
    try{
      fetch('/api/stop', {method:'POST', headers:{'Content-Type':'application/json'},
                          body:'{}'}).catch(function(){});
      var w = fr().contentWindow;
      if (w && typeof w.stopRun === 'function') w.stopRun();
    }catch(e){}
    S.running = false; paint();
  }
  function voiceCancel(){
    try{
      fetch('/api/ptt/stop', {method:'POST', headers:{'Content-Type':'application/json'},
                              body: JSON.stringify({cancel:true})}).catch(function(){});
    }catch(e){}
    S.voice.recording = false; setState('panel');
  }
  function voiceSend(){
    var text = (S.voice.partial || S.voice.last || '').trim();
    if (!text){ voiceCancel(); return; }
    try{
      fetch('/api/run', {method:'POST', headers:{'Content-Type':'application/json'},
                         body: JSON.stringify({input:text, agent:''})}).catch(function(){});
    }catch(e){}
    setState('panel');
  }
  function newChat(){
    try{
      fetch('/api/sessions/new', {method:'POST', headers:{'Content-Type':'application/json'},
                                  body: JSON.stringify({title:''})}).catch(function(){});
      var w = fr().contentWindow;
      if (w && typeof w.newSession === 'function') w.newSession();
    }catch(e){}
    if (S.state === 'pill') setState('panel');
  }

  function boot(){
    sprite();
    var bar = $('bar');
    bar.addEventListener('click', function(e){
      if (e.target.closest && e.target.closest('button')) return;
      if (S.state === 'pill') setState('panel');
      else if (S.state !== 'wide') setState('wide');
    });
    bar.addEventListener('dblclick', function(e){
      if (e.target.closest && e.target.closest('button')) return;
      setState(S.state === 'wide' ? 'panel' : 'wide');
    });
    bar.addEventListener('mousedown', function(e){
      if (e.target.closest && e.target.closest('button')) return;
      if (S.state === 'pill') return;
      var a = api(); if (a && a.drag_begin){ try{ a.drag_begin(); }catch(err){} }
    });
    $('b-new').addEventListener('click', newChat);
    $('b-size').addEventListener('click', function(){ setState(S.state === 'wide' ? 'panel' : 'wide'); });
    $('b-min').addEventListener('click', function(){ setState('pill'); });
    $('b-open').addEventListener('click', function(){ setState('wide'); });
    $('p-stop').addEventListener('click', hardStop);
    $('p-voice').addEventListener('click', function(){ setState('voice'); });
    $('p-open').addEventListener('click', function(){ setState('wide'); });
    $('p-new').addEventListener('click', newChat);
    $('v-cancel').addEventListener('click', voiceCancel);
    $('v-again').addEventListener('click', function(){ setState('voice'); });
    $('v-send').addEventListener('click', voiceSend);
    var g = $('grip');
    if (g) g.addEventListener('mousedown', function(e){
      e.preventDefault(); e.stopPropagation();
      var a = api(); if (a && a.resize_begin){ try{ a.resize_begin(); }catch(err){} }
    });
    document.addEventListener('keydown', function(e){
      if (e.key === 'Escape' && S.state !== 'pill') setState(S.state === 'wide' ? 'panel' : 'pill');
    });
    setState('pill', true);
    readStatus();
    setInterval(readStatus, 500);                 /* the spec's 500 ms cadence */
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
"""
'''

SHELL_HTML = r'''SHELL_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<title>Jdive</title>
<style>__TOKENS__</style>
<style>__CSS__</style>
</head>
<body class="st-pill">
<div id="island">
  <div id="glow"></div>
  <div id="bar" title="Jdive — click to open">
    <div id="brand"><span class="orb"></span><span class="nm">Jdive</span></div>
    <div id="burn" title="live token burn rate"><b>0</b>/m</div>
    <div class="grow"></div>
    <div id="stat"><span class="sdot"></span><span id="stxt">idle</span></div>
    <div id="tools">
      <button id="b-open" title="Open the app" aria-label="Open the app">&#8599;</button>
      <button id="b-new" title="New chat" aria-label="New chat">+</button>
      <button id="b-size" title="Bigger / smaller" aria-label="Toggle size">&#8596;</button>
      <button id="b-min" title="Back to the notch" aria-label="Collapse">&#8963;</button>
    </div>
  </div>

  <div id="stage">
    <iframe id="frame" allow="microphone; camera; clipboard-write; autoplay; fullscreen"></iframe>

    <div id="panel" role="region" aria-label="Jdive activity">
      <div id="p-head">
        <div id="p-title">Jdive</div>
        <div id="p-sub">idle</div>
      </div>
      <div id="p-act" aria-live="polite" aria-atomic="false"></div>
      <div id="p-tok"></div>
      <div id="p-foot">
        <button id="p-stop" class="danger" title="Hard stop — cancel the run now">
          <svg class="ic-svg" width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><use href="#ji-stop"/></svg>
          Hard Stop</button>
        <button id="p-voice" title="Hold-to-talk">
          <svg class="ic-svg" width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><use href="#ji-mic"/></svg>
          Voice</button>
        <button id="p-open" title="Open the whole app">
          <svg class="ic-svg" width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><use href="#ji-external"/></svg>
          Open</button>
        <button id="p-new" title="Start a new chat">
          <svg class="ic-svg" width="16" height="16" viewBox="0 0 20 20" aria-hidden="true"><use href="#ji-plus"/></svg>
          New</button>
      </div>
    </div>

    <div id="voice" role="region" aria-label="Jdive listening">
      <div id="v-head">
        <span id="v-dot"></span><span id="v-state">READY</span>
        <span id="v-lang">EN-US</span>
      </div>
      <div id="v-wave" aria-hidden="true"></div>
      <div id="v-body"><div id="v-tr" aria-live="polite" aria-atomic="true"></div></div>
      <div id="v-foot">
        <button id="v-cancel">Cancel</button>
        <button id="v-again">Re-record</button>
        <button id="v-send" class="go">Send
          <svg class="ic-svg" width="15" height="15" viewBox="0 0 20 20" aria-hidden="true"><use href="#ji-send"/></svg>
        </button>
      </div>
      <div id="v-hint">Hold your push-to-talk key anywhere · release to send</div>
    </div>
  </div>
  <div id="grip" title="Drag to resize"></div>
</div>
<script>__JS__</script>
</body>
</html>
"""
'''

src = open('platforms/macos/notch.py', encoding='utf-8').read()

# ── geometry block ─────────────────────────────────────────────────────────
a = src.index("# ── geometry ──")
b = src.index("# ── the shell (pill chrome + frame) ─")
src = src[:a] + GEOMETRY + "\n" + src[b:]

# ── the three shell blocks ─────────────────────────────────────────────────
def cut(start_marker, end_marker):
    global src
    i = src.index(start_marker)
    j = src.index(end_marker, i)
    return i, j

i = src.index("SHELL_CSS = r\"\"\"")
j = src.index("# ── the compact skin painted over the real UI (inside the frame) ──")
src = src[:i] + SHELL_CSS + "\n" + SHELL_JS + "\n" + SHELL_HTML + "\n" + src[j:]

# ── drop the compact skin: `wide` shows the app at its natural size ────────
i = src.index("APP_SKIN_CSS = r\"\"\"")
j = src.index("def shell_html() -> str:")
src = src[:i] + src[j:]

# ── shell_html(): inject design tokens + the icon map ──────────────────────
old_fn = src[src.index("def shell_html() -> str:"):src.index("# ── main-thread plumbing")]
new_fn = '''def shell_html() -> str:
    """The page the notch window loads.

    Design tokens come from ``core.design`` (the same sheet the app UI uses),
    the icon paths come from ``app.ICON_DEFS`` — one family for pill, panel
    and app alike.  The iframe is NOT created here: the shell adds it the
    first time the user opens the full app (``wide``).
    """
    import json as _json
    try:
        from core import design as _design
        tokens = _design.tokens_css() + _design.BASE_CSS
    except Exception:
        tokens = ""
    try:
        icons = _icon_defs()
    except Exception:
        icons = {}
    return (SHELL_HTML
            .replace("__TOKENS__", tokens)
            .replace("__CSS__", SHELL_CSS)
            .replace("__JS__", SHELL_JS.replace("__ICONS__", _json.dumps(icons))))


def _icon_defs() -> dict:
    """Pull the icon paths out of the app's ICON_DEFS so the notch uses the
    very same Prism family (no second copy to keep in sync)."""
    import re as _re
    try:
        src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))), "app.py"), encoding="utf-8").read()
    except Exception:
        return {}
    m = _re.search(r"const ICON_DEFS = \\{(.*?)\\n\\};", src, _re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).split("\\n"):
        mm = _re.match(r"\\s*([a-z0-9_]+):\\s*'(.*)',?\\s*$", line)
        if mm:
            out[mm.group(1)] = mm.group(2)
    return out


'''
src = src.replace(old_fn, new_fn)

# ── os import (used by _icon_defs) ─────────────────────────────────────────
if "\nimport os" not in src:
    src = src.replace("import sys\nimport threading", "import os\nimport sys\nimport threading", 1)

open('platforms/macos/notch.py', 'w', encoding='utf-8').write(src)
print("notch shell rewritten:", len(src), "bytes")

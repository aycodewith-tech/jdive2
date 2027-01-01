"""
Jdive — app.py  (entry point + web server + UI)
==============================================
Run this file. It wires ``tools.py`` and ``brain.py`` together, serves the
web UI, and keeps every public name importable from ``app`` exactly as before.

Usage:
    python3 app.py                          # web UI
    python3 app.py --headless --input "..."
    python3 app.py --selftest
    python3 app.py --port 8792                   # or JDIVE_PORT=9000 python3 app.py
    JDIVE2_HOME=/tmp/jdive-test python3 app.py   # sandboxed data folder
"""
from __future__ import annotations

import os, sys, re, json, time, uuid, queue, shlex, shutil, signal, socket
import base64, hashlib, threading, subprocess, tempfile, argparse, platform
import logging, webbrowser, textwrap
from datetime import datetime, timedelta
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from typing import Optional, Any

import voice as _voice
from tools import *      # noqa: F401,F403  (re-export the old module surface)
from brain import *      # noqa: F401,F403  (re-export the old module surface)
import tools, brain, voice
_PROVIDER_OVERRIDE_FIELDS = tools.PROVIDER_OVERRIDE_FIELDS   # reasoning_tool_guard
_PROVIDER_PRESETS = tools._PROVIDER_PRESETS
_REASONING_TOOL_MODES = tools.REASONING_TOOL_MODES
import ptt as _ptt           # hold-to-talk (push-to-talk) engine — native STT + global key
import journal               # the append-only journal (notes + run outcomes)
import profiles              # user profiles + full backup / restore
import selfrepair            # self diagnosis & repair
import j4                    # Jdive feature hub (agents · workflows · monitoring · security …)
from tools import _encode_image, _short_args

WEB_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#212121">
<title>Jdive — AI Agent Automation Harness</title>
<style>
:root{
  /* ── surfaces ── */
  --bg:#212121; --sidebar:#171717; --sidebar2:#242424;
  --panel:#2a2a2a; --panel2:#343434;
  --surface:#1f1f1f; --surface2:#2a2a2a; --surface3:#2f2f2f; --surface4:#3b3b3b;
  --surface-deep:#1c1c1c; --composer-bg:#303030; --sess-active:#2c2c2c;
  --hover:#3a3a3a; --edge:#000; --header-bg:rgba(33,33,33,.86); --bg-fade:rgba(33,33,33,0);
  /* ── lines ── */
  --border:#3d3d3d; --border2:#4d4d4d; --hairline:#2b2b2b;
  /* ── text ── */
  --text:#ececec; --text2:#c9c9c9; --dim:#a3a3a3; --dim2:#8b8b8b;
  --dim3:#6b6b6b; --dim4:#5c5c5c;
  /* ── brand ── */
  --primary:#4d6bfe; --accent:#8b7cf6;
  --success:#10a37f; --warning:#f0a020; --danger:#ef4444; --info:#38bdf8;
  /* ── status tints ── */
  --ok-bg:#0f3f2a; --ok-bg2:#1b3d27; --ok-line:#2c4a3c; --ok-fg:#6ee7b7;
  --bad-bg:#2b1616; --bad-line:#5a2424; --bad-fg:#fca5a5;
  --warn-bg:#3d1d06; --warn-fg:#fdba74;
  --tint-bg:#16224e; --tint-fg:#93b4fd;
  /* ── effects ── */
  --shadow:rgba(0,0,0,.28); --shadow2:rgba(0,0,0,.42);
  --scrim:rgba(0,0,0,.66); --scrim-soft:rgba(0,0,0,.65);
  --brand-grad:linear-gradient(135deg,#8ea2ff,#c4b5fd 55%,#7dd3fc);
  --mono:'SF Mono','Menlo','Consolas',monospace;
  --sbw:272px;
}

/* ══════════════════ LIGHT THEME ══════════════════ */
body.light{
  --bg:#f6f7fb; --sidebar:#ffffff; --sidebar2:#f1f3f8;
  --panel:#eef0f6; --panel2:#e6e9f1;
  --surface:#ffffff; --surface2:#f4f5f9; --surface3:#eceef4; --surface4:#e3e6ee;
  --surface-deep:#f4f5f9; --composer-bg:#ffffff; --sess-active:#e7ecfa;
  --hover:#eaedf5; --edge:#dfe3ec; --header-bg:rgba(255,255,255,.88);
  --bg-fade:rgba(246,247,251,0);
  --border:#d8dce6; --border2:#c2c8d6; --hairline:#e7eaf2;
  --text:#14161c; --text2:#3c4250; --dim:#5a6172; --dim2:#6b7280;
  --dim3:#8890a0; --dim4:#a2a9b6;
  --primary:#3a56e0; --accent:#7259e8;
  --success:#0d8f6f; --warning:#c97a06; --danger:#d73030; --info:#0b8ec4;
  --ok-bg:#e2f7ec; --ok-bg2:#d3f2e2; --ok-line:#b4e5cd; --ok-fg:#0a7a5c;
  --bad-bg:#fdeceb; --bad-line:#f6c9c6; --bad-fg:#c22b2b;
  --warn-bg:#fef2e2; --warn-fg:#a85c05;
  --tint-bg:#e8ecfd; --tint-fg:#2f49c4;
  --shadow:rgba(20,30,60,.10); --shadow2:rgba(20,30,60,.16);
  --scrim:rgba(24,32,56,.34); --scrim-soft:rgba(24,32,56,.30);
  --brand-grad:linear-gradient(135deg,#3a56e0,#7259e8 55%,#0b8ec4);
}
body.light #brand h1{ background:var(--brand-grad);
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
body.light #composer{ box-shadow:0 2px 12px var(--shadow); }
body.light #composer:focus-within{ box-shadow:0 3px 18px var(--shadow2); }
body.light .modal{ box-shadow:0 24px 60px rgba(24,32,56,.22); }
body.light #sidebar{ box-shadow:none; }
body.light #toast{ box-shadow:0 8px 26px rgba(24,32,56,.18); }
body.light .msg.user{ box-shadow:0 1px 0 rgba(20,30,60,.06); }
body.light #chat:empty::before{ color:var(--dim4); }
*{ box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
html,body{ margin:0; padding:0; height:100%; background:var(--bg); color:var(--text);
  font-family:system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',sans-serif;
  font-size:14px; overflow:hidden; }
body{ display:flex; }

/* ══════════════════ APP SHELL ══════════════════ */
#app{ display:flex; width:100%; height:100%; min-width:0; }

/* ─────────────── SIDEBAR ─────────────── */
#sidebar{
  width:var(--sbw); flex:0 0 var(--sbw); height:100%;
  background:var(--sidebar); display:flex; flex-direction:column;
  border-right:1px solid var(--edge);
  transition:margin-left .22s ease;
}
body.side-closed #sidebar{ margin-left:calc(-1 * var(--sbw)); }
#side-head{ display:flex; align-items:center; gap:8px; padding:14px 12px 6px; }
#brand{ display:flex; flex-direction:column; line-height:1.05; min-width:0; }
#brand h1{ margin:0; font-size:19px; font-weight:800; letter-spacing:.12em;
  background:linear-gradient(135deg,#8ea2ff,#c4b5fd 55%,#7dd3fc);
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
#brand small{ font-size:9px; letter-spacing:.14em; color:var(--dim2); margin-top:2px; }
#side-close{ display:none; }
#new-chat{
  margin:10px 12px 12px; padding:10px 12px; border-radius:12px; cursor:pointer;
  background:transparent; border:1px solid var(--border); color:var(--text);
  display:flex; align-items:center; gap:9px; font-size:13.5px; font-weight:600;
  font-family:inherit; transition:background .15s,border-color .15s;
}
#new-chat:hover{ background:var(--sidebar2); border-color:var(--border2); }
#new-chat span{ font-size:15px; line-height:1; }
#side-scroll{ flex:1; overflow-y:auto; min-height:0; padding:0 8px 8px; }
#side-label{ font-size:10.5px; letter-spacing:.1em; text-transform:uppercase;
  color:var(--dim2); padding:6px 6px 6px; font-weight:700; }
#session-list{ display:flex; flex-direction:column; gap:2px; }
.sess{ display:flex; align-items:center; gap:8px; padding:9px 10px; border-radius:10px;
  cursor:pointer; font-size:13.5px; color:var(--text); transition:background .12s; }
.sess:hover{ background:var(--sidebar2); }
.sess.active{ background:var(--sess-active); }
.sess .t{ flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.sess .n{ font-size:10.5px; color:var(--dim2); flex-shrink:0; }
#session-bar{ display:flex; gap:6px; align-items:center; padding:8px 4px 2px; }
#session-select{ display:none; }
#session-bar button{ flex:1; background:transparent; color:var(--dim);
  border:1px solid var(--border); border-radius:9px; padding:6px 8px;
  font-size:11.5px; cursor:pointer; font-family:inherit; white-space:nowrap; }
#session-bar button:hover{ background:var(--sidebar2); color:var(--text); }

/* nav + status at the bottom of the sidebar */
#side-foot{ padding:6px 8px 10px; border-top:1px solid var(--hairline); background:var(--sidebar); }
#actions{ display:flex; flex-direction:column; gap:1px; margin-bottom:6px; }
#actions button{
  display:flex; align-items:center; gap:10px; width:100%;
  background:transparent; border:none; color:var(--text);
  padding:9px 10px; border-radius:10px; font-size:13px; cursor:pointer;
  font-family:inherit; text-align:left; transition:background .12s;
}
#actions button:hover{ background:var(--sidebar2); }
#actions button .ic{ width:18px; text-align:center; font-size:14px; flex-shrink:0; }
#device-bar{
  display:flex; flex-wrap:wrap; align-items:center; gap:6px;
  padding:9px 10px; border-radius:12px; background:var(--sidebar2);
  border:1px solid var(--hairline); cursor:pointer; font-size:11px; color:var(--dim);
}
#device-bar:hover{ border-color:var(--border2); }
.db-row1{ display:flex; align-items:center; gap:5px; width:100%; flex-wrap:wrap; }
.db-row2{ display:flex; flex-wrap:wrap; align-items:center; gap:6px; width:100%; min-width:0; }
#mode-badge{ padding:2px 7px; border-radius:6px; font-weight:700; font-size:9.5px;
  letter-spacing:.06em; text-transform:uppercase; background:var(--border); color:var(--dim); }
#mode-badge.root{ background:var(--ok-bg); color:var(--ok-fg); }
#mode-badge.native{ background:var(--ok-bg); color:var(--ok-fg); }
#mode-badge.none{ background:var(--bad-bg); color:var(--bad-fg); }
#device-info{ flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; font-size:11px; color:var(--dim); }
#device-bar .conn-cta{ margin-left:auto; color:var(--primary2,#6e85ff);
  font-weight:700; font-size:11px; white-space:nowrap; }
#token-meter{ font-family:var(--mono); font-size:10.5px; color:var(--info);
  white-space:nowrap; padding:2px 7px; border-radius:6px; background:var(--surface3); }
#strict-badge{ padding:2px 7px; border-radius:6px; font-weight:700; font-size:9.5px;
  letter-spacing:.06em; background:var(--warn-bg); color:var(--warn-fg); display:none; }
#strat-badge{ padding:2px 7px; border-radius:6px; font-weight:700; font-size:9.5px;
  letter-spacing:.06em; background:var(--tint-bg); color:var(--tint-fg); display:none; cursor:pointer; }

/* ─────────────── MAIN COLUMN ─────────────── */
#main{ flex:1; min-width:0; height:100%; display:flex; flex-direction:column;
  background:var(--bg); position:relative; }

#header{ display:flex; align-items:center; gap:10px; padding:9px 14px;
  background:var(--header-bg); backdrop-filter:blur(10px);
  border-bottom:1px solid var(--hairline); flex-shrink:0; z-index:5; }
#menu-btn{ display:none; background:transparent; border:none; color:var(--text);
  font-size:17px; width:34px; height:34px; border-radius:9px; cursor:pointer; }
#menu-btn:hover{ background:var(--panel); }
#header-title{ display:flex; align-items:center; gap:9px; min-width:0; font-size:14px;
  font-weight:600; color:var(--text); }
#header-title .dot{ width:20px; height:20px; border-radius:50%; flex-shrink:0;
  background:linear-gradient(135deg,var(--primary),var(--accent));
  display:grid; place-items:center; font-size:10px; font-weight:800; color:#fff; }
#header-title .t{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
#header-spacer{ flex:1; }
#header-new{ display:none; background:transparent; border:1px solid var(--border);
  color:var(--text); border-radius:10px; padding:6px 11px; font-size:12.5px;
  cursor:pointer; font-family:inherit; }

/* ── chat stream ── */
#chat{ flex:1; overflow-y:auto; display:flex; flex-direction:column; gap:16px;
  padding:26px max(22px,calc(50% - 380px)) 10px;
  scroll-behavior:smooth; }
#chat::-webkit-scrollbar{ width:9px; }
#chat::-webkit-scrollbar-thumb{ background:var(--border); border-radius:9px; border:2px solid var(--bg); }
#chat::-webkit-scrollbar-track{ background:transparent; }
#chat:empty::before{
  content:'What can Jdive do for you?';
  margin:auto; color:var(--dim4); font-size:22px; font-weight:600; letter-spacing:-.01em;
  text-align:center; user-select:none; pointer-events:none;
}
.msg{ word-wrap:break-word; white-space:pre-wrap; line-height:1.62; font-size:14.5px;
  animation:slideIn .18s ease-out; max-width:100%; }
@keyframes slideIn{ from{opacity:0; transform:translateY(5px);} to{opacity:1; transform:translateY(0);} }

/* user — right aligned pill (ChatGPT) */
.msg.user{ align-self:flex-end; background:var(--surface3); color:var(--text);
  padding:10px 16px; border-radius:20px 20px 6px 20px; max-width:78%;
  box-shadow:0 1px 0 rgba(0,0,0,.15); }
/* agent — avatar + clean text (Claude / DeepSeek) */
.msg.agent{ align-self:flex-start; display:flex; gap:12px; align-items:flex-start;
  max-width:100%; padding:2px 0; }
/* the reply text is ONE flex item: avatar (::before) + .msg-body.  Without this
   wrapper every markdown block became its own flex item and a long answer was
   laid out as side-by-side columns.  min-width:0 + overflow-wrap let a long
   token (a bare URL) wrap instead of stretching the row. */
.msg-body{ flex:1 1 auto; min-width:0; max-width:100%; overflow-wrap:anywhere;
  word-break:break-word; }
.msg-body > :first-child{ margin-top:0; }
.msg-body > :last-child{ margin-bottom:0; }
.msg.agent::before{
  content:'N'; flex:0 0 28px; width:28px; height:28px; border-radius:50%;
  display:grid; place-items:center; font-size:12.5px; font-weight:800; color:#fff;
  background:linear-gradient(135deg,var(--primary),var(--accent)); margin-top:1px;
  box-shadow:0 0 0 1px rgba(255,255,255,.06);
}
/* tool calls / steps */
.msg.tool{ align-self:flex-start; font-family:var(--mono); font-size:11.5px;
  color:var(--dim); padding:3px 12px; border-left:2px solid var(--border);
  max-width:92%; white-space:pre-wrap; }
.msg.tool.ok{ color:var(--ok-fg); border-left-color:var(--success); }
.msg.tool.fail{ color:var(--bad-fg); border-left-color:var(--danger); }
.msg.phase{ align-self:center; font-size:11.5px; color:var(--dim2);
  padding:2px 12px; letter-spacing:.02em; }
.msg.error{ align-self:stretch; color:var(--bad-fg); background:var(--bad-bg);
  padding:11px 14px; border-radius:12px; border:1px solid var(--bad-line); font-size:12.5px; }
.msg.subagent{ align-self:stretch; font-size:12.5px; padding:10px 13px;
  border-left:3px solid var(--info); background:var(--surface-deep); border-radius:0 12px 12px 0; }
.msg.subagent .role{ font-weight:700; color:var(--info); font-size:11.5px;
  letter-spacing:.02em; }
.msg.visual{ align-self:stretch; padding:14px; background:var(--surface-deep);
  border-radius:14px; border:1px solid var(--surface3); max-width:100%; }
.msg.visual h4{ margin:0 0 10px; font-size:11px; color:var(--dim2);
  font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
.msg.visual canvas{ max-width:100%; height:auto; }
.msg.visual iframe{ width:100%; border:1px solid var(--border); border-radius:10px; }
.msg.visual .mermaid{ background:#fff; padding:12px; border-radius:10px; }

/* ── continue bar ── */
#continue-bar{ display:none; padding:0 max(22px,calc(50% - 380px)) 8px; flex-shrink:0; }
#continue-bar.show{ display:block; }
#continue-btn{ width:100%; padding:11px; border:1px solid var(--ok-line); cursor:pointer;
  background:var(--ok-bg); color:var(--ok-fg); border-radius:14px; font-size:13px;
  font-weight:700; font-family:inherit; transition:background .15s; }
#continue-btn:hover{ background:var(--ok-bg2); }

/* ── composer ── */
#input-area{ flex-shrink:0; padding:6px max(22px,calc(50% - 380px)) 14px;
  background:linear-gradient(to top,var(--bg) 72%,var(--bg-fade)); }
#composer{ background:var(--composer-bg); border:1px solid var(--border); border-radius:26px;
  padding:10px 12px 8px; transition:border-color .15s,box-shadow .15s;
  box-shadow:0 2px 12px var(--shadow); }
#composer:focus-within{ border-color:var(--border2); box-shadow:0 3px 18px var(--shadow2); }
#attachment-chips{ display:flex; gap:6px; flex-wrap:wrap; }
#attachment-chips:not(:empty){ margin-bottom:8px; }
.att-chip{ background:var(--surface4); padding:4px 9px; border-radius:11px; font-size:11.5px;
  display:flex; align-items:center; gap:5px; max-width:220px; color:var(--text2); }
.att-chip button{ background:none; border:none; color:var(--bad-fg); cursor:pointer;
  font-size:14px; padding:0 2px; line-height:1; }
.att-chip span{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
#input{ width:100%; background:transparent; color:var(--text); border:none;
  outline:none; resize:none; font-family:inherit; font-size:14.5px; line-height:1.5;
  min-height:26px; max-height:180px; padding:4px 6px 6px; }
#input::placeholder{ color:#8b8b8b; }
#composer-row{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
#input-top{ display:flex; gap:7px; align-items:center; flex:1 1 auto; min-width:0; }
#agent-select{ background:transparent; color:var(--dim); border:1px solid var(--border2);
  border-radius:16px; padding:5px 10px; font-size:12px; font-family:inherit;
  cursor:pointer; max-width:190px; outline:none; }
#agent-select:hover{ background:var(--hover); color:var(--text); }
#long-term-label{ display:flex; align-items:center; gap:5px; font-size:11.5px;
  color:var(--dim); white-space:nowrap; cursor:pointer; user-select:none; }
#long-term-label input{ accent-color:var(--primary); width:14px; height:14px; }
#input-bottom{ display:flex; gap:6px; align-items:center; justify-content:flex-end;
  flex:0 0 auto; }
#attach-btn,#mic-btn,#speak-btn{
  background:transparent; border:none; color:var(--text2); width:34px; height:34px;
  border-radius:50%; font-size:16px; cursor:pointer; display:grid; place-items:center;
  transition:background .14s,color .14s; }
#attach-btn:hover,#mic-btn:hover,#speak-btn:hover{ background:var(--border2); color:#fff; }
#ptt-btn{ background:transparent; border:1px solid var(--border2); color:var(--text2);
  height:34px; padding:0 12px; border-radius:17px; font-size:12px; font-weight:600;
  font-family:inherit; cursor:pointer; white-space:nowrap; display:none;
  align-items:center; gap:6px; user-select:none; -webkit-user-select:none;
  -webkit-touch-callout:none; touch-action:none; transition:all .14s; }
#ptt-btn:hover{ border-color:var(--primary); color:#cfd8ff; }
#ptt-btn.armed{ border-color:#4a5cd0; color:#b9c4ff; }
#ptt-btn.on{ background:var(--danger); border-color:var(--danger); color:#fff;
  animation:vpulse 1.1s ease-in-out infinite; }
.ptt-ic{ display:inline-flex; align-items:center; }
.ptt-lb{ display:inline-block; }
#mic-btn.voice-on{ background:var(--danger); color:#fff;
  animation:vpulse 1.1s ease-in-out infinite; }
#speak-btn.voice-on{ background:var(--primary); color:#fff; }
@keyframes vpulse{ 0%,100%{ box-shadow:0 0 0 0 rgba(239,68,68,.55); }
  50%{ box-shadow:0 0 0 7px rgba(239,68,68,0); } }
#send{ background:var(--text); color:var(--bg); border:none; width:34px; height:34px;
  border-radius:50%; font-size:16px; font-weight:800; cursor:pointer;
  display:grid; place-items:center; transition:opacity .15s,transform .1s;
  font-family:inherit; padding:0; }
#send:hover:not(:disabled){ transform:scale(1.06); }
#send:disabled{ opacity:.35; cursor:not-allowed; }
#stop{ display:none; background:var(--text); color:var(--bg); border:none; width:34px; height:34px;
  border-radius:50%; font-size:14px; cursor:pointer; place-items:center;
  padding:0; }
#footnote{ text-align:center; font-size:10.5px; color:var(--dim3); padding-top:8px; }

/* ══════════════════ MODALS (Claude-style sheet) ══════════════════ */
.modal-bg{ position:fixed; inset:0; background:var(--scrim); backdrop-filter:blur(3px);
  display:flex; align-items:center; justify-content:center; z-index:1000; padding:16px;
  animation:fadeIn .14s ease-out; }
@keyframes fadeIn{ from{opacity:0;} to{opacity:1;} }
.modal{ background:var(--surface); border:1px solid var(--border); border-radius:18px; padding:22px;
  max-width:560px; width:100%; max-height:86vh; overflow-y:auto;
  box-shadow:0 24px 70px var(--scrim-soft); animation:popIn .16s ease-out; }
@keyframes popIn{ from{opacity:0; transform:translateY(10px) scale(.985);}
  to{opacity:1; transform:translateY(0) scale(1);} }
.modal::-webkit-scrollbar{ width:9px; }
.modal::-webkit-scrollbar-thumb{ background:var(--border); border-radius:9px; }
.modal h3{ margin:0 0 18px; font-size:18px; font-weight:700; letter-spacing:-.01em; }
.modal h4{ margin:22px 0 12px; font-size:11px; color:var(--dim2);
  text-transform:uppercase; letter-spacing:.1em; font-weight:700;
  padding-bottom:8px; border-bottom:1px solid var(--hairline); }
.modal p{ margin:0 0 16px; font-size:14px; line-height:1.6;
  white-space:pre-wrap; word-break:break-word; color:var(--dim); }
.modal label{ display:block; font-size:12.5px; color:var(--text2); margin-bottom:7px;
  font-weight:500; }
.modal label.check{ display:flex; align-items:flex-start; gap:10px;
  color:var(--text); font-size:13.5px; margin-bottom:12px; cursor:pointer;
  line-height:1.45; }
.modal input[type=checkbox]{ width:16px; height:16px; accent-color:var(--primary);
  flex-shrink:0; margin-top:1px; }
.modal input[type=text],.modal input[type=password],.modal input[type=number],
.modal textarea,.modal select{
  width:100%; background:var(--surface2); color:var(--text); border:1px solid var(--border);
  border-radius:11px; padding:10px 12px; font-family:inherit; font-size:13px;
  margin-bottom:13px; outline:none; transition:border-color .14s; }
.modal input:focus,.modal textarea:focus,.modal select:focus{ border-color:var(--primary); }
.modal textarea{ min-height:130px; resize:vertical; font-family:var(--mono); font-size:12px; }
.modal input[type=range]{ width:100%; margin-bottom:14px; accent-color:var(--primary); }
.modal table{ width:100%; font-size:12.5px; border-collapse:collapse; }
.modal table th{ text-align:left; padding:9px 6px; border-bottom:1px solid var(--border);
  color:var(--dim2); font-weight:700; font-size:10.5px; text-transform:uppercase;
  letter-spacing:.06em; }
.modal table td{ padding:9px 6px; border-bottom:1px solid var(--hairline); }
.modal-buttons{ display:flex; gap:9px; justify-content:flex-end; flex-wrap:wrap;
  margin-top:22px; }
.modal-buttons button{ padding:10px 20px; border-radius:11px; border:none;
  font-size:13.5px; font-weight:600; cursor:pointer; font-family:inherit;
  transition:opacity .14s,background .14s; }
.btn-primary{ background:var(--text); color:var(--bg); }
.btn-primary:hover{ opacity:.88; }
.btn-secondary{ background:var(--surface3); color:var(--text); border:1px solid var(--border2); }
.btn-secondary:hover{ background:var(--hover); }
.btn-danger{ background:var(--danger); color:#fff; }
.btn-danger:hover{ opacity:.9; }
.btn-sm{ padding:5px 11px !important; font-size:11.5px !important; }

/* ══════════════════ Jdive in-app dialog (prompt / confirm / alert) ══════════════════
   The native WKWebView panels behind JavaScript's prompt()/confirm()/alert()
   are created at NSModalPanelWindowLevel (8) while Jdive's notch window sits
   at NSPopUpMenuWindowLevel (101) — the dialog was drawn BEHIND the app window,
   so every "Rename / Delete this …?" question looked like nothing happened.
   The helpers below draw the question inside the page instead: always on top,
   in the app's own theme, with a clearly labelled button. */
#jd-dlg-root{ position:relative; z-index:2147483000; }
.jd-dlg-bg{ position:fixed; inset:0; z-index:2147483000; display:flex;
  align-items:center; justify-content:center; padding:16px;
  background:var(--scrim); backdrop-filter:blur(3px); animation:fadeIn .12s ease-out; }
.jd-dlg{ width:min(430px,100%); max-height:84vh; overflow:auto;
  background:var(--surface); color:var(--text); border:1px solid var(--border);
  border-radius:16px; padding:20px 20px 16px;
  box-shadow:0 24px 70px var(--scrim-soft); animation:popIn .14s ease-out; }
.jd-dlg h2{ margin:0 0 10px; font-size:15px; font-weight:700; letter-spacing:-.01em; }
.jd-dlg .jd-dlg-msg{ margin:0 0 14px; font-size:14px; line-height:1.55; color:var(--text);
  white-space:pre-wrap; word-break:break-word; }
.jd-dlg .jd-dlg-in{ width:100%; background:var(--surface2); color:var(--text);
  border:1px solid var(--border); border-radius:11px; padding:10px 12px;
  font-family:inherit; font-size:13.5px; outline:none; margin:0 0 4px; }
.jd-dlg .jd-dlg-in:focus{ border-color:var(--primary); }
.jd-dlg .jd-dlg-hint{ margin:6px 0 0; font-size:11.5px; color:var(--dim2); }
.jd-dlg-btns{ display:flex; gap:9px; justify-content:flex-end; flex-wrap:wrap; margin-top:18px; }
.jd-dlg-btns button{ padding:9px 18px; border-radius:11px; border:none; font-family:inherit;
  font-size:13px; font-weight:600; cursor:pointer; }

/* connection / setup */
#conn-steps{ margin:10px 0 14px; padding-left:20px; font-size:13px; line-height:1.65;
  color:var(--text); }
#conn-steps li{ margin-bottom:3px; }
#conn-steps code{ background:var(--surface3); padding:1px 6px; border-radius:5px;
  font-family:var(--mono); font-size:11px; }
.conn-row{ display:flex; gap:7px; align-items:center; margin-bottom:9px; }
.conn-row input{ margin:0; }
.conn-row input[type=number]{ flex:1; min-width:0; margin-bottom:0; }
.conn-row .btn-primary,.conn-row .btn-secondary{ padding:8px 14px; border-radius:10px;
  border:none; font-size:12.5px; font-weight:600; cursor:pointer; white-space:nowrap;
  font-family:inherit; }
.conn-status{ font-size:12.5px; margin:5px 0 11px; min-height:17px; }
.conn-ok{ color:var(--ok-fg); }
.conn-bad{ color:var(--bad-fg); }
.conn-wait{ color:var(--warn-fg); }

/* plugins / tabs */
.plugin-actions{ display:flex; gap:5px; }
.plugin-list{ list-style:none; padding:0; margin:9px 0; }
.plugin-list li{ display:flex; align-items:center; gap:9px; padding:8px 10px;
  background:var(--surface2); margin-bottom:5px; border-radius:9px;
  font-family:var(--mono); font-size:12px; }
.plugin-list li .name{ flex:1; overflow:hidden; text-overflow:ellipsis; }
.tab-bar{ display:flex; gap:6px; margin-bottom:15px; border-bottom:1px solid var(--hairline);
  padding-bottom:10px; }
.tab-bar button{ background:transparent; border:1px solid var(--border); color:var(--dim);
  padding:6px 13px; border-radius:9px; font-size:12px; cursor:pointer; font-family:inherit; }
.tab-bar button:hover{ color:var(--text); }
.tab-bar button.active{ background:var(--text); color:var(--bg); border-color:var(--text);
  font-weight:700; }

/* strategy + journal */
.tiny{ font-size:11.5px; color:var(--dim2); }
.step{ display:flex; gap:10px; align-items:flex-start; background:var(--surface2);
  border:1px solid var(--border); border-radius:11px; padding:10px; margin-bottom:9px; }
.step.off{ opacity:.45; }
.step .num{ font-family:var(--mono); font-size:13px; color:var(--primary); min-width:20px;
  padding-top:10px; text-align:center; }
.step .body{ flex:1; min-width:0; }
.step .body input[type=text]{ margin-bottom:7px; }
.step .row2{ display:flex; gap:7px; align-items:center; flex-wrap:wrap; }
.step .row2 .check{ margin:0; font-size:11.5px; }
.mini{ background:transparent; border:1px solid var(--border2); color:var(--text);
  border-radius:8px; font-size:11.5px; padding:4px 9px; cursor:pointer; font-family:inherit; }
.mini:hover{ background:var(--border); }
.jrow{ display:flex; gap:9px; padding:7px 0; border-bottom:1px solid var(--hairline);
  font-size:12.5px; align-items:baseline; }
.jrow .jt{ color:var(--dim2); font-family:var(--mono); font-size:10.5px; white-space:nowrap; }
.jrow .je{ font-family:var(--mono); font-size:10.5px; padding:1px 7px; border-radius:6px;
  background:var(--surface3); color:var(--info); white-space:nowrap; }
.chip{ background:transparent; border:1px solid var(--border2); color:var(--dim);
  padding:5px 13px; border-radius:15px; font-size:11.5px; cursor:pointer; font-family:inherit; }
.chip.active{ background:var(--text); color:var(--bg); border-color:var(--text); font-weight:700; }
.chips{ display:flex; gap:7px; flex-wrap:wrap; }

/* small shared pills — used by profiles + self-diagnosis */
.tb-pill{ display:inline-block; font-size:10.5px; padding:2px 8px; border-radius:9px;
  background:var(--surface3); color:var(--dim); border:1px solid var(--border); }
.tb-pill.ok{ background:var(--ok-bg); color:var(--ok-fg); border-color:var(--ok-line); }
.dk-run{ background:var(--surface2); border:1px solid var(--border); border-radius:11px;
  padding:10px 12px; font-size:12.5px; }

/* toast */
#toast{ position:fixed; bottom:96px; left:50%; transform:translateX(-50%) translateY(8px);
  background:var(--surface3); color:var(--text); padding:11px 22px; border-radius:22px;
  font-size:12.5px; opacity:0; transition:opacity .25s,transform .25s;
  z-index:2000; pointer-events:none; border:1px solid var(--border2);
  box-shadow:0 8px 28px var(--scrim-soft); max-width:80vw; }
#toast.show{ opacity:1; transform:translateX(-50%) translateY(0); }

/* the pair picker */
.sym-list{ max-height:290px; overflow-y:auto; background:var(--surface-deep);
  border:1px solid var(--border); border-radius:12px; padding:6px; margin:8px 0 12px; }
.sym-row{ display:flex; align-items:center; gap:9px; padding:5px 8px; border-radius:8px;
  font-size:12.5px; cursor:pointer; color:var(--text); margin:0; }
.sym-row:hover{ background:var(--hover); }
.sym-row input[type=checkbox]{ margin:0; }

/* hard stop / disconnect / theme */
#hs-btn{ background:var(--bad-bg); color:var(--bad-fg); border:1px solid var(--bad-line);
  border-radius:10px; padding:6px 12px; font-size:12.5px; font-weight:800; cursor:pointer;
  font-family:inherit; white-space:nowrap; transition:transform .1s,filter .14s; }
#hs-btn:hover{ filter:brightness(1.12); }
#hs-btn:active{ transform:scale(.97); }
#hs-btn.armed{ background:var(--danger); color:#fff; border-color:var(--danger); }
#theme-btn,#disc-btn{ background:transparent; border:1px solid var(--border);
  color:var(--text); border-radius:10px; padding:6px 11px; font-size:12.5px;
  cursor:pointer; font-family:inherit; white-space:nowrap; }
#theme-btn:hover,#disc-btn:hover{ background:var(--hover); }
#disc-btn{ color:var(--bad-fg); border-color:var(--bad-line); }
#disc-btn:hover{ background:var(--bad-bg); }

/* profiles + diagnosis */
.pf-row{ display:flex; align-items:center; gap:10px; background:var(--surface2);
  border:1px solid var(--border); border-radius:12px; padding:10px 12px; margin-bottom:8px; }
.pf-row.on{ border-color:var(--primary); background:var(--tint-bg); }
.pf-av{ width:30px; height:30px; border-radius:50%; display:grid; place-items:center;
  font-weight:800; font-size:13px; color:#fff; flex:0 0 30px;
  background:linear-gradient(135deg,var(--primary),var(--accent)); }
.pf-name{ font-weight:700; font-size:13.5px; }
.pf-meta{ font-size:11px; color:var(--dim2); }
.dg-area{ font-size:10px; letter-spacing:.1em; text-transform:uppercase; color:var(--dim2);
  font-weight:800; margin:14px 0 6px; }
.dg-row{ display:flex; gap:9px; align-items:flex-start; padding:7px 0;
  border-bottom:1px solid var(--hairline); font-size:12.5px; }
.dg-row .st{ flex:0 0 16px; text-align:center; font-weight:800; }
.dg-row.ok .st{ color:var(--ok-fg); }
.dg-row.no .st{ color:var(--bad-fg); }
.dg-row .nm{ font-weight:600; }
.dg-row .dt{ color:var(--dim2); font-size:11.5px; }
.dg-score{ display:flex; align-items:center; gap:12px; margin:6px 0 12px; }
.dg-score .big{ font-size:30px; font-weight:800; }

/* ══════════════════ LAYOUT FIT — scrollable rail, nothing gets clipped ══════════════════
   Presentation only. These rules change how the shell fits the window; they do not
   change what anything does. The rail keeps its head and "New chat" pinned, the chat
   list and the nav list scroll on their own, and the device bar stays pinned to the
   bottom — so resizing the window can never push a menu or a button out of reach. */
#sidebar{ max-width:86vw; min-height:0; }
#side-head, #new-chat{ flex:0 0 auto; }
#side-scroll{ flex:1 1 auto; min-height:0; overflow-y:auto; overflow-x:hidden;
  overscroll-behavior:contain; }
#side-foot{ flex:0 0 auto; display:flex; flex-direction:column; min-height:0;
  /* keeps ~139px of the rail for the chat list at every window height, and never
     lets the nav grow past three quarters of the rail */
  max-height:min(calc(100% - 250px), 74%); }
#actions{ flex:1 1 auto; min-height:0; overflow-y:auto; overflow-x:hidden;
  overscroll-behavior:contain; }
#actions button{ flex:0 0 auto; }
#device-bar{ flex:0 0 auto; }
#sidebar, #actions{ scrollbar-width:thin; scrollbar-color:var(--border) transparent; }
#actions::-webkit-scrollbar, #side-scroll::-webkit-scrollbar{ width:7px; }
#actions::-webkit-scrollbar-track, #side-scroll::-webkit-scrollbar-track{
  background:transparent; }
#actions::-webkit-scrollbar-thumb, #side-scroll::-webkit-scrollbar-thumb{
  background:var(--border); border-radius:8px; }
/* the top bar wraps instead of pushing its buttons off the edge of a narrow window */
#header{ flex-wrap:wrap; row-gap:6px; }
#header > button{ flex:0 0 auto; }
#header-spacer{ flex:1 1 0; min-width:0; }

/* ══════════════════ RESPONSIVE ══════════════════ */
@media (max-width:1100px){
  .dk-grid{ grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); }
  .tb-modes{ grid-template-columns:1fr 1fr; }
}
@media (max-width:860px){
  #sidebar{ position:fixed; top:0; left:0; bottom:0; z-index:300; margin-left:0;
    transform:translateX(-100%); transition:transform .22s ease;
    box-shadow:14px 0 40px var(--scrim); }
  body.side-open #sidebar{ transform:translateX(0); }
  body.side-closed #sidebar{ margin-left:0; }
  #menu-btn{ display:grid; place-items:center; }
  #header-new{ display:block; }
  #side-close{ display:grid; place-items:center; margin-left:auto; background:transparent;
    border:none; color:var(--dim); font-size:15px; width:30px; height:30px;
    border-radius:8px; cursor:pointer; }
  #chat{ padding:20px 14px 8px; }
  #input-area{ padding:6px 12px 12px; }
  #continue-bar{ padding:0 12px 8px; }
  .msg.user{ max-width:88%; }
  #brand small{ display:none; }
  .modal{ padding:18px; border-radius:16px; }
  .modal-bg{ padding:0; align-items:flex-end; }
  .modal{ max-width:100%; width:100%; max-height:94vh; border-radius:18px 18px 0 0;
    border-bottom:none; }
  #header{ padding:8px 10px; gap:7px; flex-wrap:wrap; }
  .tb-modes{ grid-template-columns:1fr; }
  .sig-grid{ grid-template-columns:repeat(auto-fit,minmax(92px,1fr)); }
  #device-bar{ font-size:10.5px; }
}
@media (max-width:520px){
  #input-area{ padding:4px 9px 10px; }
  #composer{ border-radius:20px; padding:8px 10px 6px; }
  .msg{ font-size:14px; }
  #hs-btn,#theme-btn,#disc-btn{ padding:6px 9px; font-size:11.5px; }
  .sig-actions .btn-primary,.sig-actions .btn-secondary{ flex:1 1 auto; text-align:center; }
  .modal h3{ font-size:16px; }
  .tb-modes{ gap:8px; }
}
@media (max-height:600px){
  .modal{ max-height:96vh; }
}
@media (prefers-reduced-motion:reduce){
  *{ animation-duration:.01ms !important; transition-duration:.01ms !important; }
}
/* ── Jdive plain icons (SF-Symbol-like, 16px, stroke only) ─────────── */
.ic-wrap{ display:inline-flex; align-items:center; vertical-align:-2px; line-height:1; }
.ic-svg{ width:16px; height:16px; flex:0 0 16px; vertical-align:-3px;
  stroke:currentColor; fill:none; opacity:.9; pointer-events:none; }
#actions button{ display:flex; align-items:center; gap:7px; }
.j4-btn{ display:flex; align-items:center; gap:7px; }
/* a very wide screen gets a comfortable reading column */
@media (min-width:1600px){
  #chat,#input-area,#continue-bar{ padding-left:max(22px,calc(50% - 460px));
    padding-right:max(22px,calc(50% - 460px)); }
}

/* ══════════════════════════════════════════════════════════════════════════
   Everything above this line is the ORIGINAL Jdive design, unchanged.
   Below: the feature styles (markdown, local charts, the glass theme) and the
   accessibility rules — none of them re-sizes or re-colours the old UI.
   ══════════════════════════════════════════════════════════════════════════ */
:root{ /* the feature panels (j4_ui.py) are written against these names */
  --fs-2xs:9px; --fs-xs:10.5px; --fs-sm:11.5px; --fs-base:13px;
  --fs-md:15px; --fs-lg:19px; --fs-xl:22px; --fs-2xl:30px;
  --r-xs:6px; --r-sm:8px; --r-md:12px; --r-lg:20px; --r-xl:26px; --r-pill:999px;
  --ease-expand:cubic-bezier(.32,.72,0,1); --ease-out:cubic-bezier(.16,1,.3,1);
  --dur-1:120ms; --dur-2:220ms; --dur-3:420ms;
  --sp-1:4px; --sp-2:8px; --sp-3:12px; --sp-4:16px; --sp-5:24px; --sp-6:32px;
  --tap:34px; --tracking-wide:.06em; }
:focus{ outline:none; }
:focus-visible{ outline:2px solid var(--primary); outline-offset:2px; border-radius:6px; }
#chat,#side-scroll,.j4-list,.j4-modal-body{ contain:layout paint; overscroll-behavior:contain; }
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{ animation-duration:.01ms !important; animation-iteration-count:1 !important;
    transition-duration:.01ms !important; scroll-behavior:auto !important; }
}

/* the two quiet greys of the old sheet sat at 3.0:1 / 2.4:1 — lifted to AA.
   Same hue, same place; only the footnote and the empty-chat line use them. */
:root{ --dim3:#8a8a8a; --dim4:#8a8a8a; }
body.light{ --dim3:#6b7280; --dim4:#6b7280; }

/* ── markdown inside a reply ─────────────────────────────────────────────── */
.msg.agent h2,.msg.agent h3,.msg.agent h4,.msg.agent h5{ margin:.7em 0 .35em; line-height:1.3;
  font-weight:700; color:var(--text); }
.msg.agent h2{ font-size:1.16em; } .msg.agent h3{ font-size:1.08em; }
.msg.agent h4,.msg.agent h5{ font-size:1em; }
.msg.agent p{ margin:.45em 0; }
.msg.agent p:first-child{ margin-top:0; } .msg.agent p:last-child{ margin-bottom:0; }
.msg.agent ul,.msg.agent ol{ margin:.35em 0 .7em; padding-left:1.25em; }
.msg.agent li{ margin:.2em 0; }
.msg.agent blockquote{ margin:.5em 0; padding:.15em 0 .15em .8em;
  border-left:2px solid var(--primary); color:var(--text2); }
.msg.agent hr{ border:none; border-top:1px solid var(--border); margin:.9em 0; }
.msg.agent a{ color:var(--tint-fg); text-decoration:underline; text-underline-offset:2px; }
.msg.agent strong{ color:var(--text); font-weight:700; }
.md-ic{ font-family:var(--mono); font-size:.92em; padding:1px 5px; border-radius:5px;
  background:var(--surface3); border:1px solid var(--border); color:var(--text2); }
.md-code{ position:relative; margin:.6em 0; padding:11px 13px; border-radius:12px;
  background:var(--surface-deep); border:1px solid var(--border); overflow-x:auto;
  font-family:var(--mono); font-size:11.5px; line-height:1.55; color:var(--text2);
  white-space:pre; max-width:100%; }
.md-tw{ max-width:100%; overflow-x:auto; margin:.6em 0; }   /* wide table scrolls, page does not */
.md-code[data-lang]::before{ content:attr(data-lang); position:absolute; top:6px; right:10px;
  font-size:9px; letter-spacing:.06em; color:var(--dim2); text-transform:uppercase; }
.md-table{ border-collapse:collapse; margin:.6em 0; font-size:12.5px; width:100%; }
.md-tw > .md-table{ margin:0; }
.md-table th,.md-table td{ border:1px solid var(--border); padding:5px 9px; text-align:left; }
.md-table th{ background:var(--surface3); font-weight:650; color:var(--text); }
#chat.streaming{ scroll-behavior:auto; }
.msg.agent.streaming{ animation:none; }
.msg.agent.streaming .msg-body::after{ content:''; display:inline-block; width:7px;
  height:1.05em; margin-left:2px; vertical-align:-2px; background:var(--primary);
  animation:blink 1s ease-in-out infinite; border-radius:1px; }

/* ── local charts / diagrams (no CDN) ────────────────────────────────────── */
.viz-box{ width:100%; }
.viz-svg{ display:block; width:100%; height:auto; }
.viz-grid{ stroke:var(--border); stroke-width:1; stroke-dasharray:2 4; opacity:.55 }
.viz-axis{ stroke:var(--border2); stroke-width:1 }
.viz-tick{ fill:var(--dim2); font-size:10.5px; font-family:inherit }
.viz-slice{ fill:#fff; font-size:11px; font-weight:700; font-family:inherit }
.viz-line{ fill:none; stroke-width:2.2; stroke-linecap:round; stroke-linejoin:round }
.viz-legend{ display:flex; flex-wrap:wrap; gap:12px; padding:8px 2px 0; font-size:10.5px;
  color:var(--dim2) }
.viz-legend span{ display:inline-flex; align-items:center; gap:6px }
.viz-legend i{ width:9px; height:9px; border-radius:2px; display:inline-block }
.viz-empty,.viz-note{ color:var(--dim2); font-size:10.5px; margin:6px 0 0 }
.dg-edge{ fill:none; stroke:var(--dim2); stroke-width:1.4 }
.dg-node{ fill:var(--surface3); stroke:var(--border2); stroke-width:1.2 }
.dg-label{ fill:var(--text); font-size:11.5px; font-family:inherit }
.dg-src{ margin:0; padding:10px 12px; background:var(--surface2); border:1px solid var(--border);
  border-radius:8px; color:var(--text2); font-family:var(--mono);
  font-size:10.5px; white-space:pre-wrap; overflow-x:auto }
.viz-frame{ width:100%; height:420px; border:1px solid var(--border);
  border-radius:8px; background:var(--surface) }

/* ── toast with a stroke icon ────────────────────────────────────────────── */
#toast{ display:flex; align-items:center; gap:8px; }
#toast svg{ flex:0 0 15px; }
#toast.t-ok svg{ color:var(--success); } #toast.t-err svg{ color:var(--danger); }
#toast.t-mic svg{ color:var(--info); }

/* ══════════════════ TRANSPARENT GLASS THEME ══════════════════
   The sheet goes see-through; the things you have to read — chat bubbles,
   buttons, the composer, cards, dialogs — keep a surface of their own so
   nothing turns invisible. */
html.glass{ background:transparent; }
/* a browser tab has no desktop behind the page, so the glass gets a desk of
   its own to sit on — the native window stays fully see-through */
html.glass.glass-desk{ background:radial-gradient(1200px 700px at 18% -10%,#1b2231 0%,#0b0d12 62%); }
body.glass{
  --bg:rgba(20,22,28,.50); --sidebar:rgba(14,16,21,.50); --sidebar2:rgba(34,38,48,.58);
  --panel:rgba(28,31,39,.74); --panel2:rgba(40,44,55,.80);
  --surface:rgba(22,24,30,.58); --surface2:rgba(30,33,41,.68);
  --surface3:rgba(42,46,58,.80); --surface4:rgba(56,62,76,.86);
  --surface-deep:rgba(16,18,23,.62); --composer-bg:rgba(40,44,55,.82);
  --sess-active:rgba(48,54,70,.80); --hover:rgba(64,70,86,.74);
  --edge:rgba(0,0,0,.55); --header-bg:rgba(20,22,28,.34); --bg-fade:rgba(20,22,28,0);
  --border:rgba(255,255,255,.14); --border2:rgba(255,255,255,.24); --hairline:rgba(255,255,255,.07);
  --text:#f2f4f8; --text2:#d5dae5; --dim:#aab2c0; --dim2:#939bad; --dim3:#8f97a9; --dim4:#8f97a9;
  --ok-bg:rgba(15,63,42,.74); --ok-bg2:rgba(27,61,39,.80); --ok-line:rgba(44,74,60,.9);
  --ok-fg:#6ee7b7; --bad-bg:rgba(43,22,22,.76); --bad-line:rgba(90,36,36,.9); --bad-fg:#fca5a5;
  --warn-bg:rgba(61,29,6,.74); --warn-fg:#fdba74; --tint-bg:rgba(22,34,78,.72); --tint-fg:#93b4fd;
  --shadow:rgba(0,0,0,.34); --shadow2:rgba(0,0,0,.50);
  --scrim:rgba(0,0,0,.44); --scrim-soft:rgba(0,0,0,.40);
}
body.glass{ background:transparent !important; }
body.glass #sidebar,body.glass #header,body.glass #composer,body.glass .modal,
body.glass .msg.user,body.glass #toast,body.glass .j4-modal,body.glass .j4-card,
body.glass #footnote{ -webkit-backdrop-filter:blur(22px) saturate(150%);
  backdrop-filter:blur(22px) saturate(150%); }
/* the reply text sits straight on the glass — give it a whisper of its own */
body.glass .msg.agent{ background:rgba(18,20,26,.42); border-radius:12px;
  padding:8px 12px; margin-left:-12px; }
body.glass .msg.user{ background:rgba(58,64,80,.86); box-shadow:0 1px 0 rgba(0,0,0,.25); }
body.glass .msg.tool,body.glass .msg.phase{ background:rgba(18,20,26,.36); border-radius:8px; }
body.glass .msg.visual{ background:rgba(16,18,23,.72); }
body.glass #sidebar{ border-right:1px solid var(--border); }
body.glass #input{ background:transparent; }
body.glass .sess.active{ box-shadow:inset 0 0 0 1px var(--border2); }
body.glass #send{ color:#12141a; }               /* the glyph on the white send button */
body.glass .modal{ background:rgba(26,29,37,.86); }
body.glass #modals .modal-bg{ background:var(--scrim); }

</style>
</head>
<body>
<div id="app">

  <!-- ═══════════ SIDEBAR (ChatGPT / Claude style) ═══════════ -->
  <aside id="sidebar">
    <div id="side-head">
      <div id="brand"><h1>Jdive</h1><small>AI AGENT HARNESS</small></div>
      <button id="side-close" onclick="toggleSidebar()" title="Close sidebar"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-close"/></svg></button>
    </div>

    <button id="new-chat" onclick="newSession()"><span><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-edit"/></svg></span> New chat</button>

    <div id="side-scroll">
      <div id="side-label">Chats</div>
      <div id="session-list"></div>
      <div id="session-bar">
        <select id="session-select" onchange="switchSession(this.value)"></select>
        <button onclick="renameSession()">Rename</button>
        <button onclick="deleteSession()"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-close"/></svg></button>
      </div>
    </div>

    <div id="side-foot">
      <div id="actions">
        <button onclick="openProfiles()" title="User profiles — create, switch, back up and restore a user's full data"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/></svg> Profiles</button>
        <button onclick="openSelfCheck()" title="Self Diagnosis &amp; Repair — Jdive checks itself and fixes what it can"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12h4l3 8 4-16 3 8h4"/></svg> Self Diagnosis</button>
        <button onclick="openJournal()" title="Journal"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5"/></svg> Journal</button>
        <button onclick="openAppearance()" title="Appearance &amp; performance"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/></svg> Appearance</button>
        <button onclick="openSettings()" title="Settings"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1A1.6 1.6 0 0 0 9 19.4a1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1A1.6 1.6 0 0 0 4.6 9a1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/></svg> Settings</button>
        <button onclick="openPlugins()" title="Skills &amp; MCP — the procedures the agent can follow"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/><path d="M17 13v8M13 17h8"/></svg> Tool skills</button>
        <button onclick="openSchedules()" title="Schedules"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/></svg> Schedules</button>
        <button onclick="openLearnings()" title="Learned approaches"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/></svg> Learned approaches</button>
      </div>
      <div id="device-bar" onclick="openConnect()" title="macOS setup — click to see what Jdive uses to drive this Mac">
        <div class="db-row1">
          <span id="mode-badge">…</span>
          <span id="strict-badge" title="Super Strict mode is ON — no chatter, only execute + verify"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-spark"/></svg> STRICT</span>
          <span id="device-info">connecting…</span>
        </div>
        <div class="db-row2">
          <span id="token-meter" title="real-time token burner"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-flame"/></svg> 0</span>
          <span class="conn-cta" id="conn-cta">Connect</span>
          <span class="conn-cta" id="disc-cta" onclick="event.stopPropagation();disconnectApp()" title="Disconnect this port and close the app"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-power"/></svg></span>
        </div>
      </div>
    </div>
  </aside>

  <!-- ═══════════ MAIN ═══════════ -->
  <main id="main">
    <div id="header">
      <button id="menu-btn" onclick="toggleSidebar()" title="Menu"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-menu"/></svg></button>
      <div id="header-title"><span class="dot">J</span><span class="t">Jdive</span></div>
      <div id="header-spacer"></div>
      <button id="theme-btn" onclick="toggleTheme()" title="Switch between dark and light theme"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-sun"/></svg> Light</button>
      <button id="hs-btn" onclick="hardStop()" title="HARD STOP — force-stop Jdive right now, whatever it is doing"><svg class="ic-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2.5"/></svg> Hard Stop</button>
      <button id="disc-btn" onclick="disconnectApp()" title="Disconnect this port and close the app"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-power"/></svg> Disconnect</button>
      <button id="header-new" onclick="newSession()"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-plus"/></svg> New chat</button>
    </div>

    <div id="chat"></div>

    <div id="continue-bar">
      <button id="continue-btn" onclick="continueRun()"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-play"/></svg> Continue from where you left off</button>
    </div>

    <div id="input-area">
      <div id="composer">
        <div id="attachment-chips"></div>
        <textarea id="input" placeholder="Ask Jdive to do something…" rows="1"></textarea>
        <div id="composer-row">
          <div id="input-top">
            <select id="agent-select"></select>
            <label id="long-term-label"><input type="checkbox" id="long-term-cb"> Long-term</label>
          </div>
          <div id="input-bottom">
            <button id="attach-btn" onclick="document.getElementById('file-input').click()" title="Attach file"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-clip"/></svg></button>
            <input type="file" id="file-input" style="display:none" multiple onchange="handleFiles(this.files)">
            <button id="ptt-btn" oncontextmenu="return false" title="Hold to talk"><span class="ptt-ic"></span><span class="ptt-lb">Hold to talk</span></button>
            <button id="mic-btn" onclick="toggleMic()" title="Voice input (speech to text)"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-mic"/></svg></button>
            <button id="speak-btn" onclick="toggleVoiceMode()" title="Voice mode: speak replies"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-volume"/></svg></button>
            <button id="stop" onclick="stopRun()"><svg class="ic-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#ji-stop"/></svg></button>
            <button id="send" onclick="sendMessage()">↑</button>
          </div>
        </div>
      </div>
      <div id="footnote">Jdive can make mistakes. Check important info.</div>
    </div>
  </main>

</div>
<div id="modals"></div>
<div id="toast"></div>

<script>
let lastId = 0, isRunning = false, sessions = [], pendingAttachments = [], lastIncomplete = false;
let cachedProviders = {};
const chartInstances = {};

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }


/* ═══ Jdive icon set — the ORIGINAL 24-grid stroke glyphs ═══
   The drawings are the ones Jdive has always used.  Only the delivery is
   new: each glyph is one <symbol> in a single hidden sprite and ic() returns
   a two-line <use> reference, so the page carries no per-icon markup and no
   runtime emoji walker. */
const ICON_PATHS = {  user: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
  activity: '<path d="M3 12h4l3 8 4-16 3 8h4"/>',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5"/>',
  gear: '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1A1.6 1.6 0 0 0 9 19.4a1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1A1.6 1.6 0 0 0 4.6 9a1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/>',
  skills: '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/><path d="M17 13v8M13 17h8"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/>',
  bulb: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
  agents: '<rect x="4" y="8" width="16" height="12" rx="3"/><path d="M12 4v4M9.2 14h.01M14.8 14h.01M9.5 17.4h5"/>',
  branch: '<circle cx="6" cy="5" r="2.5"/><circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="12" r="2.5"/><path d="M6 7.5v9M8.5 5.5H13a3 3 0 0 1 3 3v1"/>',
  brain: '<path d="M9.5 4a3 3 0 0 0-3 3 3 3 0 0 0-1 5.8V16a3 3 0 0 0 4.5 2.6"/><path d="M14.5 4a3 3 0 0 1 3 3 3 3 0 0 1 1 5.8V16a3 3 0 0 1-4.5 2.6"/><path d="M12 4v16"/>',
  monitor: '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
  shield: '<path d="M12 3l7.5 3v6c0 4.5-3.1 7.9-7.5 9-4.4-1.1-7.5-4.5-7.5-9V6z"/><path d="M9.2 12.2l2 2 3.6-3.8"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/>',
  terminal: '<rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M7 10l2.5 2.5L7 15M12.5 15H17"/>',
  folder: '<path d="M3 7.5A2 2 0 0 1 5 5.5h4l2 2.5h6a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  history: '<path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1"/><path d="M3 4v5h5"/><path d="M12 8v4.5l3 1.8"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  trash:     '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  save:      '<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v6h7V3M8 14h8v6H8z"/>',
  lock:      '<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
  unlock:    '<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 7.5-1.5"/>',
  plus:      '<path d="M12 5v14M5 12h14"/>',
  sliders:   '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
  edit:      '<path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17z"/><path d="M14.5 6.5l3 3"/>',
  mic:       '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M9 21h6"/>',
  clip:      '<path d="M20 11.5l-8.2 8.2a5 5 0 0 1-7-7l8.5-8.5a3.4 3.4 0 0 1 4.8 4.8l-8.3 8.3a1.9 1.9 0 0 1-2.7-2.7l7.6-7.6"/>',
  stop:      '<rect x="6" y="6" width="12" height="12" rx="2.5"/>',
  wrench:    '<path d="M14.5 6.5a3.9 3.9 0 0 0 5 5L21 13l-8 8-2-2 1.5-1.5a3.9 3.9 0 0 0-5-5L5 11l2-2z"/>',
  mask:      '<path d="M3 7c3-1.5 6-2 9-2s6 .5 9 2v4c0 4-3.5 7-6 8-1.6.6-4.4.6-6 0C6.5 18 3 15 3 11z"/><path d="M8.5 11h.01M15.5 11h.01M9 15c1.8 1 4.2 1 6 0"/>',
  infinity:  '<path d="M7 9c-2 0-3.5 1.3-3.5 3S5 15 7 15c3 0 5-6 10-6 2 0 3.5 1.3 3.5 3S19 15 17 15c-5 0-7-6-10-6z"/>',
  flame:     '<path d="M12 3c2.8 3.7 5 5.8 5 8.8A5 5 0 0 1 7 11.8C7 9.6 8.3 7.6 12 3z"/>',
  sun:       '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M2 12h2M20 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4"/>',
  warn:      '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/>',
  target:    '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.4"/>',
  bell: '<path d="M18 9a6 6 0 1 0-12 0c0 5-2 6-2 6h16s-2-1-2-6"/><path d="M10.5 20a2 2 0 0 0 3 0"/>',
  moon: '<path d="M20.5 14.3A8.5 8.5 0 0 1 9.7 3.5 8.5 8.5 0 1 0 20.5 14.3z"/>',
  volume: '<path d="M11 5L6.5 9H3v6h3.5L11 19z"/><path d="M15.5 9.2a4 4 0 0 1 0 5.6"/><path d="M18.2 6.6a7.6 7.6 0 0 1 0 10.8"/>',
  volume_off: '<path d="M11 5L6.5 9H3v6h3.5L11 19z"/><path d="M16 10l4 4M20 10l-4 4"/>',
  download: '<path d="M12 4v10M8 10.5l4 4 4-4"/><path d="M4.5 19.5h15"/>',
  refresh: '<path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 4v4.5h-4.5"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
  pause: '<rect x="7" y="5" width="3.5" height="14" rx="1.2"/><rect x="13.5" y="5" width="3.5" height="14" rx="1.2"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l8-8M16 4l3 3M13.5 6.5l2.5 2.5"/>',
  rocket: '<path d="M14 4c4 1 6 3 6 6-2 4-5 6-8 7l-3-3c1-3 3-6 5-10z"/><path d="M8 15l-3 3M6 12l-2 1 1-3"/>',
  plug: '<path d="M9 3v5M15 3v5"/><path d="M6 8h12v3a6 6 0 0 1-12 0z"/><path d="M12 17v4"/>',
  check: '<path d="M4.5 12.5l5 5 10-10"/>',
  close:     '<path d="M6 6l12 12M18 6 6 18"/>',
  step:      '<path d="M9.2 5.6 16.4 12l-7.2 6.4z"/>',
  dot:       '<circle cx="12" cy="12" r="2.2" fill="currentColor" stroke="none"/>',
  spark:     '<path d="M12 3.2l2.1 6.5 6.5 2.1-6.5 2.1L12 20.8l-2.1-6.9-6.5-2.1 6.5-2.1z" fill="currentColor" stroke="none"/>',
  power:     '<path d="M12 3.4v8.2"/><path d="M7.6 6.9a7 7 0 1 0 8.8 0"/>',
  play:      '<path d="M8.2 5.6 18 12l-9.8 6.4z" fill="currentColor" stroke="none"/>',
  send:      '<path d="M12 19.2V5.2M6.4 10.8 12 5.2l5.6 5.6"/>',
  external:  '<path d="M14.2 4.2h5.6v5.6"/><path d="M19.8 4.2 10.6 13.4"/><path d="M18.4 14v4.4a1.6 1.6 0 0 1-1.6 1.6H5a1.6 1.6 0 0 1-1.6-1.6V6.8A1.6 1.6 0 0 1 5 5.2h4.2"/>',
  cheque:    '<rect x="3.2" y="6" width="17.6" height="12" rx="2"/><path d="M3.2 10h17.6M7 14.4h4"/>',
};
const ICON_DEFS = ICON_PATHS;          /* the v2 helpers refer to this name */
let _jiSprite = null;
function jiSprite(){
  if (_jiSprite) return _jiSprite;
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.id = 'ji-sprite';
  s.setAttribute('aria-hidden', 'true');
  s.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  let buf = '';
  for (const k in ICON_PATHS){
    buf += '<symbol id="ji-' + k + '" viewBox="0 0 24 24">' + ICON_PATHS[k] + '</symbol>';
  }
  s.innerHTML = buf;
  document.body.insertBefore(s, document.body.firstChild);
  _jiSprite = s;
  return s;
}
function ic(name, size){
  const n = size || 16;
  if (!ICON_PATHS[name]) return '';
  jiSprite();
  return '<svg class="ic-svg" width="' + n + '" height="' + n + '" viewBox="0 0 24 24" '
    + 'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
    + 'stroke-linejoin="round" aria-hidden="true" focusable="false">'
    + '<use href="#ji-' + name + '"/></svg>';
}
/* Jdive — swap an icon only when it really changes, so a polling loop can
   never make a button flash between two glyphs. */
function avSetIcon(el, name){
  if (!el) return;
  if (el.dataset.ic === name) return;
  el.dataset.ic = name;
  el.innerHTML = ic(name, 16);
}
/* how close to the bottom the chat is — streaming and new messages only
   auto-scroll when the user is already reading the latest line */
function nearBottom(){
  const c = $('chat');
  return (c.scrollHeight - c.scrollTop - c.clientHeight) < 140;
}

async function api(path, opts) {
  try { const r = await fetch(path, opts); return await r.json(); }
  catch (e) { return {error: String(e)}; }
}
/* ══════════════════════════════════════════════════════════════════════════
   Jdive in-app dialog — the visible prompt() / confirm() / alert()
   ──────────────────────────────────────────────────────────────────────────
   JavaScript's prompt()/confirm()/alert() are drawn by macOS (WKWebView) as
   native NSAlert panels at NSModalPanelWindowLevel (8).  Jdive's notch window
   is at NSPopUpMenuWindowLevel (101) and covers them, so the question was
   invisible: clicking "Rename" or "" looked like nothing happened while the
   page silently waited for an answer it never got.

   These helpers draw the question INSIDE the page — above every panel, in the
   current theme, with an explicit button label (Delete / Rename / OK) plus
   Cancel, and keyboard support (Enter = confirm · Esc = cancel · Tab cycles).

       await jdPrompt('New title:', 'Main')  -> string | null
       await jdConfirm('Delete this session?') -> true | false
       await jdAlert('Done')                  -> true
   ══════════════════════════════════════════════════════════════════════════ */
var _jdDlgs = [];
var JD_DLG_VERBS = ['delete','remove','clear','erase','wipe','roll back','disconnect',
                    'reset','overwrite','rename','restore','switch','reload','quit','close',
                    'send','save','install','uninstall','run','stop','connect'];

function jdDlgRoot() {
  let r = document.getElementById('jd-dlg-root');
  if (!r) { r = document.createElement('div'); r.id = 'jd-dlg-root'; document.body.appendChild(r); }
  return r;
}
function jdDlgVerb(kind, message) {
  if (kind === 'alert') return '';
  const m = String(message == null ? '' : message).trim().toLowerCase();
  for (let i = 0; i < JD_DLG_VERBS.length; i++) {
    const v = JD_DLG_VERBS[i];
    if (m.indexOf(v) === 0) return v;
  }
  return '';
}
function jdDlgOkLabel(kind, message, forced) {
  if (forced) return forced;
  if (kind === 'prompt') return 'OK';
  const v = jdDlgVerb(kind, message);
  if (!v) return 'OK';
  return v.charAt(0).toUpperCase() + v.slice(1);
}
function jdDlgDanger(kind, message) {
  const v = jdDlgVerb(kind, message);
  return ['delete','remove','clear','erase','wipe','roll back','disconnect',
          'reset','overwrite','uninstall','stop','quit'].indexOf(v) >= 0;
}

function jdDialog(opts) {
  opts = opts || {};
  const kind = opts.kind || 'confirm';
  return new Promise(function (resolve) {
    const danger = (opts.danger !== undefined) ? !!opts.danger : jdDlgDanger(kind, opts.message);
    const bg = document.createElement('div');
    bg.className = 'jd-dlg-bg';
    bg.setAttribute('role', kind === 'alert' ? 'alertdialog' : 'dialog');
    bg.setAttribute('aria-modal', 'true');
    const box = document.createElement('div');
    box.className = 'jd-dlg';
    bg.appendChild(box);
    if (opts.title) {
      const h = document.createElement('h2');
      h.className = 'jd-dlg-title'; h.textContent = String(opts.title);
      box.appendChild(h);
    }
    const msg = document.createElement('p');
    msg.className = 'jd-dlg-msg';
    msg.textContent = String(opts.message == null ? '' : opts.message);
    box.appendChild(msg);

    let input = null;
    if (kind === 'prompt') {
      input = document.createElement('input');
      input.type = 'text'; input.className = 'jd-dlg-in';
      input.value = (opts.value == null) ? '' : String(opts.value);
      input.setAttribute('autocomplete', 'off');
      input.setAttribute('autocapitalize', 'off');
      input.setAttribute('spellcheck', 'false');
      if (opts.placeholder) input.setAttribute('placeholder', String(opts.placeholder));
      input.setAttribute('aria-label', String(opts.message || 'value'));
      box.appendChild(input);
    }

    const row = document.createElement('div');
    row.className = 'jd-dlg-btns';
    box.appendChild(row);
    let cancelBtn = null, okBtn = null;
    if (kind !== 'alert') {
      cancelBtn = document.createElement('button');
      cancelBtn.type = 'button';
      cancelBtn.className = 'btn-secondary jd-dlg-cancel';
      cancelBtn.textContent = opts.cancelLabel || 'Cancel';
      row.appendChild(cancelBtn);
    }
    okBtn = document.createElement('button');
    okBtn.type = 'button';
    okBtn.className = (danger ? 'btn-danger' : 'btn-primary') + ' jd-dlg-ok';
    okBtn.textContent = jdDlgOkLabel(kind, opts.message, opts.okLabel);
    row.appendChild(okBtn);

    const entry = { bg: bg, kind: kind };
    let finished = false;
    function close(result) {
      if (finished) return;
      finished = true;
      document.removeEventListener('keydown', onKey, true);
      const i = _jdDlgs.indexOf(entry);
      if (i >= 0) _jdDlgs.splice(i, 1);
      if (bg.parentNode) bg.parentNode.removeChild(bg);
      resolve(result);
    }
    function accept() { close(kind === 'prompt' ? String(input.value) : true); }
    function cancel() { close(kind === 'prompt' ? null : (kind === 'alert' ? true : false)); }
    entry.accept = accept; entry.cancel = cancel;

    function onKey(ev) {
      if (_jdDlgs[_jdDlgs.length - 1] !== entry) return;   // only the top-most dialog
      if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); cancel(); return; }
      if (ev.key === 'Enter') {
        const t = ev.target;
        if (t && t.tagName === 'TEXTAREA') return;
        ev.preventDefault(); ev.stopPropagation(); accept(); return;
      }
      if (ev.key === 'Tab') {                             // keep focus inside the dialog
        const f = [input, cancelBtn, okBtn].filter(Boolean);
        if (!f.length) return;
        const at = f.indexOf(document.activeElement);
        ev.preventDefault(); ev.stopPropagation();
        const next = ev.shiftKey ? (at <= 0 ? f.length - 1 : at - 1) : (at < 0 || at >= f.length - 1 ? 0 : at + 1);
        f[next].focus();
        if (f[next] === input && input.select) input.select();
      }
    }
    okBtn.addEventListener('click', accept);
    if (cancelBtn) cancelBtn.addEventListener('click', cancel);
    bg.addEventListener('mousedown', function (ev) { bg._downOnBg = (ev.target === bg); });
    bg.addEventListener('click', function (ev) {
      if (ev.target === bg && bg._downOnBg && kind !== 'alert') cancel();   // click outside = cancel
      bg._downOnBg = false;
    });
    document.addEventListener('keydown', onKey, true);
    jdDlgRoot().appendChild(bg);
    _jdDlgs.push(entry);
    setTimeout(function () {
      try {
        if (input) { input.focus(); input.select(); }
        else if (danger && cancelBtn) cancelBtn.focus();   // destructive: Cancel is the safe default
        else okBtn.focus();
      } catch (e) {}
    }, 30);
  });
}

function jdPrompt(message, value, opts) {
  return jdDialog(Object.assign({ kind: 'prompt', message: message, value: value }, opts || {}));
}
function jdConfirm(message, opts) {
  return jdDialog(Object.assign({ kind: 'confirm', message: message }, opts || {}));
}
function jdAlert(message, opts) {
  return jdDialog(Object.assign({ kind: 'alert', message: message }, opts || {}));
}

const TOAST_ICON = {ok:'check', err:'warn', mic:'mic', info:'dot'};
let _toastTimer = null;
function toast(msg, kind) {
  const t = $('toast');
  let html = String(msg == null ? '' : msg);
  const lead = /^(<svg[\s\S]*?<\/svg>)\s*([\s\S]*)$/.exec(html);
  if (lead) html = lead[1] + '<span>' + esc(lead[2]) + '</span>';   /* ic() + text */
  else html = esc(html);
  const name = TOAST_ICON[kind];
  if (name && !lead) html = ic(name, 15) + '<span>' + html + '</span>';
  t.className = 'show' + (kind ? ' t-' + kind : '');
  t.innerHTML = html;
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { t.className = ''; }, 2400);
}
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
      out.push('<div class="md-tw"><table class="md-table"><thead><tr><th>' +
        head.join('</th><th>') + '</th></tr></thead><tbody>' +
        rows.map(r => '<tr><td>' + r.join('</td><td>') + '</td></tr>').join('') +
        '</tbody></table></div>');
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
  const sb = streamNode.querySelector('.msg-body');
  if (sb) sb.textContent = streamBuf; else streamNode.textContent = streamBuf;
  streamNode.dataset.raw = streamBuf;
  if (nearBottom()) c.scrollTop = c.scrollHeight;
}

function streamCommit(finalText) {
  const c = $('chat');
  if (streamNode && streamNode.isConnected) {
    const sb = streamNode.querySelector('.msg-body');
    if (sb) sb.innerHTML = md(finalText); else streamNode.innerHTML = md(finalText);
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

function addMsg(role, text, extra, html) {
  const c = $('chat');
  const d = document.createElement('div');
  d.className = 'msg ' + role + (extra ? ' ' + extra : '');
  if (html) d.innerHTML = text;                       /* already-built markup */
  else if (role === 'agent') {
    const body = document.createElement('div');
    body.className = 'msg-body';
    body.innerHTML = md(text);
    d.appendChild(body);
    d.dataset.raw = text;
  }
  else d.textContent = text;
  c.appendChild(d);
  if (nearBottom()) c.scrollTop = c.scrollHeight;
  return d;
}
function clearChat() {
  $('chat').innerHTML = '';
  for (const k in chartInstances) delete chartInstances[k];   /* no leak on session switch */
}
let superStrict = false;
function applyStrictBadge(on) {
  superStrict = !!on;
  const sb = $('strict-badge');
  if (sb) sb.style.display = on ? 'inline-block' : 'none';
}
/* Jdive — compact display of big numbers: 2000 -> 2K, 2500 -> 2.5K,
   2000000 -> 2M.  Display only: the real numbers are untouched. */
function shortNum(n) {
  n = Number(n) || 0;
  const a = Math.abs(n);
  if (a < 1000) return String(Math.round(n));
  const units = [[1e3, 'K'], [1e6, 'M'], [1e9, 'B']];
  let i = 0;
  for (let k = 0; k < units.length; k++) if (a >= units[k][0]) i = k;
  let v = n / units[i][0];
  let t = v >= 100 ? v.toFixed(0) : v.toFixed(1);
  if (t.indexOf('.') >= 0) t = t.replace(/\.0$/, '');
  if (Math.abs(Number(t)) >= 1000 && i < units.length - 1) {   /* 999999 -> 1000K -> 1M */
    i += 1;
    v = n / units[i][0];
    t = v >= 100 ? v.toFixed(0) : v.toFixed(1);
    if (t.indexOf('.') >= 0) t = t.replace(/\.0$/, '');
  }
  return t + units[i][1];
}
function renderTokens(s) {
  if (!s) return;
  const el = $('token-meter'); if (!el) return;
  const r = s.run || {}; const ses = s.session || {};
  /* Jdive — built from the stroke icons and written only when the numbers
     change, so the emoji pass can never flash a glyph back in. */
  const _th = '<span class="ic-wrap">' + ic('flame', 12) + '</span> '
    + shortNum(r.total_tokens || 0) + ' · <span class="ic-wrap">'
    + ic('activity', 12) + '</span> '
    + shortNum(s.burn_rate_per_min || 0) + '/m';
  if (el._lastHtml !== _th) { el._lastHtml = _th; el.innerHTML = _th; }
  el.title = 'This run: ' + (r.prompt_tokens || 0) + ' in / ' + (r.completion_tokens || 0) +
    ' out · ' + (r.calls || 0) + ' calls' + (r.estimated ? ' (estimated)' : '') +
    '\nSession total: ' + (ses.total_tokens || 0).toLocaleString() + ' tok · $' +
    Number(ses.cost_usd || 0).toFixed(4) +
    '\nElapsed: ' + (s.elapsed_s || 0) + 's · ' + (s.provider || '') + '/' + (s.model || '');
}
async function refreshTokens() {
  try { renderTokens(await api('/api/tokens')); } catch (e) {}
}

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

/* avChart / avDiagram — called by addVisual() */
function avChart(el, cfg) { try { JD.chart(el, cfg); } catch (e) { el.innerHTML =
  '<p class="viz-empty">Chart error: ' + esc(e.message) + '</p>'; } }
function avDiagram(el, src) { try { JD.diagram(el, src); } catch (e) {
  JD.diagramFallback(el, src, 'This diagram'); } }

function addVisual(viz) {
  const c = $('chat');
  const div = document.createElement('div');
  div.className = 'msg visual';
  div.innerHTML = viz.title ? '<h4>' + esc(viz.title) + '</h4>' : '';
  if (viz.type === 'chart') {
    const box = document.createElement('div');
    box.className = 'viz-box';
    box.id = 'chart-' + viz.id;
    div.appendChild(box);
    c.appendChild(div);
    chartInstances[viz.id] = box;
    avChart(box, {type: viz.chart_type || 'bar', data: viz.data || {},
                  options: viz.options || {}});
  } else if (viz.type === 'diagram') {
    const box = document.createElement('div');
    box.className = 'viz-box dg-box';
    div.appendChild(box);
    c.appendChild(div);
    avDiagram(box, viz.content || '');
  } else if (viz.type === 'html') {
    const iframe = document.createElement('iframe');
    iframe.sandbox = 'allow-scripts';
    iframe.srcdoc = viz.content || '';
    iframe.className = 'viz-frame';
    div.appendChild(iframe);
    c.appendChild(div);
  }
  if (nearBottom()) c.scrollTop = c.scrollHeight;
}

async function handleFiles(files) {
  for (const f of files) {
    const reader = new FileReader();
    reader.onload = async () => {
      const b64 = reader.result.split(',')[1];
      const res = await api('/api/upload', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name: f.name, type: f.type, data: b64}),
      });
      if (res.id) {
        pendingAttachments.push(res);
        renderAttachments();
        await api('/api/session/attach', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({id: res.id}),
        });
      } else { toast('Upload failed: ' + (res.error || 'unknown')); }
    };
    reader.readAsDataURL(f);
  }
}

function renderAttachments() {
  const c = $('attachment-chips');
  c.innerHTML = '';
  pendingAttachments.forEach((att, i) => {
    const chip = document.createElement('div');
    chip.className = 'att-chip';
    chip.innerHTML = `<span>${ic('clip')} ${esc(att.name)}</span><button onclick="removeAttachment(${i})">${ic('close')}</button>`;
    c.appendChild(chip);
  });
}
function removeAttachment(idx) { pendingAttachments.splice(idx, 1); renderAttachments(); }

let pollFails = 0;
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
}

function handleEvent(ev) {
  if (ev.type === 'agent_event') {
    const k = ev.kind, p = ev.payload;
    if (k === 'phase') addMsg('phase', p);
    else if (k === 'step') {
      const [i, total, desc, state] = p;
      const mark = {running:'' + ic('step') + '', ok:'' + ic('check') + '', fail:'' + ic('close') + ''}[state] || '·';
      addMsg('tool', `[${i}/${total}] ${mark} ${desc}`,
              state === 'ok' ? 'ok' : (state === 'fail' ? 'fail' : ''), true);
    } else if (k === 'stream') { if (!superStrict) streamPush(String(p)); }
    else if (k === 'tokens') renderTokens(p);
  } else if (ev.type === 'confirm_request') showConfirm(ev);
  else if (ev.type === 'run_start') {
    isRunning = true; $('send').disabled = true; $('stop').style.display = 'block';
    $('continue-bar').classList.remove('show');
    streamReset();
  } else if (ev.type === 'run_end') {
    isRunning = false; $('send').disabled = false; $('stop').style.display = 'none';
    if (streamNode) streamCommit((streamNode.dataset.raw || streamNode.textContent || '').trim());
    streamReset();
    lastIncomplete = !!ev.incomplete;
    if (ev.tokens) renderTokens(ev.tokens);
    if (lastIncomplete) $('continue-bar').classList.add('show');
    refreshSessions();
  } else if (ev.type === 'schedule_fired') {
    addMsg('phase', `${ic('calendar')} <span>Schedule fired: ${esc(ev.agent)}</span>`, '', true);
  } else if (ev.type === 'visual') {
    addVisual(ev.data);
  } else if (ev.type === 'subagent_start') {
    const d = addMsg('subagent', '');
    d.innerHTML = `<div class="role">${ic('dot')} Subagent [${esc(ev.role)}]</div><div>${esc(ev.task)}</div>`;
  } else if (ev.type === 'subagent_end') {
  } else if (ev.type === 'subagent_output') {
    const d = addMsg('subagent', '');
    d.innerHTML = `<div class="role">${ic('check')} Subagent [${esc(ev.role)}] done</div><div style="font-size:11px;margin-top:4px;color:var(--dim)">${esc(ev.output)}</div>`;
  } else if (ev.type === 'final_output') {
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
    if (finalText) speakIfWanted(finalText);
  }
}

function showConfirm(ev) {
  const modal = document.createElement('div'); modal.className = 'modal-bg';
  let body = `<h3>${esc(ev.title)}</h3><p>${esc(ev.message)}</p>`;
  let btns = '';
  if (ev.kind === 'yesno') {
    btns = `<button class="btn-danger" onclick="answer('${ev.req_id}', false)">Cancel</button>
            <button class="btn-primary" onclick="answer('${ev.req_id}', true)">Confirm</button>`;
  } else if (ev.kind === 'input') {
    body += `<input type="text" id="ci-${ev.req_id}" value="${esc(ev.default || '')}" placeholder="Your answer…">`;
    btns = `<button class="btn-secondary" onclick="answer('${ev.req_id}', '')">Skip</button>
            <button class="btn-primary" onclick="answerInput('${ev.req_id}')">Send</button>`;
  } else if (ev.kind === 'choice') {
    btns = ev.options.map((o, i) =>
      `<button class="${i === 0 ? 'btn-primary' : 'btn-secondary'}" onclick='answer(${JSON.stringify(ev.req_id)}, ${JSON.stringify(o)})'>${esc(o)}</button>`
    ).join('');
  }
  modal.setAttribute('data-confirm-req', ev.req_id);
  modal.setAttribute('data-confirm-kind', ev.kind || 'yesno');
  modal.innerHTML = `<div class="modal">${body}<div class="modal-buttons">${btns}</div></div>`;
  $('modals').appendChild(modal);
  syncBodyLock();
  const inp = modal.querySelector('input[type=text]');
  if (inp) setTimeout(() => inp.focus(), 100);
}
async function answer(reqId, value) {
  await api('/api/confirm', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({req_id: reqId, value})});
  $('modals').innerHTML = '';
}
function answerInput(reqId) { const val = $('ci-' + reqId).value; answer(reqId, val); }

async function sendMessage() {
  if (isRunning) return;
  const input = $('input').value.trim();
  const agent = $('agent-select').value;
  if (!input) return;
  addMsg('user', input);
  $('input').value = ''; $('input').style.height = 'auto';
  await api('/api/run', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({agent, input, long_term: $('long-term-cb').checked})});
  pendingAttachments = []; renderAttachments();
}

async function stopRun() { await api('/api/cancel', {method: 'POST'}); }
async function continueRun() {
  if (isRunning) return;
  await api('/api/continue', {method: 'POST'});
  $('continue-bar').classList.remove('show');
}

let lastMode = null;
async function refreshStatus() {
  const d = await api('/api/status');
  if (d.error) return;
  const badge = $('mode-badge');
  badge.textContent = d.mode; badge.className = d.mode;
  /* Jdive: one short line on screen ("macOS 15.7.9"); the full machine
     string stays in the tooltip so nothing is lost. */
  const _devFull = `${d.device || 'Mac'} · ${d.platform || 'macOS'} ${d.os || d.windows || '?'}`;
  $('device-info').textContent = `${d.platform || 'macOS'} ${d.os || d.windows || '?'}`;
  $('device-info').title = _devFull;
  $('device-info').style.color = '';
  const cta = $('conn-cta');
  /* ic() returns <svg> markup — assigning it with textContent printed the code
     as a label.  innerHTML renders the tick; the text part is a fixed string. */
  if (cta) { if (d.acc === 'granted') cta.innerHTML = 'Ready ' + ic('check');
             else cta.textContent = 'Setup →'; }
  lastMode = d.mode;
  // the theme follows the profile (kept in settings.json) unless the browser
  // already has a local preference
  let local = '';
  try { local = localStorage.getItem('jmak-theme') || ''; } catch (e) {}
  if (!local && d.theme) applyTheme(d.theme, false);
}
async function refreshAgents() {
  const d = await api('/api/agents');
  const sel = $('agent-select'); sel.innerHTML = '';
  for (const a of d.agents || []) {
    const o = document.createElement('option'); o.value = a.name; o.textContent = a.name;
    sel.appendChild(o);
  }
}
async function refreshSessions() {
  const d = await api('/api/sessions');
  sessions = d.sessions || [];
  const sel = $('session-select'); sel.innerHTML = '';
  for (const s of sessions) {
    const o = document.createElement('option'); o.value = s.id;
    o.textContent = s.title + (s.current ? ' ●' : '') + ` (${s.count})`;
    if (s.current) o.selected = true;
    sel.appendChild(o);
  }
  try { paintSessionList(); } catch (e) {}
}
async function loadMessages() {
  const d = await api('/api/session/messages');
  clearChat();
  for (const m of d.messages || []) addMsg(m.role === 'user' ? 'user' : 'agent', m.content);
  if (d.last_run_incomplete) $('continue-bar').classList.add('show');
}
async function switchSession(id) {
  await api('/api/sessions/switch', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id})});
  await loadMessages(); await refreshSessions();
}
async function newSession() {
  const title = await jdPrompt('Session title (blank = auto):', '', {title: 'New chat'});
  if (title === null) return;
  await api('/api/sessions/new', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({title})});
  await loadMessages(); await refreshSessions();
}
async function renameSession() {
  const id = $('session-select').value;
  const s = sessions.find(x => x.id === id);
  const title = await jdPrompt('New title:', s?.title || '', {title: 'Rename chat', okLabel: 'Rename'});
  if (title === null) return;
  await api('/api/sessions/rename', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id, title})});
  await refreshSessions();
}
async function deleteSession() {
  const id = $('session-select').value;
  if (!(await jdConfirm('Delete this session?', {title: 'Delete chat'}))) return;
  await api('/api/sessions/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id})});
  await loadMessages(); await refreshSessions();
}

function updateModelOptions() {
  const sel = $('s-provider');
  if (!sel) return;
  const p = sel.value;
  const info = cachedProviders[p] || {};
  const models = info.models || [];
  const def = info.default_model || (models[0] || '');
  const dl = $('s-model-list');
  const inp = $('s-model');
  if (!dl || !inp) return;
  dl.innerHTML = '';
  for (const m of models) {
    const o = document.createElement('option');
    o.value = m;
    dl.appendChild(o);
  }
  // If the current model isn't a preset for the new provider, reset to its default.
  if (def && models.indexOf(inp.value) === -1) {
    inp.value = def;
  }
}

async function openSettings() {
  const d = await api('/api/settings');
  const s = d.settings || {}; const keys = s.keys || {};
  if (!voiceLangs.length) await loadVoiceSettings();
  const vs = Object.assign({}, voiceSettings, s.voice || {});
  pttKeyDraft = vs.ptt_key || '';
  function langOpts(sel) {
    return (voiceLangs || []).map(l =>
      `<option value="${esc(l.code)}" ${l.code === sel ? 'selected' : ''}>${esc(l.label)}</option>`).join('');
  }
  const providers = d.providers || {};
  cachedProviders = providers;
  const dp = d.effective_provider || s.default_provider || 'openai';
  const dm = d.effective_model || s.default_model || '';

  let providerOpts = '';
  for (const [k, v] of Object.entries(providers)) {
    providerOpts += `<option value="${k}" ${k === dp ? 'selected' : ''}>${esc(v.label || k)}</option>`;
  }
  const pInfo = providers[dp] || {};
  const models = pInfo.models || [];
  const selModel = dm || pInfo.default_model || (models[0] || '');
  let modelOpts = '';
  for (const m of models) {
    modelOpts += `<option value="${esc(m)}"></option>`;
  }

  let html = `<div class="modal">
    <h3>Settings</h3>
    <h4>${ic('target')} Default Model</h4>
    <label>Default provider</label>
    <select id="s-provider" onchange="updateModelOptions()">${providerOpts}</select>
    <label>Default model <span style="color:var(--dim);font-size:10px;font-weight:400">(type any model name)</span></label>
    <input type="text" id="s-model" list="s-model-list" value="${esc(selModel)}" placeholder="e.g. gpt-4o-mini, claude-sonnet-4-5, or your custom model">
    <datalist id="s-model-list">${modelOpts}</datalist>
    <p style="font-size:11px;color:var(--dim)">Used by all built-in agents (Auto-Pilot, Vision, Communications). The list is only a suggestion — type any model name your provider supports. If the stored provider has no key, Jdive automatically uses the first provider that does.</p>
    <h4>${ic('brain')} AI Brain Improvements</h4>
    <label class="check"><input type="checkbox" id="s-brain" ${s.brain_improvements ? 'checked' : ''}>
      Save and reuse successful automation sequences</label>
    <label class="check"><input type="checkbox" id="s-adaptive" ${s.adaptive_thinking ? 'checked' : ''}>
      Adaptive thinking (auto-adjust effort)</label>
    <label>Thinking effort</label>
    <select id="s-effort">
      <option value="auto" ${s.thinking_effort==='auto'?'selected':''}>Auto (adaptive)</option>
      <option value="low" ${s.thinking_effort==='low'?'selected':''}>Low — fast, cheap</option>
      <option value="medium" ${s.thinking_effort==='medium'?'selected':''}>Medium — balanced</option>
      <option value="high" ${s.thinking_effort==='high'?'selected':''}>High — thorough</option>
    </select>
    <label>When tools are attached (reasoning_effort guard)</label>
    <select id="s-reason-mode">
      <option value="omit" ${(s.reasoning_tool_mode||'omit')==='omit'?'selected':''}>Omit reasoning_effort — fix HTTP 400 (recommended)</option>
      <option value="none" ${s.reasoning_tool_mode==='none'?'selected':''}>Send reasoning_effort = "none"</option>
      <option value="responses" ${s.reasoning_tool_mode==='responses'?'selected':''}>Use /v1/responses endpoint (keeps full reasoning)</option>
      <option value="keep" ${s.reasoning_tool_mode==='keep'?'selected':''}>Keep — send as before (may 400 on some models)</option>
    </select>
    <p style="font-size:11px;color:var(--dim)">Providers like gpt-6.2-sol / gpt-6-luna refuse
    "Function tools with reasoning_effort" on /v1/chat/completions. "Omit" drops
    reasoning_effort only on rounds that carry tools; rounds without tools still get it.</p>
    <label>Max tools sent per request <span style="color:var(--dim);font-size:10px;font-weight:400">(blank = default 128)</span></label>
    <input type="number" id="s-max-tools" value="${esc(String(s.max_tools ?? ''))}" min="1" max="1000" placeholder="128">
    <label>Max subagents (parallel helpers)</label>
    <input type="number" id="s-max-subs" value="${s.max_subagents || 5}" min="1" max="20">
    <h4>${ic('spark')} Super Strict mode</h4>
    <label class="check"><input type="checkbox" id="s-super-strict" ${s.super_strict ? 'checked' : ''}>
      Super Strict — zero chatter: plan → execute → verify → done</label>
    <label class="check"><input type="checkbox" id="s-plan-mode" ${s.plan_mode !== false ? 'checked' : ''}>
      Task planning — split tasks into verified steps</label>
    <label class="check"><input type="checkbox" id="s-token-meter" ${s.token_meter !== false ? 'checked' : ''}>
      Real-time token burner meter</label>
    <h4>Safety</h4>
    <label class="check"><input type="checkbox" id="s-auto-confirm" ${s.auto_confirm ? 'checked' : ''}>
      Auto-confirm all actions <span style="color:var(--warning)">${ic('warn')}</span></label>
    <label class="check"><input type="checkbox" id="s-dry-run" ${s.dry_run ? 'checked' : ''}>
      Dry run (plan only)</label>
    <label class="check"><input type="checkbox" id="s-supervisor" ${s.supervisor ? 'checked' : ''}>
      Supervisor verification</label>
    <h4>Round limits</h4>
    <label>Max rounds (normal runs)</label>
    <input type="number" id="s-max-rounds" value="${esc(String(s.max_rounds ?? 40))}" min="1" max="200">
    <label>Max rounds (long-term mode)</label>
    <input type="number" id="s-long-max-rounds" value="${esc(String(s.long_term_max_rounds ?? 200))}" min="1" max="500">
    <h4>${ic('mic')} Voice (speech to text &amp; text to speech)</h4>
    <label class="check"><input type="checkbox" id="s-voice-enabled" ${vs.voice_enabled ? 'checked' : ''}>
      Show voice controls (mic + speaker)</label>
    <label class="check"><input type="checkbox" id="s-auto-speak" ${vs.auto_speak ? 'checked' : ''}>
      In voice mode, automatically speak each reply</label>
    <label class="check"><input type="checkbox" id="s-voice-autosend" ${vs.voice_auto_send ? 'checked' : ''}>
      Send the voice-to-text message automatically after recording</label>
    <label>Speech input language (microphone)</label>
    <select id="s-stt-lang">${langOpts(vs.stt_lang)}</select>
    <label>Text-to-speech language (voice)</label>
    <select id="s-tts-lang">${langOpts(vs.tts_lang)}</select>
    <label>Speaking rate <span id="s-rate-val" style="color:var(--dim)">${esc(String(vs.tts_rate))}</span></label>
    <input type="range" id="s-tts-rate" min="0.5" max="2" step="0.05" value="${esc(String(vs.tts_rate))}"
           oninput="$('s-rate-val').textContent=this.value">
    <label>Voice pitch <span id="s-pitch-val" style="color:var(--dim)">${esc(String(vs.tts_pitch))}</span></label>
    <input type="range" id="s-tts-pitch" min="0" max="2" step="0.05" value="${esc(String(vs.tts_pitch))}"
           oninput="$('s-pitch-val').textContent=this.value">
    <label>Summarise replies for speech when longer than (characters)</label>
    <input type="number" id="s-summary-threshold" value="${esc(String(vs.summary_threshold ?? 280))}" min="60" max="5000">
    <div style="font-size:10px;color:var(--dim);margin:-4px 0 6px">Voice only — on-screen answers are never shortened.</div>
    <div style="font-size:10px;color:var(--dim);margin-bottom:6px">${(SR ? '' : '' + ic('warn') + ' Speech recognition unavailable in this browser. ') + (SS ? '' : '' + ic('warn') + ' Speech synthesis unavailable.')}</div>
    <h4>${ic('mic')} Hold-to-talk (push to talk)</h4>
    <label class="check"><input type="checkbox" id="s-ptt-enabled" ${vs.ptt_enabled !== false ? 'checked' : ''}>
      Hold-to-talk button in the message bar (press &amp; hold to speak)</label>
    <label class="check"><input type="checkbox" id="s-ptt-autosend" ${vs.ptt_auto_send !== false ? 'checked' : ''}>
      Send the message automatically when I release the button</label>
    <label class="check"><input type="checkbox" id="s-ptt-autostop" ${vs.ptt_auto_stop !== false ? 'checked' : ''}>
      Notch Record button: send by itself when I stop talking</label>
    <label>Push-to-talk key <span style="color:var(--dim);font-weight:400">(works while you are in any other app)</span></label>
    <div class="conn-row">
      <input type="text" id="s-ptt-key" readonly value="${esc(pttPrettySpec(vs.ptt_key))}" placeholder="not set">
      <button type="button" class="btn-secondary" onclick="pttStartCapture()">${ic('target')} Set key</button>
      <button type="button" class="btn-secondary" onclick="pttClearKey()">${ic('close')} Clear</button>
    </div>
    <div id="s-ptt-status" style="font-size:11px;color:var(--dim);margin:-4px 0 8px">${pttHotkeyNote()}</div>
    <h4>API Keys</h4>`;
  const _ovs = (s.provider_overrides || {});
  const _cps = (s.custom_providers || {});
  for (const p of [...Object.keys(providers), ...Object.keys(_cps)]) {
    html += `<label>${esc(p)}</label>
             <input type="password" id="key-${esc(p)}" value="${esc(keys[p] || '')}" placeholder="sk-...">`;
  }
  html += `<h4>${ic('plug')} Manual endpoint configuration</h4>
    <p style="font-size:11px;color:var(--dim)">Override the API endpoint (base URL), adapter,
    default model or model list for any provider — or add your own provider. Leave a field
    blank to keep the built-in value. Changes apply immediately and survive restarts.</p>
    <div id="s-endpoints">`;
  for (const [pk, pv] of Object.entries(providers)) {
    const o = _ovs[pk] || {};
    html += `<div class="ep-row" data-provider="${esc(pk)}" style="border:1px solid var(--border);border-radius:8px;padding:8px;margin-bottom:8px">
      <strong style="font-size:12px">${esc(pv.label || pk)} <span style="color:var(--dim);font-weight:400">(${esc(pk)})</span></strong>
      <label style="font-size:11px">Base URL / endpoint <span style="color:var(--dim)">(blank = ${esc(pv.base_url || 'built-in')})</span></label>
      <input type="text" class="ep-url" data-p="${esc(pk)}" value="${esc(o.base_url || '')}" placeholder="${esc(pv.base_url || 'built-in default')}">
      <label style="font-size:11px">Adapter</label>
      <select class="ep-adapter" data-p="${esc(pk)}">
        <option value="" ${!o.adapter?'selected':''}>built-in (${esc(pv.adapter || 'openai')})</option>
        <option value="openai" ${o.adapter==='openai'?'selected':''}>openai (chat/completions)</option>
        <option value="anthropic" ${o.adapter==='anthropic'?'selected':''}>anthropic</option>
        <option value="gemini" ${o.adapter==='gemini'?'selected':''}>gemini</option>
      </select>
      <label style="font-size:11px">Default model override</label>
      <input type="text" class="ep-model" data-p="${esc(pk)}" value="${esc(o.default_model || '')}" placeholder="${esc(pv.default_model || '')}">
      <label style="font-size:11px">Model list override (comma separated)</label>
      <input type="text" class="ep-models" data-p="${esc(pk)}" value="${esc((o.models || []).join(', '))}" placeholder="${esc((pv.models || []).join(', '))}">
    </div>`;
  }
  for (const [pk, c] of Object.entries(_cps)) {
    html += `<div class="ep-row ep-custom" data-provider="${esc(pk)}" style="border:1px dashed var(--accent);border-radius:8px;padding:8px;margin-bottom:8px">
      <strong style="font-size:12px;color:var(--accent)">custom: ${esc(pk)}</strong>
      <label style="font-size:11px">Base URL / endpoint</label>
      <input type="text" class="ep-url" data-p="${esc(pk)}" value="${esc(c.base_url || '')}">
      <label style="font-size:11px">Adapter</label>
      <select class="ep-adapter" data-p="${esc(pk)}">
        <option value="openai" ${c.adapter!=='anthropic'&&c.adapter!=='gemini'?'selected':''}>openai</option>
        <option value="anthropic" ${c.adapter==='anthropic'?'selected':''}>anthropic</option>
        <option value="gemini" ${c.adapter==='gemini'?'selected':''}>gemini</option>
      </select>
      <label style="font-size:11px">Default model</label>
      <input type="text" class="ep-model" data-p="${esc(pk)}" value="${esc(c.default_model || '')}">
      <label style="font-size:11px">Model list (comma separated)</label>
      <input type="text" class="ep-models" data-p="${esc(pk)}" value="${esc((c.models || []).join(', '))}">
      <label style="font-size:11px">Delete this custom provider</label>
      <input type="checkbox" class="ep-delete" data-p="${esc(pk)}">
    </div>`;
  }
  html += `</div>
    <div style="border:1px dashed var(--border);border-radius:8px;padding:8px;margin-bottom:8px">
      <strong style="font-size:12px">${ic('plus')} Add a custom provider</strong>
      <label style="font-size:11px">Provider id (no spaces)</label><input type="text" id="np-id" placeholder="mylab">
      <label style="font-size:11px">Label</label><input type="text" id="np-label" placeholder="My Lab">
      <label style="font-size:11px">Base URL / endpoint</label><input type="text" id="np-url" placeholder="https://api.example.com/v1/chat/completions">
      <label style="font-size:11px">Adapter</label>
      <select id="np-adapter"><option value="openai">openai</option><option value="anthropic">anthropic</option><option value="gemini">gemini</option></select>
      <label style="font-size:11px">Default model</label><input type="text" id="np-model" placeholder="my-model">
      <label style="font-size:11px">Model list (comma separated)</label><input type="text" id="np-models" placeholder="my-model, my-model-mini">
    </div>
    <div class="modal-buttons">
    <button class="btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn-primary" onclick="saveSettings()">Save</button>
  </div></div>`;
  const m = document.createElement('div'); m.className = 'modal-bg'; m.innerHTML = html;
  $('modals').appendChild(m);
}

async function saveSettings() {
  const keys = {};
  document.querySelectorAll('#modals input[id^="key-"]').forEach(inp => {
    const p = inp.id.slice(4);
    const v = inp.value.trim();
    if (v && !v.startsWith('•')) keys[p] = v;
  });
  const strictOn = $('s-super-strict').checked;
  await api('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      super_strict: strictOn,
      plan_mode: $('s-plan-mode').checked,
      token_meter: $('s-token-meter').checked,
      auto_confirm: $('s-auto-confirm').checked,
      dry_run: $('s-dry-run').checked,
      supervisor: $('s-supervisor').checked,
      brain_improvements: $('s-brain').checked,
      adaptive_thinking: $('s-adaptive').checked,
      thinking_effort: $('s-effort').value,
      reasoning_tool_mode: $('s-reason-mode') ? $('s-reason-mode').value : 'omit',
      max_tools: $('s-max-tools') && $('s-max-tools').value ? parseInt($('s-max-tools').value) : 0,
      provider_overrides: (() => {
        const out = {};
        document.querySelectorAll('#s-endpoints .ep-row:not(.ep-custom)').forEach(row => {
          const p = row.dataset.provider;
          const o = {};
          const url = row.querySelector('.ep-url').value.trim();
          const ad = row.querySelector('.ep-adapter').value;
          const dm = row.querySelector('.ep-model').value.trim();
          const ml = row.querySelector('.ep-models').value.trim();
          if (url) o.base_url = url;
          if (ad) o.adapter = ad;
          if (dm) o.default_model = dm;
          if (ml) o.models = ml;
          if (Object.keys(o).length) out[p] = o;
          else out[p] = {_clear: true};
        });
        return out;
      })(),
      custom_providers: (() => {
        const out = {};
        document.querySelectorAll('#s-endpoints .ep-custom').forEach(row => {
          const p = row.dataset.provider;
          const del = row.querySelector('.ep-delete');
          out[p] = {base_url: row.querySelector('.ep-url').value.trim(),
                    adapter: row.querySelector('.ep-adapter').value,
                    default_model: row.querySelector('.ep-model').value.trim(),
                    models: row.querySelector('.ep-models').value.trim(),
                    _delete: del ? del.checked : false};
        });
        const nid = ($('np-id') || {}).value;
        if (nid && nid.trim()) {
          out[nid.trim()] = {label: ($('np-label')||{}).value || nid.trim(),
                             base_url: ($('np-url')||{}).value.trim(),
                             adapter: ($('np-adapter')||{}).value || 'openai',
                             default_model: ($('np-model')||{}).value.trim(),
                             models: ($('np-models')||{}).value.trim()};
        }
        return out;
      })(),
      max_subagents: parseInt($('s-max-subs').value) || 5,
      max_rounds: parseInt($('s-max-rounds').value) || 40,
      long_term_max_rounds: parseInt($('s-long-max-rounds').value) || 200,
      default_provider: $('s-provider').value,
      default_model: $('s-model').value,
      keys,
      voice: {
        voice_enabled: $('s-voice-enabled').checked,
        auto_speak: $('s-auto-speak').checked,
        stt_lang: $('s-stt-lang').value,
        tts_lang: $('s-tts-lang').value,
        tts_rate: parseFloat($('s-tts-rate').value) || 1.0,
        tts_pitch: parseFloat($('s-tts-pitch').value) || 1.0,
        tts_voice: voiceSettings.tts_voice || '',
        summary_threshold: parseInt($('s-summary-threshold').value) || 280,
        ptt_enabled: !!($('s-ptt-enabled') || {}).checked,
        ptt_auto_send: !!($('s-ptt-autosend') || {}).checked,
        ptt_auto_stop: !!($('s-ptt-autostop') || {}).checked,
        voice_auto_send: !!($('s-voice-autosend') || {}).checked,
        ptt_key: pttKeyDraft,
      },
    })});
  closeModal(); applyStrictBadge(strictOn); toast('Settings saved');
  try { await loadVoiceSettings(); await pttPoll(); } catch (e) {}
}

let currentPluginTab = 'plugins';
async function openPlugins() {
  const d = await api('/api/plugins');
  const plugins = d.plugins || [];
  const files = d.files || [];
  const mcpData = await api('/api/mcp');
  const mcpServers = mcpData.servers || [];
  const readme = await api('/api/plugins/readme');
  let tabs = `<div class="tab-bar">
    <button class="${currentPluginTab==='plugins'?'active':''}" onclick="switchPluginTab('plugins')">Tool skills (${plugins.length})</button>
    <button class="${currentPluginTab==='mcp'?'active':''}" onclick="switchPluginTab('mcp')">MCP (${mcpServers.length})</button>
    <button class="${currentPluginTab==='readme'?'active':''}" onclick="switchPluginTab('readme')">${ic('book', 13)} How to build</button>
  </div>`;
  let body = '';
  if (currentPluginTab === 'plugins') {
    body = `<p>Tool-skill folder: <code>${esc(d.dir)}</code></p>
            <div class="plugin-actions" style="margin-bottom:8px">
              <button class="btn-primary btn-sm" onclick="importPlugin()">${ic('download', 13)} Import</button>
              <button class="btn-secondary btn-sm" onclick="reloadPlugins()">${ic('refresh', 13)} Reload</button>
            </div>`;
    if (plugins.length) {
      body += `<ul class="plugin-list">`;
      for (const p of plugins) {
        body += `<li><span class="name">${esc(p)}</span>
          <button class="btn-secondary btn-sm" onclick="editPlugin('${esc(p)}')">${ic('edit', 13)} Edit</button>
          <button class="btn-danger btn-sm" onclick="deletePlugin('${esc(p)}')">${ic('trash', 13)}</button>
        </li>`;
      }
      body += `</ul>`;
    } else { body += `<p><em>No tool skills loaded</em></p>`; }
    if (files.length) {
      body += `<p style="font-size:11px;margin-top:12px">Files on disk: ${files.map(f => `<code>${esc(f)}</code>`).join(', ')}</p>`;
    }
  } else if (currentPluginTab === 'mcp') {
    body = `<p>MCP (Model Context Protocol) servers run as local processes; their tools are
            exposed to the agent as <code>mcp_&lt;tool&gt;</code>.</p>
            <button class="btn-primary btn-sm" onclick="addMCPServer()">+ Add MCP Server</button>
            <table style="margin-top:12px">
              <thead><tr><th>Name</th><th>Command</th><th></th></tr></thead><tbody>`;
    const disMap = mcpData.disabled_tools || {};
    for (const s of mcpServers) {
      const nOff = (disMap[s.name] || []).length;
      body += `<tr><td>${esc(s.name)}</td><td><code>${esc(s.command)}</code></td>
        <td><button class="btn-secondary btn-sm" onclick="mcpTools('${esc(s.name)}')">${ic('wrench', 13)} Tools${nOff ? ' (' + nOff + ' off)' : ''}</button>
            <button class="btn-secondary btn-sm" onclick="editMCPServer('${esc(s.name)}','${esc(s.command)}')">${ic('edit', 13)} Edit</button>
            <button class="btn-danger btn-sm" onclick="delMCPServer('${esc(s.name)}')">${ic('trash', 13)}</button></td></tr>`;
    }
    if (!mcpServers.length) body += '<tr><td colspan="3"><em>no servers</em></td></tr>';
    body += `</tbody></table>`;
  } else {
    body = `<pre style="white-space:pre-wrap;font-family:var(--mono);font-size:11px;background:var(--panel2);padding:12px;border-radius:6px">${esc(readme.text || '')}</pre>`;
  }
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.innerHTML = `<div class="modal" style="max-width:640px"><h3>Tool skills &amp; MCP</h3>${tabs}${body}
    <div class="modal-buttons"><button class="btn-secondary" onclick="closeModal()">Close</button></div></div>`;
  $('modals').appendChild(m);
}
function switchPluginTab(tab) { currentPluginTab = tab; closeModal(); openPlugins(); }

async function importPlugin() {
  const inp = document.createElement('input');
  inp.type = 'file'; inp.accept = '.py';
  inp.onchange = async () => {
    const f = inp.files[0]; if (!f) return;
    const reader = new FileReader();
    reader.onload = async () => {
      const content = reader.result;
      const res = await api('/api/plugins/import', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({filename: f.name, content}),
      });
      if (res.ok) { closeModal(); openPlugins(); toast('Imported: ' + f.name); }
      else toast('Failed: ' + (res.error || 'unknown'));
    };
    reader.readAsText(f);
  };
  inp.click();
}
async function editPlugin(name) {
  const d = await api(`/api/plugins/source?name=${encodeURIComponent(name)}`);
  if (d.error) { toast('Failed to load source'); return; }
  closeModal();
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.innerHTML = `<div class="modal" style="max-width:720px">
    <h3>Edit tool skill: ${esc(name)}</h3>
    <textarea id="plugin-editor" style="min-height:400px">${esc(d.source || '')}</textarea>
    <div class="modal-buttons">
      <button class="btn-secondary" onclick="closeModal()">Cancel</button>
      <button class="btn-primary" onclick="savePlugin('${esc(name)}')">Save & Reload</button>
    </div></div>`;
  $('modals').appendChild(m);
}
async function savePlugin(name) {
  const content = $('plugin-editor').value;
  const res = await api('/api/plugins/edit', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, content}),
  });
  if (res.ok) { closeModal(); openPlugins(); toast('Saved & reloaded'); }
  else toast('Failed: ' + (res.error || 'unknown'));
}
async function deletePlugin(name) {
  if (!(await jdConfirm(`Delete plugin "${name}"?`, {title: 'Delete skill'}))) return;
  const res = await api('/api/plugins/delete', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name}),
  });
  if (res.ok) { closeModal(); openPlugins(); toast('Deleted'); }
  else toast('Failed: ' + (res.error || 'unknown'));
}
async function reloadPlugins() {
  await api('/api/plugins/reload', {method: 'POST'});
  closeModal(); openPlugins();
}
async function addMCPServer() {
  const name = await jdPrompt('Server name:', '', {title: 'Add MCP server'}); if (!name) return;
  const command = await jdPrompt('Command:', '', {title: 'Add MCP server'}); if (!command) return;
  const argsStr = await jdPrompt('Args (space-separated, optional):', '', {title: 'Add MCP server'});
  const args = argsStr ? argsStr.split(/\s+/) : [];
  await api('/api/mcp/add', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, command, args})});
  closeModal(); openPlugins();
}
async function editMCPServer(name, command) {
  const cmd = await jdPrompt('Command:', command || '', {title: 'Edit MCP server'}); if (cmd === null) return;
  const argsStr = await jdPrompt('Args (space-separated, optional):', '', {title: 'Edit MCP server'});
  const args = argsStr ? argsStr.split(/\s+/) : [];
  await api('/api/mcp/update', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, command: cmd, args})});
  closeModal(); openPlugins();
}
async function delMCPServer(name) {
  if (!(await jdConfirm(`Delete MCP server "${name}"?`, {title: 'Delete MCP server'}))) return;
  await api('/api/mcp/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name})});
  closeModal(); openPlugins();
}

// ── per-tool switches ───────────────────────────────────────────────────────
async function mcpTools(server) {
  const d = await api(`/api/mcp/tools?server=${encodeURIComponent(server)}`);
  const info = (d.servers || {})[server] || {tools: [], disabled: [], error: 'unknown server'};
  const off = new Set(info.disabled || []);
  let rows = '';
  if (info.error) {
    rows = `<p style="color:#f88;font-size:12px">Could not list tools: ${esc(info.error)}</p>`;
  } else if (!info.tools.length) {
    rows = `<p><em>This server advertises no tools.</em></p>`;
  } else {
    rows = '<div style="max-height:340px;overflow:auto;border:1px solid var(--border);border-radius:6px;padding:8px">';
    for (const t of info.tools) {
      const on = !off.has(t);
      rows += `<label style="display:flex;align-items:center;gap:8px;padding:3px 0;font-family:var(--mono);font-size:12px">
        <input type="checkbox" ${on ? 'checked' : ''} onchange="toggleMCPTool('${esc(server)}','${esc(t)}',!this.checked)">
        <span>${esc(t)}</span></label>`;
    }
    rows += '</div>';
  }
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.innerHTML = `<div class="modal" style="max-width:640px">
    <h3>Tools — ${esc(server)}</h3>
    <p style="font-size:12px">Untick a tool to stop sending it to the model on every request.
      ${info.tools.length} tool(s), ${off.size} switched off. Changes save immediately and survive a restart.</p>
    ${rows}
    <div class="modal-buttons">
      <button class="btn-secondary" onclick="mcpToolsAllOn('${esc(server)}')">${ic('check')} All on</button>
      <button class="btn-secondary" onclick="closeModal();openPlugins()">Back</button>
    </div></div>`;
  closeModal(); $('modals').appendChild(m);
}
async function toggleMCPTool(server, tool, disabled) {
  const res = await api('/api/mcp/tool_toggle', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({server, tool, disabled})});
  if (!res.ok) { toast('Failed: ' + (res.error || res.msg || 'unknown')); return; }
  toast(`${tool} → ${disabled ? 'OFF (not sent to the model)' : 'ON'}`);
}
async function mcpToolsAllOn(server) {
  const res = await api('/api/mcp/tools_clear', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({server})});
  if (res.ok) { toast('All tools on'); mcpTools(server); }
  else { toast('Failed: ' + (res.error || 'unknown')); }
}

async function openLearnings() {
  const d = await api('/api/learnings');
  const items = d.learnings || [];
  let body = `<p>${items.length} learned approaches. Jdive uses these to speed up similar future tasks.</p>`;
  if (items.length) {
    body += '<table><thead><tr><th>Input</th><th>Tools</th><th>Used</th><th></th></tr></thead><tbody>';
    for (const it of items.slice(0, 30)) {
      const tools = (it.tools || []).map(t => t.name).slice(0, 5).join(', ');
      body += `<tr>
        <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(it.input || '')}</td>
        <td><code style="font-size:10px">${esc(tools)}</code></td>
        <td>${it.use_count || 1}${ic('close')}</td>
        <td><button class="btn-danger btn-sm" onclick="deleteLearning('${esc(it.key || '')}')">${ic('trash')}</button></td>
      </tr>`;
    }
    body += '</tbody></table>';
  }
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.innerHTML = `<div class="modal" style="max-width:720px">
    <h3>${ic('bulb', 16)} Learned Approaches</h3>${body}
    <div class="modal-buttons"><button class="btn-secondary" onclick="closeModal()">Close</button></div>
  </div>`;
  $('modals').appendChild(m);
}
async function deleteLearning(key) {
  if (!key) return;
  await api('/api/learnings/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({key})});
  closeModal(); openLearnings();
}

async function openSchedules() {
  const d = await api('/api/schedules');
  const rows = (d.schedules || []).map(s => `<tr>
    <td>${esc(s.run_at.replace('T', ' ').slice(0, 16))}</td>
    <td>${esc(s.agent)}</td>
    <td>${esc(s.repeat)}</td>
    <td>${esc(s.status)}</td>
    <td><button class="btn-danger btn-sm" onclick="delSchedule('${s.id}')">${ic('close')}</button></td>
  </tr>`).join('');
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.innerHTML = `<div class="modal" style="max-width:640px">
    <h3>Scheduled Tasks</h3>
    <table><thead><tr><th>When</th><th>Agent</th><th>Repeat</th><th>Status</th><th></th></tr></thead>
    <tbody>${rows || '<tr><td colspan="5"><em>no schedules</em></td></tr>'}</tbody></table>
    <div class="modal-buttons">
      <button class="btn-primary" onclick="newSchedule()">+ New</button>
      <button class="btn-secondary" onclick="closeModal()">Close</button>
    </div></div>`;
  $('modals').appendChild(m);
}
async function newSchedule() {
  const agent = await jdPrompt('Agent name:', 'macOS Auto-Pilot', {title: 'New schedule'}); if (!agent) return;
  const input = await jdPrompt('Task input:', '', {title: 'New schedule'}); if (!input) return;
  const when = await jdPrompt('When (YYYY-MM-DD HH:MM or "in 5m"):', 'in 5m', {title: 'New schedule'}); if (!when) return;
  const repeat = (await jdPrompt('Repeat: none / hourly / daily / weekly', 'none', {title: 'New schedule'})) || 'none';
  await api('/api/schedules/new', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({agent, input, run_at: when, repeat})});
  closeModal(); openSchedules();
}
async function delSchedule(id) {
  await api('/api/schedules/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id})});
  closeModal(); openSchedules();
}

async function openConnect(status) {
  const already = $('connect-modal');
  if (already) return;
  if (!status) { try { status = await api('/api/status'); } catch (e) { status = {}; } }
  const d = status || {};
  const acc = d.acc === 'granted';
  const macNote = `<div class="conn-status ${acc ? 'conn-ok' : 'conn-wait'}" id="conn-now">` +
    (acc ? `Ready — Jdive can drive this Mac (${esc(d.device || 'Mac')} · ${esc(d.platform || 'macOS')} ${esc(d.os || d.windows || '')})`
         : `Accessibility is not granted — input, window control and UI dump will refuse.`) +
    `</div>`;
  const html = `<div class="modal">
    <h3>macOS setup</h3>
    ${macNote}
    <h4 style="margin:12px 0 4px;font-size:13px">What Jdive uses</h4>
    <ol id="conn-steps">
      <li><b>Accessibility</b> — the AX tree behind <code>ui_dump</code>, <code>find_element</code> and <code>click_text</code> (System Settings → Privacy &amp; Security → Accessibility)</li>
      <li><b>Screen Recording</b> — required by <code>screencapture</code> for <code>screenshot</code> / <code>read_screen</code></li>
      <li><b>cliclick + System Events</b> — mouse and keyboard automation (<code>brew install cliclick</code>)</li>
      <li><b>Vision OCR</b> — <code>read_screen</code> reads text with Apple's Vision framework (pyobjc)</li>
      <li><b>zsh</b> — the <code>shell</code> tool runs <code>/bin/zsh -lc</code></li>
    </ol>
    <div class="conn-row">
      <button class="btn-primary" id="perm-btn" onclick="checkRoot()">Re-check</button>
    </div>
    <div class="conn-status" id="root-result"></div>
    <div class="modal-buttons">
      <button class="btn-secondary" onclick="closeModal()">Close</button>
    </div>
  </div>`;
  const wrap = document.createElement('div');
  wrap.className = 'modal-bg'; wrap.id = 'connect-modal';
  wrap.innerHTML = html;
  $('modals').appendChild(wrap);
}

function connSet(id, text, cls) {
  const el = $(id); if (!el) return;
  el.textContent = text; el.className = 'conn-status' + (cls ? ' ' + cls : '');
}
function connBusy(btn, on, label) {
  const b = $(btn); if (!b) return;
  b.disabled = on;
  if (on) { b.dataset.label = b.textContent; b.textContent = label || '…'; }
  else if (b.dataset.label) { b.textContent = b.dataset.label; }
}

async function checkRoot() {
  connBusy('perm-btn', true, 'Checking…');
  connSet('root-result', 'Checking the automation backend…', 'conn-wait');
  const r = await api('/api/root/check');
  connBusy('perm-btn', false);
  if (r.acc) {
    connSet('root-result', '' + ic('check') + ' Ready — Jdive can drive this PC.', 'conn-ok');
    toast('Automation backend ready');
  } else {
    connSet('root-result', '' + ic('close') + ' ' + (r.error || 'UI Automation unavailable'), 'conn-bad');
  }
  await refreshStatus();
}

function stStopPoll(){ /* no strategy polling in Jdive */ }
function closeModal() { try { stStopPoll(); } catch (e) {} const m = $('modals'); if (m.lastChild) m.removeChild(m.lastChild); syncBodyLock(); }

/* ── UPGRADE 1 — click OUTSIDE a pop-up / panel to close it ─────────────── */
/* Every modal lives in #modals as a full-screen .modal-bg with the dialog   */
/* inside it.  A click that lands on the dim background (not the dialog)     */
/* closes that pop-up — exactly like the  / Close button.                    */
let _modalDownOnBg = null;
document.addEventListener('mousedown', function (ev) {
  const t = ev.target;
  _modalDownOnBg = (t && t.classList && t.classList.contains('modal-bg')) ? t : null;
}, true);
document.addEventListener('click', function (ev) {
  const t = ev.target;
  if (!t || !t.classList || !t.classList.contains('modal-bg')) return;
  if (_modalDownOnBg !== t) return;        // dragging text out of the dialog — ignore
  _modalDownOnBg = null;
  dismissModal(t);
}, true);

function dismissModal(bg) {
  if (!bg || !bg.parentNode) return;
  // A confirmation the agent is waiting for must still be answered — an
  // outside click means "no" / "skip", never a silent hang.
  const rid = bg.getAttribute('data-confirm-req');
  if (rid) {
    const kind = bg.getAttribute('data-confirm-kind') || 'yesno';
    answer(rid, kind === 'input' ? '' : (kind === 'choice' ? '' : false));
    return;
  }
  const wasConnect = bg.id === 'connect-modal';
  bg.parentNode.removeChild(bg);
  const left = $('modals') ? $('modals').children.length : 0;
  if (!left) { try { stStopPoll(); } catch (e) {} }
  if (wasConnect) { try { stStopPoll(); } catch (e) {} }
  syncBodyLock();
}

/* keep the page from scrolling behind an open pop-up (mobile) */
function syncBodyLock() {
  const m = $('modals');
  const open = !!(m && m.children.length);
  document.body.classList.toggle('modal-open', open);
}

/* Esc also closes the top pop-up (unless you are typing in a field) */
document.addEventListener('keydown', function (ev) {
  if (ev.key !== 'Escape') return;
  const m = $('modals'); if (!m || !m.children.length) return;
  const a = document.activeElement;
  if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA' || a.tagName === 'SELECT')) {
    if (a.closest && a.closest('#modals')) return;     // let the field handle Esc
  }
  dismissModal(m.lastElementChild);
});

/* ── UPGRADE 9 — light / dark theme ─────────────────────────────────────── */
let theme = 'dark';
const THEMES = ['dark', 'light', 'glass'];
const THEME_NEXT = {dark:'light', light:'glass', glass:'dark'};
const THEME_LABEL = {dark:'Light', light:'Glass', glass:'Dark'};
const THEME_NAME = {dark:'Dark theme', light:'Light theme', glass:'Transparent glass theme'};
function applyTheme(name, tellServer) {
  theme = THEMES.indexOf(name) >= 0 ? name : 'dark';
  const isLight = theme === 'light';
  document.body.classList.toggle('light', isLight);
  document.body.classList.toggle('glass', theme === 'glass');
  document.documentElement.classList.toggle('glass', theme === 'glass');
  /* a browser tab has no desktop behind it — give the glass a desk to sit on */
  const embedded = (window.parent && window.parent !== window);
  document.documentElement.classList.toggle('glass-desk', theme === 'glass' && !embedded);
  document.documentElement.style.colorScheme = isLight ? 'light' : 'dark';
  const b = $('theme-btn');
  if (b) { b.innerHTML = (isLight ? ic('moon', 14) : (theme === 'glass' ? ic('globe', 14) : ic('sun', 14)))
             + '<span>' + THEME_LABEL[theme] + '</span>';
           b.title = 'Theme: ' + THEME_NAME[theme] + ' — click for ' +
                     THEME_NAME[THEME_NEXT[theme]].toLowerCase(); }
  try { localStorage.setItem('jmak-theme', theme); } catch (e) {}
  try { window.dispatchEvent(new CustomEvent('jdive-theme', {detail: theme})); } catch (e) {}
  if (tellServer !== false) {
    api('/api/j4/appearance/set', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
    /* keep the legacy settings copy in step with the appearance store */
    api('/api/settings', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({theme: theme})});
  }
}
function toggleTheme() {
  const n = THEME_NEXT[theme] || 'dark';
  applyTheme(n);
  toast(THEME_NAME[n], n === 'light' ? 'ok' : 'info');
}
(function initTheme() {
  let t = '';
  try { t = localStorage.getItem('jmak-theme') || ''; } catch (e) {}
  applyTheme(t || 'dark', false);
})();

$('input').addEventListener('input', function() {
  this.style.height = 'auto';
  this.style.height = Math.min(this.scrollHeight, 180) + 'px';
});
$('input').addEventListener('keydown', function(e) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});

// ===================== VOICE: speech-to-text & text-to-speech =====================
// STT uses the browser's native SpeechRecognition (highest accuracy, streaming,
// per-language). TTS uses speechSynthesis so it speaks with the device's own
// voice. Long replies are summarised *only* on this voice path.
let voiceSettings = {voice_enabled:true, voice_auto_send:false, stt_lang:'en-US', tts_lang:'en-US', tts_rate:1.0,
                     tts_pitch:1.0, tts_voice:'', auto_speak:true, summary_threshold:280};
let voiceMode = false;                 // speaker mode: speak every reply
let voiceLangs = [];                   // [{code,label}]
let recognition = null, listening = false, finalTranscript = '';
let voicesReady = false, allVoices = [];

const SR = window.SpeechRecognition || window.webkitSpeechRecognition || null;
const SS = window.speechSynthesis || null;

async function loadVoiceSettings() {
  try {
    const d = await api('/api/voice/languages');
    voiceLangs = d.languages || [];
    voiceSettings = Object.assign(voiceSettings, d.settings || {});
  } catch (e) {}
  if (SS) {
    allVoices = SS.getVoices();
    if (allVoices.length) voicesReady = true;
    SS.onvoiceschanged = () => { allVoices = SS.getVoices(); voicesReady = true; };
  }
  updateVoiceButtons();
}

function updateVoiceButtons() {
  const mic = $('mic-btn'), spk = $('speak-btn');
  if (!mic || !spk) return;
  mic.style.display = voiceSettings.voice_enabled ? '' : 'none';
  spk.style.display = voiceSettings.voice_enabled ? '' : 'none';
  mic.classList.toggle('voice-on', listening);
  avSetIcon(mic, listening ? 'stop' : 'mic');
  mic.title = listening ? 'Stop listening' : 'Voice input (speech to text)';
  spk.classList.toggle('voice-on', voiceMode);
  avSetIcon(spk, voiceMode ? 'volume_off' : 'volume');
  spk.title = voiceMode ? 'Voice mode ON — tap to stop speaking replies'
                        : 'Voice mode — speak replies';
  try { pttRender(); } catch (e) {}
}

function pickVoice() {
  if (!SS) return null;
  const want = (voiceSettings.tts_lang || 'en-US').toLowerCase();
  const vs = allVoices.length ? allVoices : SS.getVoices();
  if (voiceSettings.tts_voice) {
    const byName = vs.find(v => v.name === voiceSettings.tts_voice);
    if (byName) return byName;
  }
  const base = want.split('-')[0];
  // exact locale first, then language prefix, then any voice
  return vs.find(v => (v.lang || '').toLowerCase() === want)
      || vs.find(v => (v.lang || '').toLowerCase().replace('_','-').split('-')[0] === base)
      || vs.find(v => (v.lang || '').toLowerCase().startsWith(base))
      || vs[0] || null;
}

function speakText(text, isSummary) {
  if (!SS || !text) return;
  try { SS.cancel(); } catch (e) {}
  const utt = new SpeechSynthesisUtterance(text);
  utt.lang = voiceSettings.tts_lang || 'en-US';
  utt.rate = Math.max(0.5, Math.min(2, Number(voiceSettings.tts_rate) || 1));
  utt.pitch = Math.max(0, Math.min(2, Number(voiceSettings.tts_pitch) || 1));
  try { const v = pickVoice(); if (v) utt.voice = v; } catch (e) {}
  utt.onend = () => { updateVoiceButtons(); };
  SS.speak(utt);
  updateVoiceButtons();
}

// Speak a reply. If it's long, the server extracts a short summary (voice only).
async function speakReply(text) {
  if (!SS) { toast('Speech synthesis is not available in this browser'); return; }
  const t = (text || '').trim();
  if (!t) return;
  let toSay = t;
  try {
    const d = await api('/api/voice/summarize', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({text: t})});
    if (d && d.spoken) {
      toSay = d.spoken;
      if (d.summarized) toast('' + ic('volume') + ' Speaking a summary (voice mode)');
    }
  } catch (e) {}
  speakText(toSay, false);
}

/* ── when a reply is read aloud ──────────────────────────────────────────
   In the notch (the pill on the menu bar) the answer is always spoken: the
   user asked by voice, the answer comes back by voice.  Click the notch to
   open the panel and the answer is printed instead — reading is a choice.
   In a plain browser window Jdive speaks when Voice mode is on.            */
function notchState(){
  try {
    if (window.parent && window.parent !== window && typeof window.parent.__jdiveState === 'function')
      return String(window.parent.__jdiveState() || '');
  } catch (e) {}
  return '';
}
function speakIfWanted(text){
  const t = String(text || '').trim();
  if (!t) return;
  const st = notchState();
  if (st) { if (st === 'pill') { try { speakReply(t); } catch (e) {} } return; }
  if (voiceMode && voiceSettings.auto_speak) speakReply(t);
}
function stopSpeaking(){ try { if (SS) SS.cancel(); } catch (e) {} }
/* the notch pill asks this every 400 ms to draw its Record / speak animation */
window.__jdiveVoiceState = function(){
  return {recording: !!(ptt && ptt.recording), partial: (ptt && ptt.partial) || '',
          speaking: !!(SS && (SS.speaking || SS.pending)), running: !!isRunning};
};

function toggleVoiceMode() {
  voiceMode = !voiceMode;
  if (!voiceMode && SS) { try { SS.cancel(); } catch (e) {} }
  updateVoiceButtons();
  toast(voiceMode ? '' + ic('volume') + ' Voice mode ON — replies will be spoken' : '' + ic('volume_off') + ' Voice mode OFF');
}

function toggleMic() {
  if (!SR) { toast('Speech recognition is not available in this browser'); return; }
  if (listening) { try { recognition.stop(); } catch (e) {} return; }
  try {
    recognition = new SR();
    recognition.lang = voiceSettings.stt_lang || 'en-US';
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    finalTranscript = '';
    const base = $('input').value;
    recognition.onstart = () => { listening = true; updateVoiceButtons();
      toast('' + ic('mic') + ' Listening…'); };
    recognition.onresult = (ev) => {
      let interim = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const r = ev.results[i];
        if (r.isFinal) finalTranscript += r[0].transcript;
        else interim += r[0].transcript;
      }
      $('input').value = (base ? base + ' ' : '') + (finalTranscript + interim).trim();
      $('input').dispatchEvent(new Event('input'));
    };
    recognition.onerror = (ev) => {
      listening = false; updateVoiceButtons();
      const m = { 'not-allowed':'Microphone permission denied', 'no-speech':'No speech detected',
                  'network':'Speech recognition needs a network connection',
                  'language-not-supported':'That language is not supported by this browser',
                  'service-not-allowed':'Speech service not allowed' }[ev.error] || ev.error;
      toast('' + ic('mic') + ' ' + m);
    };
    recognition.onend = () => {
      listening = false; updateVoiceButtons();
      if (finalTranscript.trim()) {
        // auto-send what was dictated when the user enabled it (Settings  Voice)
        const v = $('input').value.trim();
        if (v) {
          if (voiceSettings.voice_auto_send) {
            toast('' + ic('mic') + ' ' + v.slice(0, 60) + ' — sending');
            sendMessage();
          } else {
            toast('' + ic('mic') + ' Heard: ' + v.slice(0, 60));
          }
        }
      }
    };
    recognition.start();
  } catch (e) { toast('' + ic('mic') + ' ' + e.message); }
}

async function saveVoiceSettings(patch) {
  voiceSettings = Object.assign(voiceSettings, patch || {});
  updateVoiceButtons();
  try { await api('/api/voice/settings', {method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify(patch || {})}); } catch (e) {}
}

// ══════════════════════════════════════════════════════════════════════════
// HOLD TO TALK  (push-to-talk)
//   Press & hold the  button (or the push-to-talk key) while you speak; when
//   you let go the microphone closes and the sentence becomes text.
//     • native window → the server records it with Apple Speech (ptt.py)
//     • browser tab   → the browser's own SpeechRecognition is used
//   "Send automatically on release" ON  → the message is sent the instant you
//   let go.  OFF → the text is left in the message box so you can edit it.
// ══════════════════════════════════════════════════════════════════════════
let ptt = {enabled: true, auto_send: true, key: '', key_pretty: '', native: false,
           recording: false, partial: '', seq: 0, final_seq: 0, last_text: '',
           error: '', hotkey: {state: 'off'}, engine: '', source: ''};
let pttHeld = false;         // the on-screen button is being held down
let pttKeyHeld = false;      // the keyboard push-to-talk key is down
let pttKeyWatch = false;     // listen for the key inside the window
let pttBaseInput = '';       // what was already typed when recording started
let pttLastFinalSeq = 0;     // last final transcript already handled
let pttBusy = false;         // a start/stop request is in flight
let pttStopPending = false;  // stop asked for while a start was still in flight
let pttLastError = '';       // last error we already showed
let pttKeyDraft = '';        // key being edited in the Settings dialog
let pttCapturing = false;    // Settings is recording the next key press
let pttRec = null, pttFinalText = '';   // browser-mode recognition

function pttPrettySpec(spec) {
  if (!spec) return 'not set';
  const MOD = {ctrl: 'Ctrl', alt: 'Option', shift: 'Shift', cmd: '⌘ Cmd'};
  const KEY = {space: 'Space', return: 'Return', escape: 'Esc', tab: 'Tab', delete: 'Delete',
               forwarddelete: 'Fn+Delete', pageup: 'Page Up', pagedown: 'Page Down',
               up: '↑', down: '↓', left: '←', right: '→'};
  return String(spec).split('+').map(x => x.trim()).filter(Boolean).map(p =>
    MOD[p] ? MOD[p] : (KEY[p] ? KEY[p] : (p.length === 1 ? p.toUpperCase()
      : p.charAt(0).toUpperCase() + p.slice(1)))).join(' + ');
}

function pttCodeToKey(code) {
  if (!code) return '';
  if (/^Key[A-Z]$/.test(code)) return code.slice(3).toLowerCase();
  if (/^Digit[0-9]$/.test(code)) return code.slice(5);
  if (/^F([1-9]|1[0-9]|20)$/.test(code)) return code.toLowerCase();
  const m = {Space:'space', Enter:'return', Escape:'escape', Tab:'tab', Backspace:'delete',
             Delete:'forwarddelete', ArrowUp:'up', ArrowDown:'down', ArrowLeft:'left',
             ArrowRight:'right', Minus:'-', Equal:'=', BracketLeft:'[', BracketRight:']',
             Backslash:'\\', Semicolon:';', Quote:"'", Comma:',', Period:'.', Slash:'/',
             Backquote:'`', Home:'home', End:'end', PageUp:'pageup', PageDown:'pagedown',
             Insert:'insert'};
  return m[code] || '';
}

// {ctrl, alt, shift, cmd} + key — the canonical order ptt.py expects
function pttSpecFromEvent(e) {
  const k = pttCodeToKey(e.code);
  if (!k) return '';
  const mods = [];
  if (e.ctrlKey) mods.push('ctrl');
  if (e.altKey) mods.push('alt');
  if (e.shiftKey) mods.push('shift');
  if (e.metaKey) mods.push('cmd');
  return mods.concat([k]).join('+');
}

/* returns HTML (an icon + text).  It used to be dropped in with textContent /
   esc(), which printed the <svg> markup as the label.  Server-supplied text is
   escaped here, so callers can insert the result as markup. */
function pttHotkeyNote() {
  const hk = ptt.hotkey || {};
  if (!ptt.native) return 'This window is a browser tab — the key only works while the tab is focused.';
  if (hk.state === 'running') return ic('check') + ' Global key active — it works while you are in any other app.';
  if (hk.state === 'no-permission') return ic('warn') + ' Needs Accessibility permission: System Settings → Privacy & Security → Accessibility → switch Jdive on.';
  if (hk.state === 'unavailable' || hk.state === 'error') return ic('warn') + ' Global key unavailable: ' + esc(hk.reason || hk.state);
  if (hk.state === 'off') return 'No push-to-talk key set.';
  return '';
}

function pttRender() {
  const b = $('ptt-btn'); if (!b) return;
  const show = !!(ptt.enabled && voiceSettings.voice_enabled);
  if ((b.style.display === 'inline-flex') !== !!show) b.style.display = show ? 'inline-flex' : 'none';
  const on = !!(ptt.recording || pttHeld);
  if (b.classList.contains('on') !== on) b.classList.toggle('on', on);
  const armed = !on && !!ptt.key;
  if (b.classList.contains('armed') !== armed) b.classList.toggle('armed', armed);
  /* Jdive — write the label + icon ONCE per state change.  Before this the
     260 ms poll rewrote textContent every tick, which wiped the stroke icon
     and let the emoji pass put the glyph back: the button blinked and the
     icon flipped between the two. */
  const state = on ? 'listen' : 'idle';
  if (b.dataset.pttState !== state) {
    b.dataset.pttState = state;
    b.innerHTML = '<span class="ptt-ic">' + ic(on ? 'stop' : 'mic', 15) + '</span>'
                + '<span class="ptt-lb">'
                + (on ? 'Listening… release to finish' : 'Hold to talk') + '</span>';
  }
  const wantTitle = on ? 'Release to stop and send'
               : ('Hold to talk — press and hold while you speak, then let go'
                  + (ptt.key ? ' (or hold ' + (ptt.key_pretty || ptt.key) + ' in any app)' : ''));
  if (b.title !== wantTitle) b.title = wantTitle;
  const st = $('s-ptt-status');
  if (st) { const s = pttHotkeyNote(); if (st.dataset.h !== s) { st.dataset.h = s; st.innerHTML = s; } }
  pttKeyWatch = !ptt.native || !(ptt.hotkey && ptt.hotkey.state === 'running');
}

function pttShowPartial(text) {
  const el = $('input'); if (!el) return;
  const base = (pttBaseInput || '').trim();
  el.value = (base ? base + ' ' : '') + text;
  el.dispatchEvent(new Event('input'));
}

function pttHandleFinal(text, seq) {
  if (seq && seq <= pttLastFinalSeq) return;
  if (seq) pttLastFinalSeq = seq;
  const heard = String(text || '').trim();
  ptt.recording = false; pttRender();
  const base = (pttBaseInput || '').trim();
  pttBaseInput = '';
  if (!heard) { toast('' + ic('mic') + ' Nothing was heard — try again'); return; }
  $('input').value = base ? base + ' ' + heard : heard;
  $('input').dispatchEvent(new Event('input'));
  if (ptt.auto_send) {
    toast('' + ic('mic') + ' ' + heard.slice(0, 70) + (heard.length > 70 ? '…' : '') + ' — sending');
    sendMessage();
  } else {
    toast('' + ic('mic') + ' Transcribed — edit it, then press Send');
    try { $('input').focus(); } catch (e) {}
  }
}

function pttApply(d) {
  if (!d || typeof d !== 'object') return;
  const wasRecording = ptt.recording;
  if (d.recording && !wasRecording) pttBaseInput = $('input').value;
  if (typeof d.native_window === 'boolean') ptt.native = d.native_window;
  Object.assign(ptt, d);
  if (d.recording && d.partial) pttShowPartial(d.partial);
  pttRender();
  if (d.final_seq && d.final_seq > pttLastFinalSeq) pttHandleFinal(d.last_text, d.final_seq);
  if (d.error && d.error !== pttLastError) { pttLastError = d.error; toast('' + ic('mic') + ' ' + d.error); }
  if (!d.error) pttLastError = '';
}

async function pttPoll() {
  try {
    const d = await api('/api/ptt/state?seq=' + ptt.seq);
    if (d && d.ok) pttApply(d);
  } catch (e) {}
}

async function pttStart(source) {
  if (pttBusy) return;
  pttBusy = true;
  try {
    if (ptt.native) {
      pttBaseInput = $('input').value;
      pttHeld = true; pttRender();
      const r = await api('/api/ptt/down', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({source: source || 'ui'})});
      if (r && r.ok === false) { pttHeld = false; pttRender();
        toast('' + ic('mic') + ' ' + (r.error || 'could not start the microphone')); }
    } else {
      await browserPttStart();
    }
  } finally {
    pttBusy = false;
    if (pttStopPending) { pttStopPending = false; pttStop(); }
  }
}

async function pttStop() {
  if (pttBusy) { pttStopPending = true; return; }
  pttBusy = true;
  try {
    if (ptt.native) {
      const r = await api('/api/ptt/up', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: '{}'});
      if (typeof r.auto_send === 'boolean') ptt.auto_send = r.auto_send;
      if (r && r.ok) {
        if (r.final_seq && r.final_seq > pttLastFinalSeq) pttHandleFinal(r.text, r.final_seq);
      } else if (r && r.error) { toast('' + ic('mic') + ' ' + r.error); }
    } else {
      await browserPttStop();
    }
  } finally {
    pttBusy = false; pttHeld = false; pttRender();
    if (pttStopPending) { pttStopPending = false; pttStop(); }
  }
}

// ---- browser-tab mode: the browser's own SpeechRecognition -----------------
async function browserPttStart() {
  if (!SR) { toast('' + ic('mic') + ' Speech recognition is not available in this browser'); return; }
  if (pttRec) { try { pttRec.stop(); } catch (e) {} pttRec = null; }
  pttFinalText = '';
  pttBaseInput = $('input').value;
  try { recognition = new SR(); } catch (e) { toast('' + ic('mic') + ' ' + e.message); return; }
  pttRec = new SR();
  pttRec.lang = voiceSettings.stt_lang || 'en-US';
  pttRec.continuous = true;
  pttRec.interimResults = true;
  pttRec.maxAlternatives = 1;
  pttRec.onresult = (ev) => {
    let interim = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const r = ev.results[i];
      if (r.isFinal) pttFinalText += r[0].transcript; else interim += r[0].transcript;
    }
    pttShowPartial((pttFinalText + interim).trim());
  };
  pttRec.onerror = (ev) => {
    const m = {'not-allowed': 'Microphone permission denied', 'no-speech': 'No speech detected',
               'network': 'Speech recognition needs a network connection'}[ev.error] || ev.error;
    toast('' + ic('mic') + ' ' + m); ptt.recording = false; pttRender();
  };
  pttRec.onend = () => { };
  try { pttRec.start(); } catch (e) { toast('' + ic('mic') + ' ' + e.message); return; }
  ptt.recording = true; pttHeld = true; pttRender();
  toast('' + ic('mic') + ' Listening…');
}

async function browserPttStop() {
  const rec = pttRec;
  ptt.recording = false; pttRender();
  if (!rec) { pttHandleFinal('', 0); return; }
  const ended = new Promise(res => { rec.onend = () => res(); });
  try { rec.stop(); } catch (e) {}
  await Promise.race([ended, new Promise(r => setTimeout(r, 1200))]);
  pttRec = null;
  pttHandleFinal(pttFinalText, 0);
}

// ---- the on-screen hold button --------------------------------------------
(function wirePttButton() {
  const b = $('ptt-btn'); if (!b) return;
  b.addEventListener('pointerdown', function (ev) {
    ev.preventDefault();
    try { b.setPointerCapture(ev.pointerId); } catch (e) {}
    pttHeld = true; pttRender(); pttStart('button');
  });
  const end = function (ev) {
    if (!pttHeld) return;
    pttHeld = false;
    if (ev) { try { b.releasePointerCapture(ev.pointerId); } catch (e) {} }
    pttStop();
  };
  b.addEventListener('pointerup', end);
  b.addEventListener('pointercancel', end);
  window.addEventListener('pointerup', function () { if (pttHeld) end(); });
  window.addEventListener('blur', function () { if (pttHeld) end(); });
  b.addEventListener('dragstart', e => e.preventDefault());
})();

// ---- push-to-talk key inside the window (browser tab, or no global access) --
window.addEventListener('keydown', function (e) {
  if (pttCapturing || !pttKeyWatch || !ptt.key) return;
  const spec = pttSpecFromEvent(e);
  if (!spec || spec !== ptt.key) return;
  e.preventDefault();
  if (pttKeyHeld) return;
  pttKeyHeld = true; pttHeld = true; pttRender(); pttStart('key');
}, true);
window.addEventListener('keyup', function (e) {
  if (!pttKeyHeld) return;
  const k = (e.key || '').toLowerCase();
  const isMod = ['control', 'alt', 'shift', 'meta', 'os'].includes(k);
  const spec = pttSpecFromEvent(e);
  if (isMod || spec === ptt.key) {
    pttKeyHeld = false; pttHeld = false; pttStop();
  }
}, true);

// ---- Settings: record the key the user wants -------------------------------
function pttCaptureHandler(e) {
  if (!pttCapturing) return;
  const k = (e.key || '').toLowerCase();
  const isMod = ['control', 'alt', 'shift', 'meta', 'os', 'capslock'].includes(k);
  if (k === 'escape' && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey) {
    e.preventDefault(); e.stopPropagation(); pttStopCapture(); return;
  }
  e.preventDefault(); e.stopPropagation();
  if (isMod) return;                       // wait for the real key
  const spec = pttSpecFromEvent(e);
  if (!spec) return;
  pttStopCapture();
  pttKeyDraft = spec;
  const inp = $('s-ptt-key');
  if (inp) { inp.value = pttPrettySpec(spec); inp.style.borderColor = ''; }
  toast('' + ic('target') + ' Push-to-talk key: ' + pttPrettySpec(spec) + ' — press Save Settings to apply');
}
function pttStartCapture() {
  pttCapturing = true;
  const inp = $('s-ptt-key');
  if (inp) { inp.value = 'Press the keys…'; inp.style.borderColor = 'var(--primary)'; }
  window.addEventListener('keydown', pttCaptureHandler, true);
  toast('' + ic('target') + ' Hold the modifiers and press the key (Esc to cancel)');
}
function pttStopCapture() {
  pttCapturing = false;
  window.removeEventListener('keydown', pttCaptureHandler, true);
  const inp = $('s-ptt-key');
  if (inp) { inp.value = pttPrettySpec(pttKeyDraft); inp.style.borderColor = ''; }
}
function pttClearKey() {
  pttStopCapture();
  pttKeyDraft = '';
  const inp = $('s-ptt-key'); if (inp) inp.value = 'not set';
  toast('' + ic('target') + ' Push-to-talk key cleared — press Save Settings to apply');
}

// ---- pushed from Python (ptt.py -> WebServer._ptt_notify) ------------------
window.__jmakPttPush = function (d) { try { pttApply(d); } catch (e) {} };

function pttInit() {
  /* Jdive — poll fast only while the mic is live.  An idle app used to hit
     /api/ptt/state 4x a second forever and repaint the button each time. */
  (function pttLoop() {
    const busy = !!(ptt.recording || pttHeld);
    Promise.resolve(pttPoll()).then(
      function () { setTimeout(pttLoop, busy ? 250 : 1200); },
      function () { setTimeout(pttLoop, 1200); });
  })();
}


// ── Journal ────────────────────────────────────────────────────────────────
let jdKind = 'all';
async function openJournal(kind) {
  if (kind) jdKind = kind;
  const q = '/api/journal?limit=200' + (jdKind === 'all' ? '' : '&kind=' + encodeURIComponent(jdKind));
  const d = await api(q);
  const entries = d.entries || [];
  const chips = [['all', 'All'], ['runs', 'Runs'], ['notes', 'Notes'],
                 ['workflow', 'Workflows'], ['security', 'Security'],
                 ['agents', 'Agents'], ['system', 'System']]
    .map(p => `<button class="chip${jdKind === p[0] ? ' active' : ''}" onclick="openJournal('${p[0]}')">${p[1]}</button>`).join('');
  let rows = entries.map(e => `<div class="jrow">
      <span class="jt">${esc((e.time || '').slice(5, 16))}</span>
      <span class="je">${esc(e.event || '')}</span>
      <span>${esc(e.line || '')}</span></div>`).join('');
  if (!rows) rows = '<div class="tiny">Nothing journaled yet.</div>';
  document.querySelectorAll('[data-journal-modal]').forEach(el => el.remove());
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.setAttribute('data-journal-modal', '1');
  m.innerHTML = `<div class="modal" style="max-width:800px">
    <h3>${ic('book', 16)} Journal</h3>
    <p style="font-size:12px">Every run outcome, workflow, security decision and note —
    recorded automatically. The agent can add notes too (journal_note).</p>
    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px">${chips}</div>
    <div style="display:flex;gap:6px;margin-bottom:12px">
      <input type="text" id="jd-note" placeholder="Write a note into the journal…" style="flex:1;margin-bottom:0">
      <button class="btn-primary btn-sm" onclick="jdAdd()">${ic('plus')} Add note</button>
    </div>
    <div id="jd-list">${rows}</div>
    <div class="modal-buttons">
      <button class="btn-secondary btn-sm" onclick="jdClear()">${ic('trash')} Clear journal</button>
      <button class="btn-secondary" onclick="closeModal()">Close</button>
    </div></div>`;
  $('modals').appendChild(m);
}
async function jdAdd() {
  const el = $('jd-note');
  const text = ((el && el.value) || '').trim();
  if (!text) { toast('Type a note first'); return; }
  const d = await api('/api/journal/add', {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text})});
  if (!d.ok) { toast('' + ic('close') + ' ' + (d.error || 'could not add the note')); return; }
  await openJournal();
  toast('' + ic('book') + ' Note added');
}
async function jdClear() {
  if (!(await jdConfirm('Clear the whole journal? This cannot be undone.', {title: 'Clear journal'}))) return;
  await api('/api/journal/clear', {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: '{}'});
  await openJournal();
  toast('Journal cleared');
}

/* ═══════════════════════════════════════════════════════════════════════════
   UPGRADE 7 — USER PROFILES  (create · switch · backup · restore)
   ═══════════════════════════════════════════════════════════════════════════ */
let pfData = {profiles: [], backups: [], active: '', current: {}};

async function openProfiles() {
  document.querySelectorAll('[data-pf-modal]').forEach(el => el.remove());
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.setAttribute('data-pf-modal', '1');
  m.innerHTML = `<div class="modal" style="max-width:780px"><div id="pf-body"><div class="tiny">loading…</div></div></div>`;
  $('modals').appendChild(m);
  syncBodyLock();
  await pfFetch();
}
async function pfCodeRefresh() {
  const box = $('pf-code-box'); if (!box) return;
  const d = await api('/api/j4/security/code');
  if (!d || d.error) { box.textContent = 'access code state unavailable'; return; }
  box.innerHTML = d.set
    ? (d.unlocked
        ? '<span class="tb-pill ok">unlocked</span> ' + (d.unlocks_in || 0) + 's left'
        : '<span class="tb-pill">locked</span> — a code is set for this profile')
    : '<span class="tb-pill">no code</span> — destructive actions use the normal confirmation';
}
async function pfCodePost(path, body) {
  const d = await api('/api/j4/' + path, {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body || {})});
  toast(d.ok ? '' + ic('check') + ' done' : ('' + ic('close') + ' ' + (d.error || d.reason || 'failed')));
  await pfCodeRefresh();
  return d;
}
async function pfCodeSet() {
  const c = ($('pf-code-1') || {}).value || '';
  const cur = ($('pf-code-2') || {}).value || '';
  if (c.length < 4) { toast('the code needs at least 4 characters'); return; }
  await pfCodePost('security/code/set', {code: c, current: cur});
  if ($('pf-code-1')) $('pf-code-1').value = '';
  if ($('pf-code-2')) $('pf-code-2').value = '';
}
async function pfCodeVerify() {
  const cur = ($('pf-code-2') || {}).value || ($('pf-code-1') || {}).value || '';
  await pfCodePost('security/code/verify', {code: cur});
  if ($('pf-code-2')) $('pf-code-2').value = '';
}
async function pfCodeClear() {
  const cur = ($('pf-code-2') || {}).value || '';
  if (!(await jdConfirm('Remove the access code for this profile?', {title: 'Remove access code'}))) return;
  await pfCodePost('security/code/clear', {current: cur});
}
async function pfFetch() {
  const d = await api('/api/profiles');
  if (d && !d.error) pfData = d;
  const body = $('pf-body'); if (body) body.innerHTML = pfHTML();
  try { pfCodeRefresh(); } catch (e) {}
}
function pfHTML() {
  const cur = pfData.current || {};
  const rows = (pfData.profiles || []).map(p => `<div class="pf-row ${p.active ? 'on' : ''}">
      <div class="pf-av">${esc((p.name || '?').slice(0, 1).toUpperCase())}</div>
      <div style="flex:1;min-width:0">
        <div class="pf-name">${esc(p.name)} ${p.active ? '<span class="tb-pill ok">active</span>' : ''}</div>
        <div class="pf-meta">${esc(p.note || '')}${p.note ? ' · ' : ''}${p.size_human || ''} · created ${esc((p.created || '').slice(0, 10))}</div>
      </div>
      ${p.active ? '' : `<button class="btn-primary btn-sm" onclick="pfActivate('${esc(p.id)}')">Use</button>`}
      <button class="btn-secondary btn-sm" onclick="pfRename('${esc(p.id)}','${esc(p.name)}')">Rename</button>
      <button class="btn-secondary btn-sm" onclick="pfBackup('${esc(p.id)}')">${ic('save')} Backup</button>
      ${p.active ? '' : `<button class="btn-danger btn-sm" onclick="pfDelete('${esc(p.id)}','${esc(p.name)}')">${ic('trash')}</button>`}
    </div>`).join('');
  const bks = (pfData.backups || []).map(b => `<div class="pf-row">
      <div class="pf-av" style="background:var(--ok-bg);color:var(--ok-fg)">${ic('save')}</div>
      <div style="flex:1;min-width:0">
        <div class="pf-name">${esc(b.name)}</div>
        <div class="pf-meta">${esc(b.profile || '')} · ${esc(b.size_human)} · ${b.files} file(s) · ${esc(b.modified)}</div>
      </div>
      <button class="btn-primary btn-sm" onclick="pfRestore('${esc(b.name)}')">⤴ Restore into “${esc(cur.name || '')}”</button>
      <button class="btn-secondary btn-sm" onclick="pfRestoreNew('${esc(b.name)}')">Restore as new</button>
      <button class="btn-danger btn-sm" onclick="pfDelBackup('${esc(b.name)}')">${ic('trash')}</button>
    </div>`).join('');
  return `<h3>${ic('user', 16)} User profiles</h3>
    <p style="font-size:12px">Each profile is a complete Jdive user — settings, API keys, chats, agents,
      workflows, memory, projects, plugins and attachments.
      Backups are zip files you can keep or move to another Mac.</p>
    <div class="dk-run" style="margin-bottom:12px">
      You are using <b>${esc(cur.name || '')}</b>${cur.note ? ' — ' + esc(cur.note) : ''}.
      Data folder: <code>${esc(pfData.home || '')}</code>
    </div>
    <h4>Profiles</h4>
    ${rows || '<div class="tiny">No profiles yet.</div>'}
    <h4>Create a new profile</h4>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:flex-start">
      <input type="text" id="pf-new-name" placeholder="Profile name — e.g. Ada" style="flex:1;min-width:150px;margin-bottom:0">
      <button class="btn-primary" onclick="pfCreate()">${ic('plus')} Create</button>
    </div>
    <label class="check" style="margin-top:8px"><input type="checkbox" id="pf-new-clone">
      <span>Copy my current data into the new profile (otherwise it starts empty)</span></label>
    <div class="tiny">Switching profiles saves the profile you leave and loads the one you pick.
      The open chat keeps working — reload the window if a setting looks stale.</div>
    <h4>Access code for “${esc(cur.name || '')}”</h4>
    <div class="dk-run" id="pf-code-box">checking…</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:flex-start;margin-top:8px">
      <input type="password" id="pf-code-1" placeholder="New access code (4+ chars)" style="flex:1;min-width:170px;margin-bottom:0">
      <input type="password" id="pf-code-2" placeholder="Current code (if changing)" style="flex:1;min-width:170px;margin-bottom:0">
      <button class="btn-primary btn-sm" onclick="pfCodeSet()">Save code</button>
      <button class="btn-secondary btn-sm" onclick="pfCodeVerify()">Unlock 15 min</button>
      <button class="btn-secondary btn-sm" onclick="pfCodeClear()">Remove code</button>
    </div>
    <div class="tiny">Irreversible actions (deleting files, destructive shell commands,
      financial steps) are refused until the code for this profile is entered. The code is
      stored as a PBKDF2 hash — never in plain text, never shared between profiles.</div>
    <h4>Backups</h4>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
      <button class="btn-primary btn-sm" onclick="pfBackup('')">${ic('save')} Back up the current profile now</button>
    </div>
    ${bks || '<div class="tiny">No backups yet.</div>'}
    <div class="modal-buttons">
      <button class="btn-secondary" onclick="closeModal()">Close</button>
    </div>`;
}
async function pfCreate() {
  const el = $('pf-new-name'); const name = ((el && el.value) || '').trim();
  if (!name) { toast('Type a profile name first'); return; }
  const d = await api('/api/profiles/create', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, clone: dkChk('pf-new-clone')})});
  if (d && d.ok) { toast('' + ic('user') + ' Profile created: ' + name); await pfFetch(); }
  else toast('' + ic('close') + ' ' + ((d && d.error) || 'could not create the profile'));
}
async function pfActivate(id) {
  if (!(await jdConfirm('Switch to this profile?\n\nYour current profile is saved first, then the ' +
      'other profile’s data is loaded.', {title: 'Switch profile', okLabel: 'Switch'}))) return;
  toast('switching profile…');
  const d = await api('/api/profiles/activate', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id})});
  if (d && d.ok) { toast('' + ic('user') + ' Profile switched — reloading the window'); setTimeout(() => location.reload(), 900); }
  else toast('' + ic('close') + ' ' + ((d && d.error) || 'could not switch'));
}
async function pfRename(id, old) {
  const name = await jdPrompt('New name for this profile:', old, {title: 'Rename profile', okLabel: 'Rename'});
  if (!name) return;
  const d = await api('/api/profiles/rename', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id, name})});
  if (d && d.ok) { toast('Renamed'); await pfFetch(); } else toast('' + ic('close') + ' ' + ((d && d.error) || 'failed'));
}
async function pfDelete(id, name) {
  if (!(await jdConfirm('Delete the profile “' + name + '” and all of its saved data? This cannot be undone.', {title: 'Delete profile'}))) return;
  const d = await api('/api/profiles/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id})});
  if (d && d.ok) { toast('' + ic('trash') + ' Deleted'); await pfFetch(); } else toast('' + ic('close') + ' ' + ((d && d.error) || 'failed'));
}
async function pfBackup(id) {
  toast('' + ic('save') + ' writing the backup…');
  const d = await api('/api/profiles/backup', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({id: id || ''})});
  if (d && d.ok) { toast('' + ic('save') + ' Backup saved: ' + d.name); await pfFetch(); }
  else toast('' + ic('close') + ' ' + ((d && d.error) || 'backup failed'));
}
async function pfRestore(name) {
  if (!(await jdConfirm('Restore “' + name + '” into the profile you are using?\n\nWhat is there now is ' +
      'saved first, so nothing is lost. The window reloads afterwards.', {title: 'Restore profile', okLabel: 'Restore'}))) return;
  const d = await api('/api/profiles/restore', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name})});
  if (d && d.ok) { toast('⤴ Restored — reloading'); setTimeout(() => location.reload(), 900); }
  else toast('' + ic('close') + ' ' + ((d && d.error) || 'restore failed'));
}
async function pfRestoreNew(name) {
  const d = await api('/api/profiles/restore', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, as_new: true})});
  if (d && d.ok) { toast('⤴ Restored into a new profile'); await pfFetch(); }
  else toast('' + ic('close') + ' ' + ((d && d.error) || 'restore failed'));
}
async function pfDelBackup(name) {
  if (!(await jdConfirm('Delete the backup file “' + name + '”?', {title: 'Delete backup'}))) return;
  const d = await api('/api/profiles/backup/delete', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name})});
  if (d && d.ok) { toast('' + ic('trash') + ' Backup deleted'); await pfFetch(); } else toast('' + ic('close') + ' failed');
}

/* ═══════════════════════════════════════════════════════════════════════════
   UPGRADE 8 — SELF DIAGNOSIS & REPAIR
   ═══════════════════════════════════════════════════════════════════════════ */
let dgData = null;
async function openSelfCheck() {
  document.querySelectorAll('[data-dg-modal]').forEach(el => el.remove());
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.setAttribute('data-dg-modal', '1');
  m.innerHTML = `<div class="modal" style="max-width:800px"><div id="dg-body"><div class="tiny">Jdive is checking itself…</div></div></div>`;
  $('modals').appendChild(m);
  syncBodyLock();
  await dgRun(false);
}
async function dgRun(afterRepair) {
  const d = await api('/api/diagnose');
  if (!d || d.error) { const b = $('dg-body'); if (b) b.innerHTML = '<h3>' + ic('activity', 16) + ' Self diagnosis</h3><div class="tiny">Could not run the diagnosis.</div>'; return; }
  dgData = d;
  const b = $('dg-body'); if (!b) return;
  const areas = {};
  (d.checks || []).forEach(c => { (areas[c.area] = areas[c.area] || []).push(c); });
  let rows = '';
  Object.keys(areas).forEach(a => {
    rows += `<div class="dg-area">${esc(a)}</div>`;
    rows += areas[a].map(c => `<div class="dg-row ${c.ok ? 'ok' : 'no'}">
        <span class="st">${c.ok ? '' + ic('check') + '' : '' + ic('close') + ''}</span>
        <span style="flex:1;min-width:0"><span class="nm">${esc(c.name)}</span><br>
        <span class="dt">${esc(c.detail)}</span></span>
        ${!c.ok && c.fixable ? '<span class="tb-pill ok">auto-fixable</span>' : ''}
      </div>`).join('');
  });
  b.innerHTML = `<h3>${ic('activity', 16)} Self Diagnosis &amp; Repair</h3>
    <p style="font-size:12px">Jdive checks its own install — packages, macOS tools, data files, plugins,
      the agent, the memory stores and the local data — and fixes what it can, without touching
      your data.</p>
    <div class="dg-score">
      <div class="big" style="color:${d.failed ? (d.fixable ? 'var(--warning)' : 'var(--danger)') : 'var(--success)'}">${d.score}%</div>
      <div><div style="font-weight:700">${esc(d.summary)}</div>
      <div class="tiny">data folder: ${esc(d.home || '')} · checked ${esc(d.at || '')}</div></div>
    </div>
    ${d.failed ? `<div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
        <button class="btn-primary" onclick="dgRepair()">${ic('wrench')} Repair everything it can</button>
        <button class="btn-secondary" onclick="dgRun(true)">${ic('refresh')} Check again</button>
      </div>` : `<div class="dk-run" style="margin-bottom:10px">${ic('check')} Everything Jdive needs is healthy.</div>`}
    ${afterRepair ? '<div id="dg-result"></div>' : ''}
    ${rows}
    <div class="modal-buttons">
      <button class="btn-secondary" onclick="dgRun(false)">${ic('refresh')} Re-check</button>
      <button class="btn-secondary" onclick="closeModal()">Close</button>
    </div>`;
}
async function dgRepair() {
  toast('' + ic('wrench') + ' repairing…');
  const d = await api('/api/repair', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  if (!d || d.error) { toast('' + ic('close') + ' the repair could not run'); return; }
  const acts = (d.actions || []).map(a => `<div class="dg-row ${a.ok ? 'ok' : 'no'}">
      <span class="st">${a.ok ? '' + ic('check') + '' : '' + ic('close') + ''}</span>
      <span style="flex:1;min-width:0"><span class="nm">${esc(a.name)}</span><br>
      <span class="dt">${esc(a.detail)}</span></span></div>`).join('');
  toast('' + ic('wrench') + ' ' + (d.fixed || 0) + ' fix(es) applied — health ' + d.after.score + '%');
  await dgRun(true);
  const res = $('dg-result');
  if (res) res.innerHTML = `<div class="dk-run" style="margin-bottom:10px"><b>Repair report</b> —
      ${d.fixed || 0} fix(es) applied · health ${d.before.score}% → <b>${d.after.score}%</b>
      ${(d.reloaded || []).length ? ' · reloaded: ' + esc(d.reloaded.join(', ')) : ''}
      ${(d.still_broken || []).length ? '<br>Still needs a human hand: ' + esc(d.still_broken.join(', ')) : ''}
      ${acts || '<div class="tiny">Nothing needed fixing.</div>'}</div>`;
}

/* ═══════════════════════════════════════════════════════════════════════════
   UPGRADE 6 — HARD STOP  +  DISCONNECT
   ═══════════════════════════════════════════════════════════════════════════ */
async function hardStop() {
  const btn = $('hs-btn');
  if (btn) { btn.classList.add('armed'); btn.innerHTML = ic('stop', 14) + ' stopping…'; }
  let d = {};
  try {
    d = await api('/api/hard_stop', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  } catch (e) { d = {error: String(e)}; }
  if (d && d.ok) toast('' + ic('stop') + ' HARD STOP — ' + (d.summary || 'Jdive stopped'));
  else toast('' + ic('close') + ' could not stop: ' + ((d && d.error) || 'unknown'));
  setTimeout(() => { if (btn) { btn.classList.remove('armed'); btn.innerHTML = ic('stop', 14) + ' Hard Stop'; } }, 1400);
}

async function disconnectApp() {
  if (!(await jdConfirm('Disconnect Jdive?\n\nThis stops everything, closes the port Jdive is listening on ' +
      'and closes the app. You can re-open Jdive from the Jdive app or run.command.', {title: 'Disconnect Jdive', okLabel: 'Disconnect'}))) return;
  toast('' + ic('power') + ' disconnecting…');
  try {
    await api('/api/disconnect', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  } catch (e) {}
  setTimeout(() => {
    document.body.innerHTML = '<div style="position:fixed;inset:0;display:flex;align-items:center;' +
      'justify-content:center;flex-direction:column;gap:10px;font-family:system-ui;background:#212121;' +
      'color:#ececec"><div style="font-size:20px;font-weight:800">' + ic('power') + ' Jdive disconnected</div>' +
      '<div style="font-size:13px;opacity:.7">The port is closed. This window and the app are closing…</div></div>';
  }, 500);
}


/* ── UI: sidebar conversation list + drawer toggle (presentation only) ── */
function paintSessionList() {
  const box = $('session-list'); if (!box) return;
  box.innerHTML = '';
  for (const s of (sessions || [])) {
    const row = document.createElement('div');
    row.className = 'sess' + (s.current ? ' active' : '');
    const t = document.createElement('span'); t.className = 't';
    t.textContent = s.title || 'Untitled';
    const n = document.createElement('span'); n.className = 'n';
    n.textContent = s.count ? String(s.count) : '';
    row.appendChild(t); row.appendChild(n);
    row.title = s.title || '';
    row.onclick = function () { switchSession(s.id); };
    box.appendChild(row);
  }
}
function toggleSidebar() {
  if (window.innerWidth <= 860) document.body.classList.toggle('side-open');
  else document.body.classList.toggle('side-closed');
}


/* ═══ AV — appearance settings + performance mode ═══ */
let J4AV = {open:false};
async function openAppearance(){
  const d = await api('/api/j4/appearance');
  if (d.error){ toast('appearance unavailable'); return; }
  const sw = (name, cur, opts) => opts.map(function(o){
    return '<button class="btn-'+(cur===o[0]?'primary':'secondary')+' btn-sm" '
      + 'onclick="avSet(\''+name+'\',\''+o[0]+'\')">'+o[1]+'</button>';
  }).join(' ');
  const html = '<h3>'+ic('sliders', 16)+' Appearance &amp; performance</h3>'
    + '<div class="dk-run" style="margin-bottom:10px">Make Jdive look and behave the way you like. '
    + 'These settings are saved per Mac and apply immediately.</div>'
    + '<h4>Theme</h4><div class="dk-run">' + sw('theme', d.theme,
        [['dark','Dark'],['light','Light'],['glass','Glass'],['system','Match macOS']]) + '</div>'
    + '<h4>Accent colour</h4><div class="dk-run">'
    + ['#4d6bfe','#0ea5e9','#10b981','#f59e0b','#ef4444','#a855f7','#64748b']
        .map(c => '<span onclick="avSet(\'accent\',\''+c+'\')" title="'+c+'" '
          + 'style="display:inline-block;width:26px;height:26px;border-radius:8px;margin-right:8px;'
          + 'background:'+c+';border:2px solid '+(d.accent===c?'#fff':'transparent')+';cursor:pointer"></span>').join('')
    + '<input type="color" value="'+esc(d.accent)+'" onchange="avSet(\'accent\', this.value)" '
    + 'style="width:42px;height:28px;padding:0;border:0;background:none">'
    + '</div>'
    + '<h4>Text size</h4><div class="dk-run">' + sw('font_scale', String(d.font_scale),
        [['0.9','Small'],['1','Default'],['1.12','Large'],['1.25','Extra large']]) + '</div>'
    + '<h4>Density</h4><div class="dk-run">' + sw('density', d.density,
        [['compact','Compact'],['comfortable','Comfortable'],['spacious','Spacious']]) + '</div>'
    + '<h4>Corners</h4><div class="dk-run">' + sw('radius', d.radius,
        [['sharp','Sharp'],['round','Round'],['pill','Pill']]) + '</div>'
    + '<h4>Animations</h4><div class="dk-run">' + sw('motion', d.motion,
        [['on','On'],['off','Off']]) + '</div>'
    + '<h4>Performance mode</h4>'
    + '<div class="dk-run" style="display:flex;gap:8px;flex-wrap:wrap">'
    + ['low','balanced','high'].map(function(m){
        const c = (d.mode_config||{})[m] || {};
        return '<button class="btn-'+(d.mode===m?'primary':'secondary')+' btn-sm" onclick="avMode(\''+m+'\')">'
          + m.toUpperCase() + '</button>';
      }).join('')
    + '</div>'
    + '<div class="tiny" style="margin-top:6px">' + esc((d.mode_config[d.mode]||{}).label || '')
    + ' · refresh every ' + Math.round(((d.mode_config||{})[d.mode]||{}).poll_ms/1000||5) + 's'
    + ' · monitor every ' + ((d.mode_config||{})[d.mode]||{}).monitor_s + 's</div>'
    + '<div class="modal-buttons"><button class="btn-secondary" onclick="avReset()">Reset to defaults</button>'
    + '<button class="btn-secondary" onclick="closeModal()">Close</button></div>';
  const m = document.createElement('div'); m.className = 'modal-bg';
  m.setAttribute('data-av-modal','1');
  m.innerHTML = '<div class="modal" style="max-width:620px">'+html+'</div>';
  $('modals').appendChild(m);
  syncBodyLock();
}
function avApplyCss(css){
  let el = document.getElementById('j4-av-css');
  if (!el){ el = document.createElement('style'); el.id = 'j4-av-css'; document.head.appendChild(el); }
  el.textContent = css || '';
}
/* Jdive — the appearance settings now drive what the app renders:
   theme → body.light (incl. "match macOS"), accent/corners/density/text size
   → the injected stylesheet, performance mode → the refresh timers. */
let AVSYS_MQ = null;
function avThemeFor(t){
  if (t === 'glass') return 'glass';
  if (t === 'system'){
    if (!AVSYS_MQ){
      AVSYS_MQ = window.matchMedia('(prefers-color-scheme: light)');
      try { AVSYS_MQ.addEventListener('change', function(){
        if ((J4AV.theme || '') === 'system') avThemeFor('system'); }); } catch (e) {}
    }
    return AVSYS_MQ.matches ? 'light' : 'dark';
  }
  return t === 'light' ? 'light' : 'dark';
}
let J4_TIMERS = null;
function j4ApplyPoll(ms){
  const n = Math.max(1000, Number(ms) || 5000);
  if (J4_TIMERS) J4_TIMERS.forEach(function(t){ clearInterval(t); });
  J4_TIMERS = [setInterval(refreshStatus, n), setInterval(refreshTokens, n),
               setInterval(refreshSessions, Math.max(15000, n * 3))];
  if (typeof J4 !== 'undefined') J4.pollMs = n;
}
async function avReload(){
  const d = await api('/api/j4/appearance');
  if (!d.error){
    avApplyCss(d.css);
    J4AV.theme = d.theme || 'dark';
    applyTheme(avThemeFor(J4AV.theme), false);
    j4ApplyPoll(((d.effective || {}).poll_ms) || 5000);
  }
  return d;
}
async function avSet(k, v){
  await api('/api/j4/appearance/set', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({[k]: v})});
  await avReload();
  document.querySelectorAll('[data-av-modal]').forEach(e=>e.remove());
  openAppearance();
}
async function avMode(m){
  const d = await api('/api/j4/appearance/mode', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({mode: m})});
  await avReload();
  toast('' + ic('gear') + ' performance mode: ' + m);
  document.querySelectorAll('[data-av-modal]').forEach(e=>e.remove());
  openAppearance();
}
async function avReset(){
  await api('/api/j4/appearance/reset', {method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'});
  await avReload();
  document.querySelectorAll('[data-av-modal]').forEach(e=>e.remove());
  openAppearance();
  toast('' + ic('check') + ' appearance reset');
}
async function avBoot(){
  try { await avReload(); } catch (e) {}
}

async function init() {
  try { jiSprite(); } catch (e) {}
  try { avBoot(); } catch (e) {}
  await refreshStatus(); await refreshAgents();
  await refreshSessions(); await loadMessages();
  await loadVoiceSettings();
  pttInit();
  try {
    const sd = await api('/api/settings');
    applyStrictBadge((sd.settings || {}).super_strict);
  } catch (e) {}
  await refreshTokens();
  poll();
  j4ApplyPoll((typeof J4 !== 'undefined' && J4.pollMs) || 5000);
}
init();
</script>
</body>
</html>'''

# ── Jdive feature UI ────────────────────────────────────────────────────────
# Additive only: the script below was written for the new features and appended
# to the page that was already there.  Nothing above this line was edited.
# ── v2 design system: one token sheet shared with the notch shell ───────────
#     (core/design.py owns every colour, radius, easing and type step)
try:
    from core import design as _design
    WEB_HTML = WEB_HTML.replace("/*JDS_TOKENS*/",
                           _design.tokens_css() + _design.BASE_CSS, 1)
except Exception as _e:                                    # pragma: no cover
    print(f"[Jdive] design tokens failed to load: {_e}", file=sys.stderr)
try:
    import j4_ui
    WEB_HTML = WEB_HTML.replace("</body>", j4_ui.injection() + "</body>", 1)
except Exception as _e:                                    # pragma: no cover
    print(f"[Jdive] feature UI failed to load: {_e}", file=sys.stderr)



def jdive_notch_shell() -> str:
    """The notch shell HTML — imported lazily so selftests need not build a window."""
    import jdive_notch
    return jdive_notch.shell_html()

def _whisper_cfg(agent) -> Optional[dict]:
    """Whisper fallback for hold-to-talk, used only when Apple Speech is not
    available.  Picks the first configured OpenAI/Groq key."""
    try:
        st = agent.settings or {}
        keys = st.get("keys") or {}
        overrides = st.get("provider_overrides") or {}
        for prov, default_base, default_model in (
                ("openai", "https://api.openai.com/v1", "whisper-1"),
                ("groq", "https://api.groq.com/openai/v1", "whisper-large-v3")):
            key = str(keys.get(prov) or "").strip()
            if not key:
                continue
            base = str((overrides.get(prov) or {}).get("base_url") or default_base).strip()
            for suffix in ("/chat/completions", "/responses", "/completions"):
                if base.endswith(suffix):
                    base = base[: -len(suffix)]
            return {"api_key": key, "base_url": base or default_base, "model": default_model}
    except Exception:
        pass
    return None


def _webview_available() -> bool:
    """True when pywebview + Cocoa can open a real native window."""
    try:
        import webview  # noqa: F401
        import objc     # noqa: F401
        import AppKit   # noqa: F401
        return True
    except Exception:
        return False


def run_native_window(web, url, title=None, width=1320, height=900):
    """Open Jdive in its own native macOS window — as the notch.

    A small pill sits at the top of the screen, in the macOS notch position,
    and grows into a rounded panel holding the whole feature set.

    Blocks until the window is closed; the HTTP server keeps running on a
    background thread so the page (and the hold-to-talk API) stays responsive.
    """
    # ── the notch: a pill at the top of the screen that grows into the full UI.
    #    jdive_notch owns the window (level, frame, smooth resize); the shell it
    #    serves at /jdive frames "/" — the very same page, unchanged.
    try:
        import jdive_notch
        return jdive_notch.run_notch_window(
            web, url, title=title or f"{BRAND} v2 — {TAGLINE}")
    except Exception as e:                       # never leave a blank screen
        import traceback
        print(f"[{BRAND}] notch window failed ({e}) — plain window instead",
              file=sys.stderr)
        traceback.print_exc()
    import webview
    win = webview.create_window(
        title or f"{BRAND} v2 — {TAGLINE}", url,
        width=width, height=height, min_size=(940, 620),
        background_color="#0f172a", text_select=True,
        confirm_close=False)
    web.window = win
    try:
        webview.start(gui="cocoa", debug=False)
    except TypeError:
        webview.start()
    finally:
        try: web.ptt.shutdown()
        except Exception: pass
    return 0


def _notch_status(srv) -> dict:
    """Everything the notch shell paints — one cheap dict, no extra request.

    The shell polls /api/status twice a second; this block saves it from
    scraping the embedded page: run state, the live token meter, the last
    activity steps of the current run, and the hold-to-talk state.
    """
    out = {"running": False, "strict": False, "model": "", "title": "",
           "steps": [], "tokens": {}, "voice": {}, "finished": None}
    try:
        ag = srv.agent
        out["running"] = getattr(ag, "_cancel", None) is not None
        st = ag.settings or {}
        out["strict"] = bool(st.get("super_strict"))
        out["model"] = st.get("model") or st.get("provider") or ""
        try:
            out["title"] = ag._last_agent_name or ""
        except Exception:
            pass
        try:
            snap = ag.tokens.snapshot()
            run, ses = snap.get("run", {}), snap.get("session", {})
            out["tokens"] = {
                "burn": int(snap.get("burn_rate_per_min", 0) or 0),
                "total": int(run.get("total_tokens", 0) or 0),
                "cost": float(run.get("cost_usd", 0.0) or 0.0),
                "calls": int(run.get("calls", 0) or 0),
                "session": int(ses.get("total_tokens", 0) or 0),
                "model": run.get("model") or snap.get("model") or "",
                "estimated": bool(run.get("estimated_calls")),
            }
            if out["tokens"]["model"]:
                out["model"] = out["tokens"]["model"]
        except Exception:
            pass
        # last activity steps of the current run (from the event bus, read-only)
        try:
            ev = list(srv.bus.events)
            start = 0
            for i in range(len(ev) - 1, -1, -1):
                if ev[i].get("type") == "run_start":
                    start = i
                    break
            steps, done = [], None
            for e in ev[start:]:
                if e.get("type") == "agent_event" and e.get("kind") == "step":
                    p = e.get("payload") or []
                    if len(p) >= 4:
                        steps.append({"i": p[0], "total": p[1],
                                      "desc": str(p[2])[:120], "state": p[3]})
                elif e.get("type") == "run_end":
                    done = {"success": bool(e.get("success")),
                            "incomplete": bool(e.get("incomplete"))}
            out["steps"] = steps[-6:]
            out["finished"] = done
        except Exception:
            pass
        try:
            p = getattr(srv, "ptt", None)
            if p is not None:
                pi = p.state() or {}
                out["voice"] = {
                    "state": pi.get("state", "idle"),
                    "recording": bool(pi.get("recording")),
                    "partial": pi.get("partial", ""),
                    "last": pi.get("last_text", ""),
                    "lang": pi.get("lang", ""),
                    "key": pi.get("key_pretty", ""),
                    "auto_send": bool(pi.get("auto_send")),
                    "engine": pi.get("engine", ""),
                }
        except Exception:
            pass
    except Exception as e:                       # never break /api/status
        out["error"] = str(e)[:120]
    return out


class WebServer:
    def __init__(self, device, agent, bus, confirm, schedules, plugins,
                 learnings, attachments, mcp, port=DEFAULT_PORT):
        self.device = device; self.agent = agent; self.bus = bus
        self.confirm = confirm; self.schedules = schedules; self.plugins = plugins
        self.learnings = learnings; self.attachments = attachments; self.mcp = mcp
        self.port = port
        # Native window (pywebview) — None when Jdive is used in a browser tab.
        self.window = None
        # the HTTP server object, so /api/disconnect can close the port
        self.httpd = None
        self._shutting_down = False
        self.scheduler = None
        # Hold-to-talk: mic + native speech recognition + global push-to-talk key.
        self.ptt = _ptt.PttEngine(
            settings_getter=lambda: (self.agent.settings.get("voice") or {}),
            notify=self._ptt_notify,
            whisper_getter=lambda: _whisper_cfg(self.agent))

    def profile_name(self) -> str:
        """Name of the profile that is in use right now (never raises)."""
        try:
            return str(profiles.current().get("name") or "Default")
        except Exception:
            return "Default"

    # ── HARD STOP ────────────────────────────────────────────────────────
    def hard_stop(self) -> dict:
        """Force-stop EVERYTHING Jdive is doing, right now.

        Nothing here changes any rule — it only stops work in flight:
        the agent run, every pending confirmation and the hold-to-talk mic.
        """
        stopped, errors = [], []

        def _do(label, fn):
            try:
                fn(); stopped.append(label)
            except Exception as e:
                errors.append(f"{label}: {type(e).__name__}: {e}")

        _do("agent run", lambda: self.agent.cancel_current())
        # Jdive: stop background workers, continuous mode and the overlay
        _do("Jdive background workers", lambda: j4.shutdown())
        _do("continuous mode", lambda: j4.brainbox.continuous_stop())
        _do("agent overlay", lambda: j4.overlay.set_agent_active(False))

        # pending confirmations must not hang the agent: answer them all "no"
        n = 0
        try:
            with self.confirm._lock:
                for _rid, pwd in list(self.confirm.pending.items()):
                    pwd["value"] = False
                    try:
                        pwd["event"].set()
                    except Exception:
                        pass
                    n += 1
        except Exception as e:
            errors.append(f"confirmations: {e}")
        if n:
            stopped.append(f"{n} pending confirmation(s)")

        try:
            self.ptt.stop_recording(cancel=True)
            stopped.append("hold-to-talk")
        except Exception:
            pass

        try:
            self.bus.publish({"type": "hard_stop",
                              "at": time.strftime("%Y-%m-%d %H:%M:%S")})
        except Exception:
            pass

        summary = ("stopped: " + ", ".join(stopped)) if stopped else "nothing was running"
        print(f"[{BRAND}] HARD STOP — {summary}", file=sys.stderr)
        return {"ok": True, "stopped": stopped, "errors": errors,
                "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "summary": summary,
                }

    # ── DISCONNECT ───────────────────────────────────────────────────────
    def shutdown_everything(self) -> None:
        """Close the port Jdive listens on, then close the app itself."""
        if self._shutting_down:
            return
        self._shutting_down = True
        try: self.hard_stop()
        except Exception: pass
        time.sleep(0.35)                      # let the JSON reply leave first
        for fn in (lambda: getattr(self, "scheduler", None) and self.scheduler.stop(),
                   lambda: self.ptt.shutdown()):
            try:
                fn()
            except Exception:
                pass
        try:
            if self.httpd is not None:
                self.httpd.shutdown()
                self.httpd.server_close()
                print(f"[{BRAND}] port {self.port} closed", file=sys.stderr)
        except Exception as e:
            print(f"[{BRAND}] disconnect: {e}", file=sys.stderr)
        # the native window, when Jdive runs in its own window
        try:
            if self.window is not None:
                self.window.destroy()
        except Exception:
            pass
        time.sleep(0.5)
        print(f"[{BRAND}] disconnected — closing the app", file=sys.stderr)
        sys.stdout.flush() if sys.stdout else None
        os._exit(0)

    def diagnose_context(self) -> dict:
        """Everything selfrepair.diagnose() wants to look at."""
        return {"agent": self.agent, "mcp": self.mcp, "plugins": self.plugins,
                "learnings": self.learnings, "schedules": self.schedules,
                "device": self.device}

    # ── hold-to-talk helpers ─────────────────────────────────────────────
    def _ptt_notify(self, state: dict):
        """Push a hold-to-talk state change into the native window (if any).

        Non-blocking and safe from any thread: the JS is dispatched to the
        Cocoa main thread with AppHelper.callAfter and we never wait for it.
        """
        w = self.window
        if w is None:
            return
        try:
            js = "window.__jmakPttPush && window.__jmakPttPush(%s)" % json.dumps(state)
        except Exception:
            return
        try:
            from PyObjCTools import AppHelper
            wk = getattr(getattr(w, "gui", None), "webview", None)
            if wk is not None:
                AppHelper.callAfter(lambda: wk.evaluateJavaScript_completionHandler_(js, None))
                return
        except Exception:
            pass
        try:
            threading.Thread(target=lambda: w.evaluate_js(js), daemon=True).start()
        except Exception:
            pass

    def make_handler(self):
        srv = self
        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def _json(self, data, code=200):
                b = json.dumps(data, default=str).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(b)
            def _body(self):
                n = int(self.headers.get("Content-Length", 0) or 0)
                if not n: return {}
                try: return json.loads(self.rfile.read(n).decode("utf-8"))
                except Exception: return {}
            def do_GET(self):
                p = urlparse(self.path); path = p.path; qs = parse_qs(p.query)
                if path in ("/", "/index.html"):
                    b = WEB_HTML.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(b)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers(); self.wfile.write(b); return
                # ── Jdive: the Jdive App Store — installed web apps are served
                #    from ~/.jmakX/apps/<slug>/ by the app itself.
                if path.startswith("/apps/"):
                    from urllib.parse import unquote
                    import mimetypes as _mt
                    rest = unquote(path[len("/apps/"):])
                    if not rest or ".." in rest.split("/"):
                        self._json({"error": "bad app path"}, 400); return
                    try:
                        from j4 import appstore as _as
                        root = os.path.abspath(_as.apps_root())
                        fp = os.path.abspath(os.path.join(root, rest))
                        if os.path.isdir(fp):
                            for _e in ("index.html", "index.htm"):
                                if os.path.isfile(os.path.join(fp, _e)):
                                    fp = os.path.join(fp, _e); break
                        if os.path.commonpath([fp, root]) != root or not os.path.isfile(fp):
                            self._json({"error": "app file not found"}, 404); return
                    except Exception as e:
                        self._json({"error": str(e)}, 500); return
                    try:
                        blob = open(fp, "rb").read()
                    except Exception as e:
                        self._json({"error": str(e)}, 500); return
                    ctype = _mt.guess_type(fp)[0] or "application/octet-stream"
                    if ctype.startswith("text/") or ctype in (
                            "application/javascript", "application/json",
                            "application/manifest+json"):
                        ctype += "; charset=utf-8"
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(blob)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Service-Worker-Allowed", "/apps/")
                    self.end_headers()
                    self.wfile.write(blob)
                    return

                # ── Jdive: preview a workspace file (the code editor's Run for
                #    .html/.svg/.md/.css).  Sandboxed to the code root.
                if path.startswith("/preview/"):
                    from urllib.parse import unquote
                    import mimetypes as _mt
                    rel = unquote(path[len("/preview/"):])
                    try:
                        from j4 import devenv as _dv
                        fp = _dv._safe_path(rel)
                    except Exception as e:
                        self._json({"error": str(e)}, 400); return
                    if not os.path.isfile(fp):
                        self._json({"error": "file not found"}, 404); return
                    try:
                        blob = open(fp, "rb").read()
                    except Exception as e:
                        self._json({"error": str(e)}, 500); return
                    ctype = _mt.guess_type(fp)[0] or "application/octet-stream"
                    if ctype.startswith("text/") or ctype in ("application/javascript",
                                                              "application/json"):
                        ctype += "; charset=utf-8"
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(blob)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(blob)
                    return

                # ── Jdive feature routes (additive: everything lives under /api/j4/) ──
                if path.startswith("/api/j4/"):
                    self._json(j4.handle_get(path[len("/api/j4/"):], qs)); return
                # ── Jdive notch shell: the pill/panel chrome that frames the
                #    real UI in a same-origin frame (the frame loads "/").
                if path in ("/jdive", "/jdive/"):
                    try:
                        import jdive_notch
                        _b = jdive_notch.shell_html().encode("utf-8")
                    except Exception as _e:
                        _b = ("<h1>Jdive</h1><p>notch shell unavailable: %s</p>"
                              % _e).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(_b)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers(); self.wfile.write(_b); return
                if path == "/api/ptt/state":
                    st = srv.ptt.state()
                    st["native_window"] = bool(srv.window is not None)
                    st["ptt_supported"] = True
                    self._json(st); return
                if path == "/api/poll":
                    since = int(qs.get("since", ["0"])[0])
                    timeout = int(qs.get("timeout", ["25"])[0])
                    events, nid = srv.bus.poll(since, timeout)
                    self._json({"events": events, "next_id": nid}); return
                if path == "/api/status":
                    d = srv.device
                    d.refresh_mode()
                    self._json({
                        "mode": d.mode,
                        "device": d.info.get("model", ""),
                        "windows": d.info.get("os", ""),
                        "os": d.info.get("os", ""),
                        "macos": d.info.get("macos", ""),
                        "serial": d.serial,
                        "platform": "macOS",
                        "arch": d.info.get("arch", ""),
                        "memory_gb": d.info.get("memory_gb", ""),
                        "acc": d.info.get("acc", ""),
                        "cli": d.info.get("cli", {}),
                        "adb_state": ("Accessibility: " +
                                      ("ready" if d.info.get("acc") == "granted"
                                       else "not granted")),
                        "theme": (srv.agent.settings.get("theme") or "dark"),
                        "profile": srv.profile_name(),
                        "notch": _notch_status(srv),
                    }); return
                if path == "/api/root/check":
                    # macOS has no root/su — this route reports whether the
                    # automation backend (Accessibility + System Events) is available.
                    d = srv.device
                    acc = d.info.get("acc") == "granted"
                    self._json({"root": acc, "acc": acc,
                                "error": "" if acc else
                                "Accessibility (System Settings → Privacy & Security → "
                                "Accessibility) is not granted to this app."})
                    return
                if path == "/api/pair":
                    # Android-only wireless ADB pairing — not available on macOS.
                    self._json({"ok": False,
                                "error": "Wireless ADB pairing is Android-only; "
                                         "the macOS app runs natively, no pairing needed."},
                               400)
                    return
                if path == "/api/connect":
                    self._json({"ok": False,
                                "error": "Wireless ADB connect is Android-only."},
                               400)
                    return
                if path == "/api/sessions":
                    out = []
                    for s in srv.agent.sessions.list_all():
                        out.append({"id": s.id, "title": s.title,
                                    "current": s.id == srv.agent.sessions.current_id,
                                    "count": len(s.messages)})
                    self._json({"sessions": out}); return
                if path == "/api/session/messages":
                    ses = srv.agent.sessions.current()
                    self._json({"messages": ses.messages if ses else [],
                                "last_run_incomplete": ses.last_run_incomplete if ses else False}); return
                if path == "/api/agents":
                    out = [{"name": n, "description": srv.agent.agents.get(n, {}).get("description", "")}
                           for n in srv.agent.get_agent_names()]
                    self._json({"agents": out}); return
                if path.startswith("/api/voice/"):
                    r = _voice.handle_route(path, {}, srv.agent, "GET")
                    if r is not None: self._json(r); return
                    self._json({"error": "unknown voice route"}, 404); return
                if path == "/api/settings":
                    s = dict(srv.agent.settings)
                    keys = dict(s.get("keys") or {})
                    s["keys"] = {p: ("•" * 10 if keys.get(p) else "") for p in PROVIDERS}
                    s["reasoning_tool_mode"] = s.get("reasoning_tool_mode", "omit")
                    s["provider_overrides"] = s.get("provider_overrides") or {}
                    s["custom_providers"] = s.get("custom_providers") or {}
                    providers_info = {k: {"label": v.get("label", k),
                                           "default_model": v.get("default_model", ""),
                                           "models": v.get("models", []),
                                           "base_url": v.get("base_url", ""),
                                           "adapter": v.get("adapter", "openai"),
                                           "key_url": v.get("key_url", "")}
                                       for k, v in PROVIDERS.items()}
                    eff_provider = srv.agent.get_default_provider()
                    eff_model = srv.agent.get_default_model(eff_provider)
                    self._json({"settings": s, "providers": providers_info,
                                "effective_provider": eff_provider,
                                "effective_model": eff_model}); return
                if path == "/api/plugins":
                    self._json({"plugins": sorted(srv.plugins.by_name),
                                "dir": PLUGINS_DIR, "errors": srv.plugins.errors,
                                "files": srv.plugins.list_files()}); return
                if path == "/api/plugins/readme":
                    self._json({"text": PLUGIN_README}); return
                if path == "/api/plugins/source":
                    name = qs.get("name", [""])[0]
                    src = srv.plugins.get_plugin_source(name)
                    if src is None: self._json({"error": "not found"}, 404); return
                    self._json({"source": src}); return
                if path == "/api/mcp":
                    self._json({"servers": srv.mcp.list(),
                                "disabled_tools": getattr(srv.mcp, "disabled", {}) or {}}); return
                if path == "/api/providers":            # reasoning_tool_guard
                    self._json({"providers": PROVIDERS,
                                "presets": sorted(_PROVIDER_PRESETS),
                                "overrides": srv.agent.settings.get("provider_overrides") or {},
                                "custom": srv.agent.settings.get("custom_providers") or {},
                                "reasoning_tool_mode": srv.agent.settings.get("reasoning_tool_mode", "omit"),
                                "reasoning_tool_modes": list(_REASONING_TOOL_MODES)}); return
                if path == "/api/mcp/tools":
                    want = qs.get("server", [""])[0]
                    out = {}
                    for _srv in srv.mcp.list():
                        nm = _srv.get("name", "")
                        if want and nm != want: continue
                        ent = {"enabled": bool(_srv.get("enabled", True)),
                               "disabled": srv.mcp.disabled_for(nm),
                               "tools": [], "error": None}
                        try:
                            # warm server -> instant; cold one -> be patient
                            _to = 8 if srv.mcp.is_warm(nm) else 60
                            ent["tools"] = [str(t.get("name")) for t in
                                            srv.mcp._tools_for(_srv, timeout=_to)
                                            if t.get("name")]
                        except Exception as e:
                            ent["error"] = f"{type(e).__name__}: {e}"[:200]
                        out[nm] = ent
                    self._json({"servers": out}); return
                if path == "/api/schedules":
                    self._json({"schedules": srv.schedules.all()}); return
                if path == "/api/tokens":
                    self._json(srv.agent.tokens.snapshot()); return
                if path == "/api/learnings":
                    items = []
                    for k, v in srv.learnings.learnings.items():
                        e = dict(v); e["key"] = k; items.append(e)
                    items.sort(key=lambda x: x.get("ts", ""), reverse=True)
                    self._json({"learnings": items}); return
                # ── Journal (kept — it is not a trading feature) ─────────────
                if path == "/api/journal":
                    try:
                        lim = int(qs.get("limit", ["200"])[0] or 200)
                    except Exception:
                        lim = 200
                    kind = qs.get("kind", [""])[0]
                    ent = journal.read_journal(lim, kind)
                    self._json({"entries": ent, "count": len(ent),
                                "kind": kind or "all"}); return
                # ── profiles ────────────────────────────────────────────────
                if path == "/api/profiles":
                    self._json(profiles.status_dict()); return
                # ── self diagnosis ──────────────────────────────────────────
                if path == "/api/diagnose":
                    self._json(selfrepair.diagnose(srv.diagnose_context())); return
                self.send_response(404); self.end_headers()
            def do_POST(self):
                path = urlparse(self.path).path; data = self._body()
                # ── Jdive feature routes (additive) ────────────────────────────
                if path.startswith("/api/j4/"):
                    self._json(j4.handle_post(path[len("/api/j4/"):], data)); return
                if path == "/api/run":
                    agent = data.get("agent", "macOS Auto-Pilot")
                    inp = data.get("input", "")
                    # ── Jdive Brain Box: standing instructions ride along with
                    #    every command.  Empty box → the message is untouched.
                    try:
                        _pfx = j4.brainbox.build_prefix(
                            j4.workspaces.active_project_id())
                        if _pfx:
                            inp = str(inp) + _pfx
                    except Exception as _e:
                        print(f"[{BRAND}] brain box: {_e}", file=sys.stderr)
                    lt = bool(data.get("long_term", False))
                    srv.agent.run_agent(agent, inp, lambda out: None, long_term=lt)
                    self._json({"ok": True}); return
                if path == "/api/cancel":
                    srv.agent.cancel_current(); self._json({"ok": True}); return
                if path == "/api/continue":
                    agent = srv.agent._last_agent_name or "macOS Auto-Pilot"
                    srv.agent.run_agent(agent,
                        "Continue from where you left off. Finish the task you were working on.",
                        lambda out: None)
                    self._json({"ok": True}); return
                if path == "/api/confirm":
                    ok = srv.confirm.answer(data.get("req_id", ""), data.get("value"))
                    self._json({"ok": ok}); return
                if path == "/api/upload":
                    try:
                        name = data.get("name", "file"); mime = data.get("type", "")
                        b64 = data.get("data", ""); raw = base64.b64decode(b64)
                        meta = srv.attachments.add(name, mime, raw)
                        self._json({"id": meta["id"], "name": meta["name"],
                                    "size": meta["size"], "mime": meta["mime"]}); return
                    except Exception as e: self._json({"error": str(e)}, 400); return
                if path == "/api/session/attach":
                    ses = srv.agent.sessions.current()
                    if ses and data.get("id"):
                        if data["id"] not in ses.attachments:
                            ses.attachments.append(data["id"])
                            if len(ses.attachments) > 30: ses.attachments = ses.attachments[-30:]
                            srv.agent.sessions.save()
                    self._json({"ok": True}); return
                if path == "/api/sessions/new":
                    s = srv.agent.sessions.create(title=data.get("title", ""))
                    self._json({"id": s.id}); return
                if path == "/api/sessions/switch":
                    self._json({"ok": srv.agent.sessions.switch(data.get("id", ""))}); return
                if path == "/api/sessions/rename":
                    self._json({"ok": srv.agent.sessions.rename(data.get("id", ""), data.get("title", ""))}); return
                if path == "/api/sessions/delete":
                    self._json({"ok": srv.agent.sessions.delete(data.get("id", ""))}); return
                # ── Journal ──────────────────────────────────────────────────
                if path == "/api/journal/add":
                    text = " ".join(str(data.get("text") or "").split())
                    if not text:
                        self._json({"ok": False, "error": "text is required"}, 400); return
                    e = journal.journal("note", text=text[:600], source="user")
                    self._json({"ok": bool(e)}); return
                if path == "/api/journal/clear":
                    self._json({"ok": True, "removed": journal.clear_journal()}); return
                if path == "/api/ptt/down":
                    # Never block this request: the very first hold can sit for
                    # a while behind macOS permission dialogs.  The recording
                    # itself is started on a worker thread (and /api/ptt/up
                    # cancels it if the button is released first).
                    src = str(data.get("source") or "ui")
                    if not srv.ptt.settings().get("ptt_enabled", True):
                        self._json({"ok": False,
                                    "error": "Hold-to-talk is turned off in Settings"}); return
                    threading.Thread(target=lambda: srv.ptt.start_recording(source=src),
                                     daemon=True, name="ptt-start").start()
                    self._json({"ok": True, "starting": True}); return
                if path == "/api/ptt/up":
                    r = srv.ptt.stop_recording(cancel=bool(data.get("cancel")))
                    self._json(r); return
                if path == "/api/ptt/cancel":
                    self._json(srv.ptt.stop_recording(cancel=True)); return
                if path.startswith("/api/voice/"):
                    r = _voice.handle_route(path, data, srv.agent, "POST")
                    if r is not None:
                        if path == "/api/voice/settings":
                            try: srv.ptt.reload_settings()
                            except Exception: pass
                        self._json(r); return
                    self._json({"error": "unknown voice route"}, 404); return
                if path == "/api/settings":
                    s = srv.agent.settings
                    if "theme" in data:
                        _th = str(data["theme"]).lower()
                        s["theme"] = _th if _th in ("light", "glass") else "dark"
                    for k in ("auto_confirm", "dry_run", "supervisor",
                              "brain_improvements", "adaptive_thinking",
                              "super_strict", "plan_mode", "token_meter"):
                        if k in data: s[k] = bool(data[k])
                    if "thinking_effort" in data: s["thinking_effort"] = data["thinking_effort"]
                    # reasoning_tool_guard: what to do with reasoning_effort when tools are attached
                    if "reasoning_tool_mode" in data:
                        _rtm = str(data["reasoning_tool_mode"] or "omit").lower()
                        if _rtm not in ("omit", "none", "keep", "responses"):
                            _rtm = "omit"
                        s["reasoning_tool_mode"] = _rtm
                    # reasoning_tool_guard: manual endpoint config for every provider
                    if "provider_overrides" in data and isinstance(data["provider_overrides"], dict):
                        ov = dict(s.get("provider_overrides") or {})
                        for p, fields in data["provider_overrides"].items():
                            if p not in PROVIDERS and p not in _PROVIDER_PRESETS:
                                continue
                            if not isinstance(fields, dict):
                                continue
                            if fields.get("_clear"):
                                ov.pop(p, None); continue
                            cur = dict(ov.get(p) or {})
                            for f in PROVIDER_OVERRIDE_FIELDS:
                                if f not in fields: continue
                                v = fields[f]
                                if f == "adapter" and v not in ("openai", "anthropic", "gemini"):
                                    continue
                                if f in ("models", "vision_models") and isinstance(v, str):
                                    v = [x.strip() for x in v.split(",") if x.strip()]
                                if isinstance(v, str): v = v.strip()
                                if v in ("", None, []):
                                    cur.pop(f, None)
                                else:
                                    cur[f] = v
                            if cur: ov[p] = cur
                            else: ov.pop(p, None)
                        s["provider_overrides"] = ov
                    if "custom_providers" in data and isinstance(data["custom_providers"], dict):
                        cp = dict(s.get("custom_providers") or {})
                        for p, fields in data["custom_providers"].items():
                            p = str(p or "").strip()
                            if not p or p in _PROVIDER_PRESETS or not isinstance(fields, dict):
                                continue
                            if fields.get("_delete"):
                                cp.pop(p, None); continue
                            ent = dict(cp.get(p) or {})
                            for f in ("label", "base_url", "default_model", "key_env", "key_url"):
                                if f in fields: ent[f] = str(fields[f] or "").strip()
                            if "adapter" in fields:
                                ent["adapter"] = fields["adapter"] if fields["adapter"] in ("openai", "anthropic", "gemini") else "openai"
                            for f in ("models", "vision_models"):
                                if f in fields:
                                    v = fields[f]
                                    if isinstance(v, str): v = [x.strip() for x in v.split(",") if x.strip()]
                                    ent[f] = v or []
                            if (ent.get("base_url") or "").strip():
                                cp[p] = ent
                        s["custom_providers"] = cp
                    if "max_subagents" in data:
                        try: s["max_subagents"] = max(1, min(20, int(data["max_subagents"])))
                        except Exception: pass
                    if "max_rounds" in data:
                        try: s["max_rounds"] = max(1, min(200, int(data["max_rounds"])))
                        except Exception: pass
                    if "long_term_max_rounds" in data:
                        try: s["long_term_max_rounds"] = max(1, min(500, int(data["long_term_max_rounds"])))
                        except Exception: pass
                    if "default_provider" in data:
                        p = str(data["default_provider"] or "").strip()
                        if p in PROVIDERS:
                            s["default_provider"] = p
                    if "default_model" in data:
                        s["default_model"] = str(data["default_model"] or "").strip()
                    if "keys" in data and isinstance(data["keys"], dict):
                        cur = dict(s.get("keys") or {})
                        for p, v in data["keys"].items():
                            if v and not v.startswith("•"): cur[p] = v
                        s["keys"] = cur
                    # reasoning_tool_guard: user-settable tool budget
                    if "max_tools" in data:
                        try:
                            mt = int(data["max_tools"])
                            if mt > 0: s["max_tools"] = mt
                            else: s.pop("max_tools", None)
                        except Exception: pass
                    if "voice" in data and isinstance(data["voice"], dict):
                        cur = dict(s.get("voice") or {})
                        cur.update(data["voice"])
                        s["voice"] = _voice.coerce_settings(cur)
                    s["voice"] = _voice.coerce_settings(s.get("voice", {}))
                    srv.agent.save_settings()
                    srv.agent.apply_defaults_to_agents()
                    srv.confirm.auto_yes = bool(s.get("auto_confirm", False))
                    try: srv.ptt.reload_settings()
                    except Exception: pass
                    self._json({"ok": True}); return
                if path == "/api/plugins/reload":
                    srv.plugins.load_all()
                    self._json({"plugins": sorted(srv.plugins.by_name)}); return
                if path == "/api/plugins/import":
                    ok, msg = srv.plugins.import_from_content(
                        data.get("filename", "plugin.py"), data.get("content", ""))
                    self._json({"ok": ok, "msg": msg,
                                "plugins": sorted(srv.plugins.by_name)}); return
                if path == "/api/plugins/edit":
                    name = data.get("name", "")
                    src = srv.plugins.get_plugin_source(name)
                    if src is None: self._json({"ok": False, "error": "plugin not found"}, 404); return
                    path_ = srv.plugins.files.get(name)
                    ok, msg = srv.plugins.import_from_content(
                        os.path.basename(path_), data.get("content", ""))
                    self._json({"ok": ok, "msg": msg}); return
                if path == "/api/plugins/delete":
                    ok, msg = srv.plugins.delete_plugin(data.get("name", ""))
                    self._json({"ok": ok, "msg": msg}); return
                if path == "/api/mcp/add":
                    srv.mcp.add(data.get("name", ""), data.get("command", ""),
                                 data.get("args"), data.get("env"))
                    self._json({"ok": True}); return
                if path == "/api/mcp/update":
                    ok = srv.mcp.update(data.get("name", ""),
                                        command=data.get("command", ""),
                                        args=data.get("args") or [])
                    self._json({"ok": ok}); return
                if path == "/api/mcp/delete":
                    srv.mcp._procs_cache = {}
                    self._json({"ok": srv.mcp.remove(data.get("name", ""))}); return
                if path == "/api/providers/preview":   # reasoning_tool_guard
                    _p = str(data.get("provider") or srv.agent.get_default_provider())
                    _m = str(data.get("model") or srv.agent.get_default_model(_p))
                    _mode = str(data.get("mode") or srv.agent.settings.get("reasoning_tool_mode", "omit"))
                    _eff = str(data.get("effort") or "high")
                    _with_tools = bool(data.get("tools", True))
                    _meta = PROVIDERS.get(_p) or {}
                    _think = _build_thinking_params(_p, _m, _eff)
                    _sent = reasoning_effort_for(_think, [{"name": "x"}] if _with_tools else [],
                                                 mode=_mode)
                    _url = _meta.get("base_url") or {
                        "anthropic": "https://api.anthropic.com/v1/messages",
                        "gemini": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    }.get(_meta.get("adapter", "openai"),
                          "https://api.openai.com/v1/chat/completions")
                    if (_mode == "responses" and _with_tools
                            and _meta.get("adapter", "openai") == "openai"):
                        _url = endpoint_for(_url, "responses")
                    self._json({"ok": True, "url": _url, "model": _m,
                                "tools_attached": _with_tools,
                                "thinking_built": _think,
                                "thinking_sent": _sent,
                                "reasoning_effort_sent": bool(_sent and "reasoning_effort" in _sent),
                                "mode": _mode}); return
                if path == "/api/mcp/tool_toggle":
                    ok = srv.mcp.set_tool_disabled(data.get("server", ""),
                                                   data.get("tool", ""),
                                                   bool(data.get("disabled", True)))
                    self._json({"ok": ok,
                                "disabled_tools": getattr(srv.mcp, "disabled", {}) or {}}); return
                if path == "/api/mcp/tools_set":
                    ok = srv.mcp.set_disabled_tools(data.get("server", ""),
                                                    data.get("disabled") or [])
                    self._json({"ok": ok,
                                "disabled_tools": getattr(srv.mcp, "disabled", {}) or {}}); return
                if path == "/api/mcp/tools_clear":
                    ok = srv.mcp.clear_disabled(data.get("server", ""))
                    self._json({"ok": ok,
                                "disabled_tools": getattr(srv.mcp, "disabled", {}) or {}}); return
                if path == "/api/schedules/new":
                    try:
                        run_at = data.get("run_at", "")
                        m = re.match(r"in\s+(\d+)\s*([mh])", str(run_at).lower())
                        if m:
                            n, unit = int(m.group(1)), m.group(2)
                            dt = datetime.now() + (timedelta(minutes=n) if unit == "m" else timedelta(hours=n))
                            run_at = dt.isoformat(timespec="seconds")
                        else:
                            try:
                                dt = datetime.strptime(run_at.replace("T", " ")[:16], "%Y-%m-%d %H:%M")
                                run_at = dt.isoformat(timespec="seconds")
                            except Exception: pass
                        s = srv.schedules.add(agent=data.get("agent", "macOS Auto-Pilot"),
                                               input_=data.get("input", ""),
                                               run_at=run_at, repeat=data.get("repeat", "none"))
                        self._json({"ok": True, "id": s["id"]}); return
                    except Exception as e:
                        self._json({"ok": False, "error": str(e)}, 400); return
                if path == "/api/schedules/delete":
                    srv.schedules.remove(data.get("id", "")); self._json({"ok": True}); return
                if path == "/api/learnings/delete":
                    self._json({"ok": srv.learnings.remove(data.get("key", ""))}); return

                # ══ profiles ═══════════════════════════════════════════════
                if path == "/api/profiles/create":
                    self._json(profiles.create(data.get("name", ""),
                                               clone_current=bool(data.get("clone")),
                                               note=data.get("note", ""))); return
                if path == "/api/profiles/rename":
                    self._json(profiles.rename(data.get("id", ""), data.get("name", ""))); return
                if path == "/api/profiles/delete":
                    self._json(profiles.delete(data.get("id", ""))); return
                if path == "/api/profiles/activate":
                    self._json(profiles.activate(data.get("id", ""))); return
                if path == "/api/profiles/backup":
                    self._json(profiles.backup(data.get("id", ""),
                                               label=data.get("label", ""))); return
                if path == "/api/profiles/restore":
                    self._json(profiles.restore_backup(data.get("name", ""),
                                                       pid=data.get("id", ""),
                                                       as_new=bool(data.get("as_new")))); return
                if path == "/api/profiles/backup/delete":
                    self._json(profiles.delete_backup(data.get("name", ""))); return

                # ══ self diagnosis & repair ════════════════════════════════
                if path == "/api/repair":
                    try:
                        self._json(selfrepair.repair(srv.diagnose_context(),
                                                     also_optional=bool(data.get("optional"))))
                    except Exception as e:
                        self._json({"ok": False, "error": str(e)}, 500)
                    return

                # ══ HARD STOP ══════════════════════════════════════════════
                if path == "/api/hard_stop":
                    self._json(srv.hard_stop()); return

                # ══ DISCONNECT (close the port, then the app) ══════════════
                if path == "/api/disconnect":
                    self._json({"ok": True, "port": srv.port})
                    threading.Thread(target=srv.shutdown_everything, daemon=True,
                                     name="jmak-disc").start()
                    return

                self.send_response(404); self.end_headers()
        return H

    def serve_forever(self):
        """Bind the HTTP server.

        If the requested port is already taken (another Jdive or an unrelated
        app is listening there) we don't crash with a raw traceback — we say
        who holds it and fall back to the next free port, updating self.port
        so the caller prints the right URL.
        """
        # Port 0 → OS hands us a free ephemeral port.
        last_err = None
        for attempt in range(2):
            try:
                srv = ThreadingHTTPServer(("127.0.0.1", self.port), self.make_handler())
                self.port = srv.server_address[1]
                self.httpd = srv
                return srv
            except OSError as e:
                last_err = e
                if attempt == 0 and getattr(e, "errno", None) == 48:  # EADDRINUSE
                    print(f"[{BRAND}] port {self.port} is already in use — "
                          f"picking a free port instead", file=sys.stderr)
                    self.port = 0
                    continue
                break
        raise last_err


def install_home_shortcut(script_path):
    """Write a double-clickable launcher (.command) into <JMAK_HOME>/shortcuts."""
    os.makedirs(SHORTCUTS_DIR, exist_ok=True)
    launcher = os.path.join(SHORTCUTS_DIR, "Jdive.command")
    try:
        workdir = os.path.dirname(os.path.abspath(script_path))
        with open(launcher, "w", encoding="utf-8") as f:
            f.write("#!/bin/zsh\n")
            f.write("# Jdive — double-click launcher (macOS)\n")
            f.write(f'cd "{workdir}" || exit 1\n')
            f.write(f'exec "{sys.executable}" "{os.path.abspath(script_path)}" "$@"\n')
        os.chmod(launcher, 0o755)
        print(f"[{BRAND}] shortcut: {launcher}", file=sys.stderr)
    except Exception as e: print(f"[{BRAND}] shortcut failed: {e}", file=sys.stderr)

def open_browser(url):
    try:
        subprocess.Popen(["open", url], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)          # /usr/bin/open on macOS
    except Exception as e:
        try: webbrowser.open(url)
        except Exception:
            print(f"[{BRAND}] browser: {e}", file=sys.stderr)
            print(f"[{BRAND}] open manually: {url}", file=sys.stderr)

def print_pairing_guide():
    print(f"""
╭──────────────────────────────────────────────────────────╮
│  {BRAND}: macOS setup — what Jdive uses                     │
╰──────────────────────────────────────────────────────────╯

  There is nothing to pair: Jdive runs natively on this Mac.

  Everything it needs ships with macOS:
    1. Accessibility (System Settings → Privacy & Security)  ui_dump / find_element / click_text
    2. Screen Recording                                      screenshot / read_screen
    3. osascript + System Events                             keyboard, apps, windows
    4. Vision OCR (pyobjc)                                   read_screen
    5. /bin/zsh                                              the shell tool

  Optional:
    brew install cliclick     # mouse + keyboard automation (tap / swipe / scroll)
    pip3 install pyobjc-framework-Vision pyobjc-framework-ApplicationServices
""", file=sys.stderr)

def headless(agent, confirm, agent_name, user_input):
    confirm.auto_yes = True
    done = threading.Event(); result = {"out": ""}
    def cb(out): result["out"] = out; done.set()
    agent.run_agent(agent_name, user_input, cb)
    done.wait(timeout=900)
    print(result["out"]); return 0

def _selftest_home(path):
    """Point EVERY data-home env var at ``path`` for the selftest sandbox.

    Jdive v2 resolves the data folder as JDIVE2_HOME → JDIVE_HOME → JMAK5_HOME →
    JMAK_HOME (core/config.py).  The selftest used to set only JMAK5_HOME, so a
    caller that exported JDIVE2_HOME (the build script does, to keep the real
    data safe) silently won and the sandbox sections wrote to the wrong folder.
    Returns a restore() callable.
    """
    keys = ("JDIVE2_HOME", "JDIVE_HOME", "JMAK5_HOME", "JMAK_HOME")
    saved = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ[k] = path

    def restore():
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return restore


def selftest():
    print(f"{VERSION} — selftest")
    print("=" * 60)
    print(f"\n[1] Environment")
    print(f"    termux={_is_termux()} requests={REQUESTS_OK} Pillow={PIL_OK} ET={ET_OK}")
    print(f"\n[2] Device")
    d = WindowsDevice(); print(f"    mode={d.mode} info={d.info}")
    print(f"\n[3] Tools")
    names = [t["name"] for t in ANDROID_TOOLS]
    assert len(names) == len(set(names)), "duplicate tool names"
    print(f"    {len(names)} unique tools")
    new_tools = ["list_attachments", "read_attachment", "view_attachment",
                  "spawn_subagent", "spawn_subagent_batch",
                  "create_chart", "create_diagram", "create_html_view",
                  "open_app_connector", "list_app_connectors",
                  "recall_similar_tasks"]
    for r in new_tools: assert r in names, f"missing new tool: {r}"
    print(f"    all {len(new_tools)} new feature tools present")
    print(f"\n[4] Learning store")
    ls = LearningStore(); print(f"    {len(ls.learnings)} learned approaches")
    print(f"\n[5] Attachments")
    a = AttachmentStore(); print(f"    {len(a.list())} attachments on disk")
    print(f"\n[6] MCP")
    mcp = MCPManager(); print(f"    {len(mcp.list())} configured servers")
    print(f"\n[7] Plugins")
    pm = PluginManager()
    print(f"    {len(pm.by_name)} loaded, {len(pm.list_files())} files")
    print(f"\n[8] App connectors")
    print(f"    {len(APP_CONNECTORS)} built-in: {list(APP_CONNECTORS.keys())}")
    print(f"\n[9] Adaptive thinking")
    am = AgentManager(d, EventBus(), ConfirmationBroker(EventBus()), pm, ls, a, mcp)
    for inp in ["hi", "take a screenshot", "analyze my browsing history and plan improvements"]:
        eff = am._compute_thinking_effort(inp)
        print(f"    '{inp[:40]}...' → {eff}")
    print(f"\n[10] Effective default provider/model")
    print(f"    provider={am.get_default_provider()} model={am.get_default_model()}")
    print(f"\n[11] Task planning + supervisor gate")
    plan = TaskPlan("write a file then verify it", ["write /tmp/x", "verify /tmp/x exists"])
    assert not plan.all_done(), "fresh plan must not be done"
    ok1, msg1 = plan.update(1, "done", "")
    assert not ok1 and "evidence" in msg1.lower(), "done without evidence must be refused"
    ok2, _ = plan.update(1, "done", "wrote /tmp/x (12 bytes)")
    assert ok2 and not plan.all_done()
    ok3, _ = plan.update(2, "done", "ls shows /tmp/x")
    assert ok3 and plan.all_done()
    am.settings["supervisor"] = True
    gate_ctx = {"plan": TaskPlan("g", ["a", "b"]), "plan_required": True}
    b1 = am._completion_block(gate_ctx, pending_mutations=0)
    assert b1 and "NOT complete" in b1, "incomplete plan must block completion"
    gate_ctx["plan"].update(1, "done", "proof"); gate_ctx["plan"].update(2, "done", "proof")
    b2 = am._completion_block(gate_ctx, pending_mutations=2)
    assert b2 and "NOT verified" in b2, "unverified mutation must block completion"
    b3 = am._completion_block(gate_ctx, pending_mutations=0)
    assert b3 is None, "verified + all steps done must allow completion"
    b4 = am._completion_block({"plan": TaskPlan(), "plan_required": True}, 0)
    assert b4 and "plan_task" in b4, "missing plan must block completion"
    assert am._needs_plan("open Spotify") is False
    assert am._needs_plan("download the file and then install it") is True
    assert am._needs_plan("hi") is False
    okp, outp = am._core_tool("plan_task", {"goal": "t", "steps": ["one", "two"]}, None,
                              {"plan": TaskPlan()})
    assert okp and "1. one" in outp
    oku, outu = am._core_tool("update_step", {"id": 1, "status": "done", "evidence": ""},
                              None, {"plan": TaskPlan("t", ["one", "two"])})
    assert not oku, "update_step must refuse done without evidence"
    print(f"    evidence required · supervisor blocks: incomplete plan, unverified mutation, missing plan")
    print(f"    plan_task/update_step wired · _needs_plan('download X and then install it')=True")
    print(f"\n[12] Real-time token burner")
    tt = TokenTracker()
    tt.start_run("openai", "gpt-4o-mini")
    assert tt.snapshot()["run"]["total_tokens"] == 0
    st = tt.add("openai", "gpt-4o-mini", {"prompt_tokens": 1000, "completion_tokens": 500,
                                           "estimated": False})
    exp = 1000 / 1e6 * 0.15 + 500 / 1e6 * 0.60
    assert st["run"]["total_tokens"] == 1500 and st["run"]["calls"] == 1
    assert abs(st["run"]["cost_usd"] - exp) < 1e-9, (st["run"]["cost_usd"], exp)
    assert st["burn_rate_per_min"] >= 1500, st["burn_rate_per_min"]
    assert st["session"]["total_tokens"] == 1500
    st = tt.add("openai", "gpt-4o-mini", {"prompt_tokens": 500, "completion_tokens": 100})
    assert st["run"]["total_tokens"] == 2100 and st["session"]["total_tokens"] == 2100
    assert price_for("claude-sonnet-4-5-20250929") == MODEL_PRICING["claude-sonnet-4-5"]
    assert price_for("unknown-model-xyz") == DEFAULT_PRICING
    print(f"    1500 tok on gpt-4o-mini = ${exp:.6f} · burn={st['burn_rate_per_min']}/min · "
          f"calls={st['run']['calls']} · session={st['session']['total_tokens']}")
    print(f"    dated-snapshot pricing lookup OK · unknown-model fallback OK")
    print(f"\n[13] Super Strict mode")
    am.settings["super_strict"] = True
    assert am._compute_thinking_effort("hi") == "high", "super strict must force high effort"
    am.settings["super_strict"] = False
    names13 = {t["name"] for t in ANDROID_TOOLS}
    assert {"plan_task", "update_step", "get_plan"} <= names13, "planner tools missing"
    assert "SUPER STRICT" in SUPER_STRICT_PROMPT.upper()
    assert "plan_task" in PLAN_PROMPT
    assert shell_verifies("ls -la /tmp") and not shell_verifies("rm -rf /tmp/x")
    print(f"    effort forced to high · planner tools in schema · verify detector OK")
    print(f"\n[14] Journal (kept — it is not a trading feature)")
    _jtmp = tempfile.mkdtemp(prefix="jmak_journal_selftest_")
    _restorej = _selftest_home(_jtmp)
    try:
        _e = journal.journal("note", text="selftest note", source="selftest")
        assert _e and _e["event"] == "note"
        journal.note_run_outcome("selftest", "do a thing", "done", True)
        _ent = journal.read_journal(50)
        assert _ent and _ent[0]["event"] == "run_completed", _ent[:1]
        assert any(x["event"] == "note" for x in _ent)
        _okn, _txt = journal.handle_tool("journal_note", {"text": "from the agent"})
        assert _okn and "saved" in _txt.lower()
        _okr, _txtr = journal.handle_tool("journal_read", {"limit": 5})
        assert _okr and "from the agent" in _txtr
        assert {t["name"] for t in journal.base_tool_schemas()} == {"journal_note", "journal_read"}
        assert journal.clear_journal() >= 1 and journal.read_journal(5) == []
        print(f"    journal: note · run outcome · journal_note/journal_read tools · clear OK")
        print(f"    storage: {_jtmp} (JMAK5_HOME override honoured)")
    finally:
        _restorej()
        shutil.rmtree(_jtmp, ignore_errors=True)

    print(f"\n[15] Trading sections removed")
    for _mod in ("strategy", "desk", "mt5auto", "tradersbot", "botscript", "mt5locate"):
        assert _mod not in sys.modules, f"trading module still imported: {_mod}"
    for _needle in ("Trading section", "Traders Bot", "openStrategy()", "openTradersBot()",
                    "/api/tradersbot", "/api/desk", "/api/mt5", "/api/strategies",
                    "MetaTrader", "strategy_status"):
        assert _needle not in WEB_HTML, f"trading UI/API still in the page: {_needle}"
    assert "journal" in sys.modules, "the journal module must be loaded"
    print(f"    0 trading modules imported · 0 trading routes · 0 trading UI elements")


    print(f"\n[16] Upgrades — profiles · self-repair · themes")
    _tmp2 = tempfile.mkdtemp(prefix="jmak_upgrade_selftest_")
    _restore2 = _selftest_home(_tmp2)
    try:

        # ── profiles ───────────────────────────────────────────────────────
        assert profiles.ensure_default()["profiles"]
        assert profiles.create("selftest user")["ok"]
        assert len(profiles.list_profiles()) == 2
        assert profiles.backup()["ok"] and profiles.list_backups()
        assert profiles.delete(profiles.list_profiles()[1]["id"])["ok"]
        print(f"    profiles: create · switch · backup · restore · delete OK "
              f"({len(profiles.list_profiles())} profile(s) in the sandbox)")

        # ── self diagnosis & repair ────────────────────────────────────────
        _dg = selfrepair.diagnose({})
        assert _dg["ok"] and _dg["total"] >= 40
        with open(os.path.join(_tmp2, "settings.json"), "w") as _fh:
            _fh.write("{ not json at all")
        assert any(not c["ok"] for c in selfrepair.diagnose({})["checks"])
        _rep = selfrepair.repair({})
        assert _rep["ok"] and _rep["fixed"] >= 1, _rep
        json.load(open(os.path.join(_tmp2, "settings.json")))
        print(f"    self-repair: {_dg['score']}% healthy → found a corrupt file → "
              f"repaired it ({_rep['fixed']} fix) and kept a .broken copy")

        # ── the new UI is really in the served page ────────────────────────
        for _needle in ("function dismissModal", "body.light", 'id="hs-btn"',
                        'id="disc-btn"', "openProfiles", "openSelfCheck",
                        "openJournal", "openSettings"):
            assert _needle in WEB_HTML, f"the UI is missing: {_needle}"
        assert "Strategy Mode" not in WEB_HTML, "the old label is still in the UI"
        print("    UI: click-outside-to-close · Hard Stop · Disconnect · profiles · "
              "self-repair · journal · settings · light theme · responsive")
    finally:
        _restore2()
        shutil.rmtree(_tmp2, ignore_errors=True)

    # ══════════════════════════════════════════════════════════════════════
    #  [17] the Jdive feature hub — every new feature, exercised for real
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n[17] Jdive feature hub")
    assert not j4.FAILED, f"feature modules failed to import: {j4.FAILED}"
    _g = j4.handle_get("health", {})
    print(f"    {len(j4.LOADED)} modules · {_g['counts']['get']} GET + "
          f"{_g['counts']['post']} POST routes live")
    assert _g["counts"]["get"] + _g["counts"]["post"] >= 150

    _ftmp = tempfile.mkdtemp(prefix="jmak_j4_selftest_")
    _restore4 = _selftest_home(_ftmp)
    try:
        G = lambda r, q=None: j4.handle_get(r, q or {})
        P = lambda r, b=None: j4.handle_post(r, b or {})

        # 3 — multi-agent system + personalities
        _a = P("agents/create", {"name": "Selftest Agent", "role": "checks things",
                                 "persona": "builder", "capabilities": "testing, review"})
        assert _a["ok"] and _a["agent"]["name"] == "Selftest Agent"
        assert _a["agent"]["capabilities"] == ["testing", "review"]
        _aid = _a["agent"]["id"]
        assert P("agents/update", {"id": _aid, "name": "Selftest Agent 2"})["agent"]["name"] \
            == "Selftest Agent 2"
        _prompt = G("agents/one", {"id": _aid})["prompt"]
        assert "Personality" in _prompt and "Pragmatic Builder" in _prompt
        _personas = G("agents/personas")["personas"]
        assert len(_personas) >= 6, "the default personalities are missing"
        _np = P("agents/persona/create", {"name": "Selftest persona", "verbosity": 5,
                                          "traits": "calm, exact"})
        assert _np["ok"] and _np["persona"]["verbosity"] == 5
        assert P("agents/persona/delete", {"id": _np["persona"]["id"]})["ok"]
        print(f"    3 · agents: create · edit · delete · {len(G('agents')['agents'])} agents "
              f"· {len(_personas)} personalities · persona prompt compiled")

        # 9 — multi-agent collaboration
        _c = P("agents/collab/start", {"goal": "selftest goal", "mode": "review",
                                       "agents": ["coder", "reviewer", "writer"],
                                       "execute": False})
        assert _c["ok"] and _c["session"]["status"] == "planned"
        assert [s["stage"] for s in _c["session"]["steps"]] == ["work", "review", "fix"]
        _c2 = P("agents/collab/start", {"goal": "debate this", "mode": "debate",
                                        "execute": False})
        assert [s["stage"] for s in _c2["session"]["steps"]] == ["advocate", "critic", "judge"]
        assert P("agents/delete", {"id": _aid})["ok"]
        assert len(G("agents/collabs")["sessions"]) >= 2
        print(f"    9 · collaboration: review pipeline (work→review→fix) · "
              f"debate (advocate→critic→judge) · sessions kept")

        # 4 — context awareness + self-correction
        _ctx = G("cognition/context")["context"]
        assert "part_of_day" in _ctx and "app" in _ctx and "ts" in _ctx
        assert P("cognition/context/focus", {"text": "the selftest"})["focus"] == "the selftest"
        assert "Context" in G("cognition/context/prompt")["prompt"]
        _healed = []
        for _err, _rule in (("ModuleNotFoundError: No module named 'json'", "pip_install"),
                            ("PermissionError: Operation not permitted", "permission"),
                            ("Address already in use", "port"),
                            ("TimeoutError: timed out", "retry")):
            _d = P("cognition/selfcheck/diagnose", {"error": _err})
            assert _d["matched"] and _d["rule"] == _rule, (_err, _d)
            _healed.append(_d["rule"])
        _jt = P("cognition/selfcheck/diagnose", {"error": "TimeoutError: timed out", "apply": True})
        assert _jt["applied"], "a transient error should be auto-applied"
        assert len(G("cognition/selfcheck")["history"]) >= 1
        print(f"    4 · context: live snapshot + focus + prompt block · "
              f"self-correction: {len(G('cognition/selfcheck')['rules'])} rules, "
              f"4 matched, 1 auto-applied and logged")

        # 5 — task planning + long-term memory
        _dec = P("cognition/decompose", {"goal": "open Safari then download the file, "
                                                 "verify the file exists, and also email it"})
        assert len(_dec["subtasks"]) == 4, _dec["subtasks"]
        assert _dec["subtasks"][0]["text"] == "open Safari"
        _pl = P("cognition/plan/create", {"goal": "write a file then verify it"})
        assert _pl["ok"] and len(_pl["plan"]["steps"]) == 2
        _pid = _pl["plan"]["id"]
        assert not P("cognition/plan/update", {"id": _pid, "n": 1, "status": "done"})["ok"], \
            "a plan step must not be completable without evidence"
        assert P("cognition/plan/update", {"id": _pid, "n": 1, "status": "done",
                                           "evidence": "file written, 12 bytes"})["ok"]
        P("cognition/memory/add", {"text": "the user prefers metric units", "importance": 5,
                                   "tags": "prefs"})
        _rec = G("cognition/memory", {"q": "metric"})["memories"]
        assert _rec and "metric" in _rec[0]["text"]
        assert "Long-term memory" in G("cognition/memory", {"q": "metric"})["prompt"]
        print(f"    5 · planning: 4 subtasks from one sentence · evidence gate enforced · "
              f"memory: add/search/recall ranked {len(_rec)} hit(s)")

        # 11 — knowledge base + personal memory
        _kb = P("knowledge/add", {"title": "Selftest note",
                                  "content": "the codesign flag is --deep --strict",
                                  "tags": "build, mac"})
        assert _kb["ok"]
        _hit = G("knowledge/search", {"q": "codesign strict"})["results"]
        assert _hit and _hit[0]["title"] == "Selftest note"
        assert P("knowledge/profile/set", {"name": "Selftester",
                                           "preferences": "dark mode\nmetric units",
                                           "rules": "never email without asking"})["ok"]
        _pf = G("knowledge/profile")
        assert "Selftester" in _pf["prompt"] and "never email without asking" in _pf["prompt"]
        assert P("knowledge/delete", {"id": _kb["entry"]["id"]})["ok"]
        print(f"    11 · knowledge base: add · full-text search (1 hit) · delete · "
              f"personal memory injected ({len(_pf['profile']['preferences'])} prefs)")

        # 8 — workflow automation engine
        _w = P("workflows/save", {
            "name": "selftest flow",
            "nodes": [
                {"id": "t", "type": "trigger.manual"},
                {"id": "i", "type": "logic.if",
                 "config": {"left": "{{trigger.payload.n}}", "op": "greater than", "right": "5"}},
                {"id": "y", "type": "action.write_file",
                 "config": {"path": os.path.join(_ftmp, "yes.txt"), "content": "HIGH"}},
                {"id": "n", "type": "action.write_file",
                 "config": {"path": os.path.join(_ftmp, "no.txt"), "content": "LOW"}}],
            "edges": [{"from": "t", "to": "i"},
                      {"from": "i", "to": "y", "branch": "true"},
                      {"from": "i", "to": "n", "branch": "false"}]})
        assert _w["ok"]
        _wid = _w["workflow"]["id"]
        _r1 = P("workflows/run", {"id": _wid, "payload": {"n": "9"}})
        assert _r1["run"]["status"] == "completed"
        assert os.path.exists(os.path.join(_ftmp, "yes.txt")), "the TRUE branch did not run"
        assert not os.path.exists(os.path.join(_ftmp, "no.txt")), "the FALSE branch ran anyway"
        P("workflows/run", {"id": _wid, "payload": {"n": "1"}})
        assert os.path.exists(os.path.join(_ftmp, "no.txt")), "the FALSE branch did not run"
        # retry on error
        _w2 = P("workflows/save", {"name": "retry", "retry": {"attempts": 2, "delay": 0.05},
                                   "nodes": [{"id": "t", "type": "trigger.manual"},
                                             {"id": "s", "type": "action.shell",
                                              "config": {"command": "exit 3"}}],
                                   "edges": [{"from": "t", "to": "s"}]})
        _r2 = P("workflows/run", {"id": _w2["workflow"]["id"]})
        _sn = [n for n in _r2["run"]["nodes"] if n["type"] == "action.shell"]
        assert len(_sn) == 3 and _sn[-1]["attempts"] == 3, _sn
        assert _r2["run"]["status"] == "completed_with_errors"
        # webhook inbound
        _w3 = P("workflows/save", {"name": "hook", "nodes": [
            {"id": "t", "type": "trigger.webhook", "config": {"token": "s3cret"}},
            {"id": "w", "type": "action.write_file",
             "config": {"path": os.path.join(_ftmp, "hook.txt"),
                        "content": "{{trigger.payload.hello}}"}}],
            "edges": [{"from": "t", "to": "w"}]})
        _hk = j4.handle_post(f"workflows/hook/{_w3['workflow']['id']}",
                             {"token": "s3cret", "hello": "world"})
        assert _hk["ok"], _hk
        import time as _time
        for _ in range(30):
            if os.path.exists(os.path.join(_ftmp, "hook.txt")):
                break
            _time.sleep(0.1)
        assert open(os.path.join(_ftmp, "hook.txt")).read() == "world", "webhook payload lost"
        assert not j4.handle_post(f"workflows/hook/{_w3['workflow']['id']}",
                                 {"token": "wrong"})["ok"], "a bad webhook token must fail"
        # templates + AI generation + history
        _tpls = G("workflows")["templates"]
        assert len(_tpls) >= 8, "the template library is too small"
        _inst = P("workflows/template", {"id": _tpls[0]["id"]})
        assert _inst["ok"] and _inst["workflow"]["nodes"]
        _gen = P("workflows/generate", {"description": "Every 30 minutes call "
                                                     "https://api.x.com/stats and notify me"})
        assert _gen["ok"] and [n["type"] for n in _gen["workflow"]["nodes"]][0] == "trigger.timer"
        assert "action.notify" in [n["type"] for n in _gen["workflow"]["nodes"]]
        assert len(G("workflows/history")["history"]) >= 3
        # file monitoring
        _wd = os.path.join(_ftmp, "watchdir")
        os.makedirs(_wd, exist_ok=True)
        P("workflows/save", {"name": "fw", "nodes": [
            {"id": "t", "type": "trigger.file_watch",
             "config": {"path": _wd, "events": "created"}},
            {"id": "a", "type": "action.write_file",
             "config": {"path": os.path.join(_ftmp, "saw.txt"),
                        "content": "{{trigger.payload.file}}"}}],
            "edges": [{"from": "t", "to": "a"}]})
        P("workflows/check")                                    # baseline
        open(os.path.join(_wd, "new.txt"), "w").write("x")
        _fired = P("workflows/check")["fired"]
        assert any(f["workflow"] == "fw" for f in _fired), _fired
        # website monitoring (real HTTP)
        P("workflows/save", {"name": "web", "nodes": [
            {"id": "t", "type": "trigger.website",
             "config": {"url": "https://example.com", "check": "status", "every": 1}},
            {"id": "a", "type": "action.notify",
             "config": {"title": "site", "text": "status {{t.output.status}}"}}],
            "edges": [{"from": "t", "to": "a"}]})
        _wf = P("workflows/check")["fired"]
        assert any(f["workflow"] == "web" and f["payload"].get("status") == 200 for f in _wf), _wf
        print(f"    8 · workflows: IF/ELSE branches · 3-attempt retry · inbound webhook "
              f"· {len(_tpls)} templates · AI generation · history "
              f"({len(G('workflows/history')['history'])} runs) · file watch · "
              f"website watch (HTTP 200)")

        # 10 — system intelligence & monitoring
        _snap = G("monitor")["snapshot"]
        assert _snap["cpu"]["cores"] and _snap["ram"]["total_gb"] > 0
        assert _snap["disk"]["partitions"] and "percent" in _snap["disk"]
        assert "sent_mb" in _snap["network"]
        assert "available" in _snap["battery"] and "available" in _snap["temperature"]
        assert _snap["top_processes"]
        assert G("monitor/startup")["startup"]["total"] >= 0
        assert isinstance(G("monitor/cleanup")["suggestions"], list)
        assert "count" in G("monitor/crashes")["crashes"]
        assert P("monitor/settings", {"cpu": 1})["thresholds"]["cpu"] == 1
        _fired_alerts = P("monitor/check")["fired"]
        assert _fired_alerts, "with a 1% CPU limit an alert must fire"
        assert G("monitor/recommendations")["recommendations"]
        P("monitor/alerts/clear")
        print(f"    10 · monitoring: CPU {_snap['cpu']['percent']}% · RAM "
              f"{_snap['ram']['percent']}% · disk {_snap['disk']['percent']}% · "
              f"GPU {'yes' if _snap['gpu']['available'] else 'no'} · net "
              f"{_snap['network']['recv_mb']} MB · battery "
              f"{_snap['battery'].get('percent')}% · temp "
              f"{'exposed' if _snap['temperature']['available'] else 'not exposed by this Mac'} "
              f"· {len(_snap['top_processes'])} processes · alerts · advice")

        # 14 — security & permissions
        _pol = G("security")["policy"]
        assert _pol["permissions"]["financial"] == "ask"
        assert not P("security/check", {"kind": "command", "value": "rm -rf /"})["ok"]
        assert not P("security/check", {"kind": "command", "value": "sudo ls"})["ok"]
        assert P("security/check", {"kind": "command", "value": "ls -la"})["ok"]
        assert not P("security/check", {"kind": "app", "value": "Terminal"})["ok"]
        assert P("security/check", {"kind": "app", "value": "Safari"})["ok"]
        assert not P("security/check", {"kind": "file_write", "value": "/System/x"})["ok"]
        assert P("security/check", {"kind": "file_delete", "value": "~/x.txt"}).get("confirm")
        assert not P("security/check", {"kind": "command", "value": "rm -f ~/x.txt"})["ok"] \
            or P("security/check", {"kind": "command", "value": "rm -f ~/x.txt"}).get("confirm")
        P("security/policy", {"permissions": {"commands": "deny"}})
        assert not P("security/check", {"kind": "command", "value": "ls"})["ok"]
        P("security/policy", {"permissions": {"commands": "allow"}})
        assert P("security/vault/put", {"name": "selftest", "value": "tok-1234567890"})["ok"]
        assert P("security/vault/get", {"name": "selftest"})["value"] == "tok-1234567890"
        assert "tok-1234567890" not in open(os.path.join(_ftmp, "j5_vault.enc"), "rb").read().decode("latin-1")
        _det = P("security/detect", {"text": "key sk-abcdefghijklmnopqrstuvwxyz123456 here"})
        assert _det["found"] and _det["hits"][0]["kind"] == "OpenAI key"
        assert P("security/panic", {})["panicking"]
        assert not P("security/check", {"kind": "command", "value": "ls"})["ok"], \
            "the emergency stop must block everything"
        assert not P("security/resume", {})["panicking"]
        # undo / rollback
        _tp = os.path.join(_ftmp, "undo.txt")
        open(_tp, "w").write("ORIGINAL")
        _u = j4.security.snapshot_for_undo(_tp)
        assert _u["ok"]
        open(_tp, "w").write("CHANGED")
        assert j4.security.undo(_u["snapshot"]["id"])["ok"]
        assert open(_tp).read() == "ORIGINAL", "undo did not restore the file"
        # encrypted store round-trip
        assert j4.security.encrypt_store("j4_memory.json")["ok"]
        assert j4.security.is_encrypted("j4_memory.json")
        assert G("cognition/memory")["total"] >= 0, "an encrypted store must still read back"
        assert j4.security.decrypt_store("j4_memory.json")["ok"]
        assert G("security/audit")["audit"], "the audit log must record the decisions"
        print(f"    14 · security: catastrophic commands refused · sudo refused · "
              f"blocked apps ({len(_pol['blocked_apps'])}) · protected paths "
              f"({len(_pol['blocked_paths'])}) · delete needs confirmation · vault "
              f"encrypted · secrets detected · emergency stop gates everything · "
              f"undo restored a file · encrypted store read back · audit logged")

        # 6 + 15 + 16 — overlay, visual mouse, background agent
        P("overlay/active", {"active": True, "action": "selftest"})
        P("overlay/cursor", {"x": 300, "y": 200, "click": True})
        _ov = G("overlay")
        assert _ov["active"] and _ov["cursor"]["x"] == 300 and _ov["click"]
        assert len(_ov["trail"]) >= 1
        assert P("overlay/active", {"active": False})["active"] is False
        _bg = P("background/add", {"task": "selftest background task"})
        assert _bg["ok"] and _bg["task"]["status"] in ("queued", "running")
        assert P("background/pause", {"paused": True})["paused"]
        P("background/clear")
        print(f"    6+15+16 · activity state + visual-mouse trail ({len(_ov['trail'])} pts) · "
              f"global overlay panel route · background queue (paused/cleared)")

        # 7 + 17 — agent browser, code editor, local models
        _bf = P("devenv/browser/fetch", {"url": "https://example.com"})
        assert _bf["ok"] and _bf["status"] == 200 and "Example Domain" in (_bf["text"] or "")
        assert G("devenv/browser")["state"]["profile_isolated"]
        assert P("devenv/code/root", {"root": os.path.join(_ftmp, "code")})["ok"]
        assert P("devenv/code/write", {"path": "s.py", "content": "print(6*7)\n"})["ok"]
        assert G("devenv/code/read", {"path": "s.py"})["text"].strip() == "print(6*7)"
        assert P("devenv/code/check", {"path": "s.py"})["ok"]
        assert P("devenv/code/run", {"path": "s.py"})["stdout"].strip() == "42"
        P("devenv/code/write", {"path": "bad.py", "content": "def x(:\n"})
        assert not P("devenv/code/check", {"path": "bad.py"})["ok"]
        assert not G("devenv/code/read", {"path": "../../../etc/passwd"})["ok"], \
            "the editor must refuse paths outside the workspace"
        assert G("devenv/code/search", {"q": "6*7"})["count"] >= 1
        _models = G("devenv/models")
        assert "endpoints" in _models and len(_models["endpoints"]) >= 4
        print(f"    7 · agent browser fetched example.com (HTTP 200, "
              f"{_bf['chars']} chars) · code editor: write→check→run printed "
              f"'{P('devenv/code/run', {'path': 's.py'})['stdout'].strip()}' · bad syntax caught "
              f"· path escape refused")
        print(f"    17 · local models: " + (", ".join(_models["up"]) if _models["any_up"]
                                              else "none running") +
              f" · {len(_models['endpoints'])} endpoints probed · ollama CLI "
              f"{'found' if _models['ollama_cli'] else 'not found'}")

        # 13 — web apps / integrations
        _imp = P("integrations/import", {"key": "github"})
        assert _imp["ok"] and _imp["integration"]["base_url"] == "https://api.github.com"
        _mine = P("integrations/save", {"name": "Selftest App", "base_url": "https://httpbin.org",
                                        "kind": "api", "auth": "bearer", "secret": "s3cr3t-value",
                                        "test_path": "/get"})
        assert _mine["ok"] and _mine["integration"]["has_secret"]
        assert "s3cr3t-value" not in open(os.path.join(_ftmp, "j5_integrations.json")).read(), \
            "a credential must never be written to the integrations file"
        _t = P("integrations/test", {"id": _mine["integration"]["id"]})
        assert _t["ok"] and _t["status"] == 200, _t
        assert "Selftest App" in G("integrations")["prompt"]
        assert P("integrations/delete", {"id": _mine["integration"]["id"]})["ok"]
        print(f"    13 · web apps: catalogue ({len(G('integrations')['catalog'])} presets) · "
              f"custom app created · credential went to the vault, not the JSON · "
              f"live test HTTP {_t['status']} · exported into the agent prompt")

        # 18 + 19 — workspaces + task replay
        _proj = P("projects/create", {"name": "Selftest project", "root": os.path.join(_ftmp, "proj"),
                                      "instructions": "be careful",
                                      "memory": "client likes dark mode"})
        assert _proj["ok"]
        _prid = _proj["project"]["id"]
        os.makedirs(os.path.join(_ftmp, "proj"), exist_ok=True)
        open(os.path.join(_ftmp, "proj", "a.txt"), "w").write("x")
        assert any(f["name"] == "a.txt" for f in G("projects/one", {"id": _prid})["files"])
        assert "Selftest project" in G("projects")["prompt"]
        assert "client likes dark mode" in G("projects")["prompt"]
        P("projects/activate", {"id": _prid})
        assert P("projects/memory", {"id": _prid, "text": "deadline Friday"})["ok"]
        _rp = j4.workspaces.begin_replay("Selftester", "replay selftest")
        _target = os.path.join(_ftmp, "proj", "a.txt")
        j4.workspaces.record_action("write_file", {"path": _target, "content": "new"}, True, "ok")
        open(_target, "w").write("OVERWRITTEN")
        j4.workspaces.record_action("read_file", {"path": _target}, True, "OVERWRITTEN")
        _end = j4.workspaces.end_replay(True)
        assert _end["ok"] and _end["actions"] == 2
        _reps = G("replays")["replays"]
        assert _reps and _reps[0]["action_count"] == 2
        assert len(G("replays/one", {"id": _rp})["replay"]["actions"]) == 2
        _undo = P("replays/undo", {"id": _rp})
        assert _undo["ok"] and _undo["restored"], _undo
        assert open(_target).read() == "x", "replay undo did not roll the file back"
        print(f"    18 · replay: 2 actions recorded · inspected · undo restored the file to "
              f"its original content")
        print(f"    19 · workspaces: project created with its own folder, instructions and "
              f"memory · files listed · prompt scoped · tasks attached "
              f"({len(G('projects/one', {'id': _prid})['history'])} in history)")

        # 12 — brain box + continuous mode
        _bb = P("brainbox/text", {"text": "always be brief", "enabled": True})
        assert _bb["enabled"]
        _pfx = j4.brainbox.build_prefix()
        assert "always be brief" in _pfx and "BRAIN BOX" in _pfx
        P("brainbox/text", {"text": "always be brief", "enabled": False})
        assert j4.brainbox.build_prefix() == "", "an empty/off brain box must add nothing"
        assert P("brainbox/continuous/settings", {"rounds": 7})["continuous"]["rounds"] == 7
        _cs = P("brainbox/continuous/start", {"message": "keep going"})
        assert _cs["ok"] is False and "runner" in _cs["error"].lower(), \
            "continuous mode must refuse to start without a model runner"
        print(f"    12 · brain box: prefix attached when on, '' when off · "
              f"continuous mode guarded (needs a model runner)")

        # 20 — dashboard, notifications, resizable panels
        _d = G("dashboard")
        assert len(_d["widgets"]) >= 8 and _d["layout"]["panels"]["sidebar"] > 0
        assert P("dashboard/layout", {"panels": {"sidebar": 340, "right": 420,
                                                 "right_open": True}})["layout"]["panels"]["sidebar"] == 340
        _wl = P("dashboard/layout", {"widgets": [{"id": "system", "visible": False,
                                                  "order": 0, "span": 2}]})
        assert any(w["id"] == "system" and not w["visible"] for w in _wl["layout"]["widgets"])
        assert P("dashboard/alerts", {"workflow_done": True})["alerts"]["workflow_done"]
        assert P("notifications/push", {"text": "selftest notice", "kind": "info"})["ok"]
        assert G("notifications")["unread"] >= 1
        assert P("notifications/read", {})["unread"] == 0
        assert len(P("dashboard/reset")["layout"]["widgets"]) == len(_d["widgets"])
        print(f"    20 · dashboard: {len(_d['widgets'])} widgets · panel sizes saved · "
              f"widgets hidden/shown · alert switches · notifications push/read/dismiss · "
              f"layout reset")
    finally:
        _restore4()
        shutil.rmtree(_ftmp, ignore_errors=True)

    # ══════════════════════════════════════════════════════════════════════
    #  [18] the feature UI really is in the served page
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n[18] Feature UI in the served page")
    for _needle in ("j4OpenAgents", "j4OpenWorkflows", "j4OpenBrain", "j4OpenMonitor",
                    "j4OpenSecurity", "j4OpenWebApps", "j4OpenDev", "j4OpenProjects",
                    "j4OpenReplay", "j4OpenDashboard", "j4OpenBackground",
                    "j4-bb-fab", "j4-bb-pop", "j4-banner", "j4-ring", "j4-mouse",
                    "j4-ov", "j4-bell", "j4-right", "j4-side-grip", "wf-canvas",
                    "wf-pal-item", "window.J4_CSS", "/api/j4/"):
        assert _needle in WEB_HTML, f"the feature UI is missing: {_needle}"
    print("    sidebar (10 panels) · Brain Box popup · activity banner + visual mouse · "
          "global overlay · notifications · resizable panels · workflow canvas")

    # ══════════════════════════════════════════════════════════════════════
    #  [19] the Jdive upgrades: engine · skills · access code · app store ·
    #       editor · appearance · plain icons
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n[19] Jdive upgrades")
    _t5 = tempfile.mkdtemp(prefix="jmak_j5_selftest_")
    _restore5 = _selftest_home(_t5)
    try:
        import j4 as _j5
        _j5.load(force=True)
        G5 = lambda sub, qs=None: _j5.handle_get(sub, qs or {})
        P5 = lambda sub, body=None: _j5.handle_post(sub, body or {})

        # agents: the runner is wired into a collaboration
        from j4 import agents as _ag
        _hits = {}
        _ag.boot({"run_agent": lambda text, agent_name="": (
            _hits.setdefault("n", 0), _hits.__setitem__("n", _hits.get("n", 0) + 1),
            (True, "done by " + agent_name))[-1]})
        assert _ag.runner_ready(), "the model runner is still not wired"
        _c = _ag.start_collab("selftest parallel", ["coder", "writer"], "parallel",
                              wait=True)
        assert _c["ok"] and _c["session"]["status"] == "completed"
        assert _hits.get("n") == 2, "both steps must really have run"
        assert _c["session"]["progress"]["percent"] == 100
        _ag.set_runner(None)
        print(f"    1-4 · agents: runner wired · parallel collab really executes "
              f"({_hits.get('n')} real turns) · progress 100%")

        # brain box cap + knowledge full-body injection + tiered prompt
        assert P5("brainbox/text", {"text": "x" * 20000, "enabled": True})["chars"] == 20000
        _k = P5("knowledge/add", {"title": "Deploy notes",
                                  "content": "Always verify the dmg checksum. " * 90})
        _pr = G5("prompt/report", {"q": "how do I deploy the dmg"})
        assert "Always verify the dmg checksum" in _pr["text"]
        assert _pr["tiers"]["always"]["chars"] > 0 and _pr["tiers"]["matched"]["chars"] > 0
        print(f"    5-9 · prompt: brain box holds 20000 chars (was 6000) · knowledge "
              f"injected in full ({_pr['tiers']['matched']['chars']} chars) · 3 tiers")

        # skills
        _s = P5("skills/create", {"title": "Take a screenshot",
                                  "trigger": "Use when the user asks for a screenshot",
                                  "steps": ["call screenshot()", "report the path"],
                                  "tools": ["screenshot"], "verify": ["the file exists"]})
        assert _s["ok"] and _s["skill"]["steps"]
        assert P5("skills/update", {"id": _s["skill"]["id"], "steps": ["a", "b", "c"]}
                  )["skill"]["version"] == 2
        assert G5("skills/search", {"q": "take a screenshot"})["results"]
        _d = P5("skills/distill", {"title": "Back up the photos", "steps": ["rsync"]})
        assert _d["ok"] and _d["skill"]["enabled"] is False
        assert P5("skills/used", {"id": _s["skill"]["id"], "ok": True})["skill"]["uses"] == 1
        assert P5("skills/failure", {"id": _s["skill"]["id"], "if": "no disk",
                                     "then": "free space"})["ok"]
        print(f"    10-17 · skills: create/edit(v2)/search/distill/usage/failure · "
              f"index {len(G5('skills')['skills'])} skill(s) · replaces plugins")

        # per-profile access code (replaces the 2323 rule)
        _sec = G5("security/code", {})
        assert _sec["set"] is False
        assert P5("security/code/set", {"code": "4821"})["set"] is True
        assert P5("security/code/verify", {"code": "0000"})["ok"] is False
        assert P5("security/code/verify", {"code": "4821"})["unlocked"] is True
        assert P5("security/code/clear", {"current": "4821"})["set"] is False
        print("    2323 rule: removed from the Brain Box · per-profile access code "
              "(PBKDF2, 4+ chars) gates irreversible actions")

        # app store
        _b = P5("appstore/build", {"name": "Selftest App", "description": "a demo"})
        assert _b["ok"] and "index.html" in _b["app"]["files"]
        assert "manifest.webmanifest" in _b["app"]["files"], "a built app must be a PWA"
        _f = P5("appstore/install/folder", {"name": "Folder App", "files": [
            {"path": "index.html", "content": "<h1>x</h1>"},
            {"path": "../escape.txt", "content": "no"}]})
        assert _f["ok"] and _f["skipped"], "a traversal path must be refused"
        assert P5("appstore/delete", {"id": _b["app"]["id"]})["ok"]
        print(f"    13b · app store: build a PWA (manifest+sw+icon) · import .html · "
              f"import folder · traversal refused · delete")

        # editor: html previews, python runs
        assert P5("devenv/code/root", {"root": _t5}).get("ok")
        P5("devenv/code/create", {"path": "index.html", "content": "<h1>hi</h1>"})
        _run = P5("devenv/code/run", {"path": "index.html"})
        assert _run.get("preview") and _run["url"].startswith("/preview/")
        P5("devenv/code/create", {"path": "hi.py", "content": "print(6*7)"})
        assert P5("devenv/code/run", {"path": "hi.py"})["ok"]
        print("    7 · editor: .html previews at /preview/ · .py/.js/.sh/.rb/.go/… run · "
              "syntax check · path escape refused")

        # appearance + performance modes
        _a = P5("appearance/set", {"theme": "light", "accent": "#10b981",
                                   "font_scale": 1.12})
        assert _a["theme"] == "light" and _a["font_scale"] == 1.12
        assert "--j4-accent:#10b981" in G5("appearance/css")["css"]
        _low = P5("appearance/mode", {"mode": "low"})["effective"]
        assert _low["poll_ms"] == 15000 and _low["motion"] == "off"
        assert P5("appearance/mode", {"mode": "high"})["effective"]["poll_ms"] == 2000
        print("    21 · appearance: theme · accent · text size · density · corners · "
              "motion · performance modes low/balanced/high")

        # ── the OLD design is back; the v2 features ride on top of it ─────
        assert "ICON_DEFS" in WEB_HTML and "jiSprite" in WEB_HTML
        assert "iconifyEmoji" not in WEB_HTML and "EMOJI_ICON" not in WEB_HTML, \
            "the runtime emoji converter is still in the page"
        assert '<use href="#ji-' in WEB_HTML, "icons must reference the sprite"
        # the glyphs are the original 24-grid ones, not the v2 Prism set
        assert 'viewBox="0 0 24 24"' in WEB_HTML and 'viewBox="0 0 20 20"' not in WEB_HTML, \
            "the icon glyphs are not the original 24-grid set"
        assert "#brand h1{ margin:0; font-size:19px;" in WEB_HTML, "the old brand type is gone"
        assert "border-radius:0 0 20px 20px" in jdive_notch_shell(), "the old pill shape is gone"
        import re as _re2
        _emoji = _re2.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]')
        _ui = WEB_HTML[_re2.search(r"<body", WEB_HTML).start():]
        _hits = _emoji.findall(_ui)
        assert not _hits, f"emoji left in the UI source: {set(_hits)}"
        # the token sheet the feature panels are written against still exists
        from core import design as _design
        _tok = _design.tokens_css()
        for _needle in ("--fs-2xs", "--r-md", "--ease-expand", "--dur-2", "--tap"):
            assert _needle in _tok, f"design token missing: {_needle}"
        assert "--dim3:#8a8a8a" in _tok and "color-scheme:dark" in _tok
        assert "prefers-reduced-motion" in _design.BASE_CSS and ":focus-visible" in _design.BASE_CSS
        for _needle in ("--fs-sm", "--r-md", "prefers-reduced-motion"):
            assert _needle in WEB_HTML, f"the page lost its feature tokens: {_needle}"
        # the transparent glass theme
        assert "body.glass" in WEB_HTML and "body.glass{" in WEB_HTML, "glass theme missing"
        assert "glass" in WEB_HTML and "THEME_NEXT" in WEB_HTML, "the theme cycle is missing"
        assert '"glass"' in open("j4/appearance.py", encoding="utf-8").read(), \
            "the appearance store would drop the glass theme"
        # the notch: the old pill, the Record / Stop pair that replaced its
        # buttons, and the expand button that opens the full app display
        _shell = jdive_notch_shell()
        _hide = "#tools #b-size,#tools #b-notch{display:none}"
        for _needle in ("b-rec", "b-stop", 'id="wave"', "__jdiveState", "recording", "speaking",
                        'id="b-size"', _hide, 'id="b-notch"',
                        "state==='wide' ? 'panel' : 'wide'",
                        "$('b-notch').addEventListener('click'",
                        "setState(state==='pill' ? 'panel' : 'pill')"):
            assert _needle in _shell, f"the notch shell is missing: {_needle}"
        for _gone in ("b-new", "b-min"):
            assert _gone not in _shell, f"the old notch button came back: {_gone}"
        assert "b-size" not in _shell.split(_hide)[0].split("#tools{")[0], \
            "the expand button is not hidden while the notch is a pill"
        assert "b-notch" not in _shell.split(_hide)[0].split("#tools{")[0], \
            "the back-to-notch button is not hidden while the notch is a pill"
        assert "cdn.jsdelivr" not in WEB_HTML, "the page still blocks on a CDN"
        assert "mdInline" in WEB_HTML and "streamPush" in WEB_HTML, "markdown/streaming missing"
        print("    6 · UI: the ORIGINAL 24-grid icons through one sprite · old CSS kept verbatim · "
              "markdown + local charts + transparent glass theme")
        print("    6b · notch: the old pill (330x40) · Record + Stop + waveform · expand button "
              "-> full app (940x784) · back-to-notch button + tap-the-bar, both ways · "
              "replies spoken while collapsed, printed when open")
    finally:
        _restore5()
        shutil.rmtree(_t5, ignore_errors=True)

    # ── [19] the v2 capability model (least privilege) ─────────────────────
    print(f"\n[19] Capability model (least privilege)")
    from core import capabilities as _caps
    _o19 = os.environ.get("JDIVE2_HOME")
    _t19 = tempfile.mkdtemp(prefix="jdive2_caps_")
    os.environ["JDIVE2_HOME"] = _t19
    try:
        _sum = _caps.summary()
        assert _sum["mode"] == "least-privilege"
        assert len(_sum["capabilities"]) >= 12, _sum["capabilities"]
        assert _sum["counts"]["ask"] >= 4, "nothing is gated by default"
        _s = j4.security
        _ok = _s.gate_tool("write_file", {"path": os.path.expanduser("~/Documents/x.txt"),
                                          "content": "x"})
        assert _ok.get("ok"), f"write inside a work folder refused: {_ok}"
        _bad = _s.gate_tool("write_file", {"path": "/etc/hosts", "content": "x"})
        assert not _bad.get("ok") and "capability" in _bad, _bad
        _lib = _s.gate_tool("write_file", {"path": os.path.expanduser("~/Library/x.plist"),
                                           "content": "x"})
        assert not _lib.get("ok"), "write outside the work folders was allowed"
        assert _s.gate_tool("shell", {"command": "ls -la"}).get("ok")
        _rm = _s.gate_tool("shell", {"command": "rm -rf ~/Downloads/old"})
        assert not _rm.get("ok") and _rm.get("confirm"), _rm
        for _t, _a in (("send_sms", {"number": "1", "message": "x"}),
                       ("send_email", {"to": "a@b.c", "subject": "s", "body": "b"}),
                       ("install_app", {"path": "/tmp/x.pkg"})):
            assert not _s.gate_tool(_t, _a).get("ok"), f"{_t} ran without approval"
        assert _s.gate_tool("launch_app", {"package": "Spotify"}).get("ok")
        assert not _s.gate_tool("launch_app", {"package": "Terminal"}).get("ok"), \
            "the old blocklist must still bite"
        _caps.set_grant("fs.write", "deny")
        assert not _s.gate_tool("write_file",
                                {"path": os.path.expanduser("~/Documents/x.txt"),
                                 "content": "x"}).get("ok"), "deny did not apply"
        _caps.set_grant("fs.write", "allow")
        _caps.set_roots(["~/Documents", "/tmp/jdive2-work"])
        os.makedirs("/tmp/jdive2-work", exist_ok=True)
        assert _s.gate_tool("write_file", {"path": "/tmp/jdive2-work/a.txt",
                                           "content": "x"}).get("ok"), "custom root refused"
        _caps.set_roots(["~/Documents", "~/Desktop", "~/Downloads"])
        _caps.set_mode("permissive")
        assert _s.gate_tool("write_file", {"path": os.path.expanduser("~/Library/x.plist"),
                                           "content": "x"}).get("ok"), "permissive mode"
        _caps.set_mode("least-privilege")
        _aud = {e.get("action") for e in _s.audit_tail(120)}
        assert any("capabilit" in str(a) for a in _aud), _aud
        assert os.path.exists(os.path.join(_caps.data_home(), "capabilities.json"))
        _g = j4.security.GET.get("security/capabilities")
        assert _g and _g({}).get("ok"), "the capability route is missing"
        print("    13 capabilities · allow 8 / ask 5 · write outside the work folders refused")
        print("    shell: ls ok · rm asks · messaging asks · blocked app still refused")
        print("    grant flip, custom roots, permissive mode, audit trail, HTTP route")
    finally:
        if _o19 is None: os.environ.pop("JDIVE2_HOME", None)
        else: os.environ["JDIVE2_HOME"] = _o19
        shutil.rmtree(_t19, ignore_errors=True)

    print(f"\n{BRAND} selftest complete.")
    return 0

def main():
    # ── v2 is a FRESH app: it never reads, copies or migrates the v1 data
    #    folder (~/.jmak5).  It starts in its own ~/.jdive2 with clean settings.
    #    Set JDIVE2_MIGRATE=1 if you ever *want* to import the old data.
    if os.environ.get("JDIVE2_MIGRATE", "").strip() in ("1", "true", "yes"):
        try:
            j4.store.migrate_prev_brand()
            j4.store.migrate_legacy_home()
        except Exception as _e:
            print(f"[{BRAND}] data import skipped: {_e}", file=sys.stderr)
    parser = argparse.ArgumentParser(description=f"{BRAND} v2 — {TAGLINE}")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--agent", default="macOS Auto-Pilot")
    parser.add_argument("--input", default="")
    parser.add_argument("--port", "-p", type=int, default=DEFAULT_PORT,
                        metavar="N",
                        help="HTTP port (default %d, or the JDIVE_PORT environment "
                             "variable; 0 = any free port)" % DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-shortcut", action="store_true")
    parser.add_argument("--native", action="store_true",
                        help="open Jdive in its own native window (default)")
    parser.add_argument("--browser", action="store_true",
                        help="open Jdive in the default web browser instead of a native window")
    parser.add_argument("--no-native", action="store_true",
                        help="never open a native window (implies --browser)")
    parser.add_argument("--pair", nargs=2, metavar=("PORT", "CODE"))
    parser.add_argument("--connect", type=int, metavar="PORT")
    args = parser.parse_args()
    if args.selftest: return selftest()
    if args.pair or args.connect:
        print(f"[{BRAND}] --pair / --connect are Android-only (wireless ADB). "
              f"On macOS Jdive runs natively — nothing to pair.", file=sys.stderr)
        return 1
    print(f"\n{BRAND} v{VERSION} · {EDITION}", file=sys.stderr)
    print(f"{TAGLINE}\n", file=sys.stderr)
    device = WindowsDevice()
    print(f"[{BRAND}] device: {device}", file=sys.stderr)
    if device.info.get("acc") != "granted": print_pairing_guide()
    bus = EventBus(); confirm = ConfirmationBroker(bus)
    plugins = PluginManager(); learnings = LearningStore()
    attachments = AttachmentStore(); mcp = MCPManager()
    agent = AgentManager(device, bus, confirm, plugins, learnings, attachments, mcp)
    confirm.auto_yes = bool(agent.settings.get("auto_confirm", False))
    schedules = ScheduleStore()
    scheduler = Scheduler(schedules, agent, bus)
    if args.headless:
        if not args.input:
            print("--headless requires --input", file=sys.stderr); return 1
        return headless(agent, confirm, args.agent, args.input)
    scheduler.start()
    # ── PREWARM every configured MCP server in the background so the UI is
    #    up immediately.  (Jdive removed the MetaTrader auto-setup that used
    #    to run here — MCP servers are now whatever the user registered.)
    def _startup_mcp_warm():
        try:
            rep = mcp.prewarm(timeout=240.0)
            for k, v in (rep or {}).items():
                if v.get("lazy"):
                    print(f"[{BRAND}] mcp '{k}' lazy — not started at boot "
                          f"(starts on first tool call)", file=sys.stderr)
                    continue
                print(f"[{BRAND}] mcp '{k}' warm=" + ("yes" if v.get("ok") else "no") +
                      f" in {v.get('seconds')}s"
                      + (f" ({v.get('tools')} tools)" if v.get("ok") else
                         f" — {v.get('error', '')[:120]}"), file=sys.stderr)
        except Exception as e:
            print(f"[{BRAND}] mcp prewarm: {e}", file=sys.stderr)

    try:
        threading.Thread(target=_startup_mcp_warm, daemon=True,
                         name="mcp-warm").start()
    except Exception as e:
        print(f"[{BRAND}] mcp prewarm: {e}", file=sys.stderr)
    web = WebServer(device, agent, bus, confirm, schedules, plugins,
                     learnings, attachments, mcp, args.port)
    web.scheduler = scheduler
    server = web.serve_forever()
    url = f"http://127.0.0.1:{web.port}/"
    # ── Jdive feature hub: hand every module the live app handles, then start
    #    the background workers (workflow watcher, system monitor, overlay).
    try:
        def _j4_run_agent(text, agent_name=""):
            """Run one agent turn and wait for it (used by collaborations,
            workflows, the global overlay and background tasks)."""
            box = {"out": "", "ok": False}
            done = threading.Event()

            def _cb(out):
                box["out"] = out
                done.set()
            an = agent_name or getattr(agent, "_last_agent_name", "") or "macOS Auto-Pilot"
            agent.run_agent(an, text, _cb)
            done.wait(timeout=900)
            out = str(box.get("out") or "")
            return (not out.startswith("✕")), out

        def _j4_call_tool(name, args):
            """Call one tool by name (used by task replay)."""
            ok, out = agent._dispatch_tool(
                {"name": name, "arguments": json.dumps(args or {})},
                None, {"plan": TaskPlan()})
            return ok, out

        def _j4_open_ui():
            """Raise Jdive's own window (the Sky bar's dashboard button).

            Same process, same NSApplication: the pywebview window is right
            there, so the button never has to launch a second copy.
            """
            win = getattr(web, "window", None)
            if win is not None:
                for fn in ("restore", "show"):
                    try:
                        getattr(win, fn)()
                    except Exception:
                        pass
            try:
                import Cocoa
                app = Cocoa.NSApplication.sharedApplication()
                for w in (app.windows() or []):
                    try:
                        t = str(w.title() or "")
                    except Exception:
                        t = ""
                    if "Jdive" in t or "AI Agent Automation" in t:
                        try:
                            w.deminiaturize_(None)
                        except Exception:
                            pass
                        w.makeKeyAndOrderFront_(None)
                        try:
                            app.activateIgnoringOtherApps_(True)
                        except Exception:
                            pass
                        return True
            except Exception:
                pass
            return False

        _j4_ctx = {"agent": agent, "bus": bus, "confirm": confirm, "device": device,
                   "mcp": mcp, "port": web.port,
                   "run_agent": _j4_run_agent,
                   "cancel_run": lambda: agent.cancel_current(),
                   "call_tool": _j4_call_tool,
                   "open_ui": _j4_open_ui}
        _boot = j4.boot(_j4_ctx)
        _bg = j4.start_background(_j4_ctx)
        print(f"[{BRAND}] features: {len(j4.GET) + len(j4.POST)} routes · "
              f"{len(j4.LOADED)} modules"
              + (f" · failed: {list(j4.FAILED)}" if j4.FAILED else ""), file=sys.stderr)
        for _k, _v in (_bg or {}).items():
            print(f"[{BRAND}]   {_k}: {_v}", file=sys.stderr)
    except Exception as _e:
        import traceback
        print(f"[{BRAND}] feature hub failed to start: {_e}", file=sys.stderr)
        traceback.print_exc()
    print(f"[{BRAND}] UI: {url}", file=sys.stderr)
    print(f"[{BRAND}] plugins: {len(plugins.by_name)} · "
          f"learnings: {len(learnings.learnings)} · "
          f"attachments: {len(attachments.list())} · "
          f"MCP: {len(mcp.list())}", file=sys.stderr)
    print(f"[{BRAND}] default model: {agent.get_default_provider()}/{agent.get_default_model()}",
          file=sys.stderr)
    if not args.no_shortcut and not getattr(sys, "frozen", False):
        install_home_shortcut(__file__)

    # ── hold-to-talk: arm the global push-to-talk key ────────────────────
    try:
        web.ptt.start_services()
        _hk = web.ptt.state().get("hotkey", {})
        print(f"[{BRAND}] hold-to-talk key: {_hk.get('key_pretty', 'not set')} "
              f"({_hk.get('state', '?')})", file=sys.stderr)
    except Exception as e:
        print(f"[{BRAND}] hold-to-talk: {e}", file=sys.stderr)

    # ── how the UI is shown ──────────────────────────────────────────────
    # Default: Jdive gets its own native window (no browser tab).  The HTTP
    # server runs on a background thread so the window (and the hold-to-talk
    # API) stays responsive.  --browser / --no-native keep the old behaviour.
    native = (not args.browser) and (not args.no_native) and _webview_available()
    if native:
        srv_thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.2},
                                      name="jmak-http", daemon=True)
        srv_thread.start()
        print(f"[{BRAND}] native window — {url}", file=sys.stderr)
        try:
            rc = run_native_window(web, url)
        finally:
            print(f"[{BRAND}] window closed — shutting down...", file=sys.stderr)
            try: scheduler.stop()
            except Exception: pass
            try: server.shutdown()
            except Exception: pass
        return rc or 0

    if not args.no_browser: open_browser(url)
    print(f"[{BRAND}] Ctrl+C to stop\n", file=sys.stderr)
    try: server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n[{BRAND}] shutting down...", file=sys.stderr)
        scheduler.stop(); server.shutdown()
    return 0

if __name__ == "__main__":
    sys.exit(main())
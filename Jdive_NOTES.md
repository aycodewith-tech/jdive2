# Jdive v2 — what changed

*Everything below is implemented in this folder and verified — the exact
command that proves each point is in the last column. `python3 app.py --selftest`
runs 19 sections and exits 0.*

```
python3 app.py                 # the app (notch window + server)
python3 app.py --port 8810     # or JDIVE_PORT=8810 python3 app.py
python3 app.py --selftest      # 19 sections, exit 0
```

---

## 0e. v2.5 — a reply is ONE column (and no label prints code)

| | before | now (v2.5) |
| --- | --- | --- |
| a long answer | `.msg.agent` is `display:flex` (row) for the ::before avatar, and `addMsg()` put the markdown straight into that node — so **every block became its own flex item**: measured 11 blocks side by side at x = 423, 520, 601, 706, 806, 988, 1058, 1098, 1195, 1275, 1287 (46 column pairs) | the markdown goes into one `<div class="msg-body">` child; the flex row is now exactly avatar + body. Measured: 11 blocks, **one** left edge, 0 column pairs, content 720 px of a 760 px bubble |
| streaming | `streamNode.textContent = …` on the flex row, caret `::after` was a **third flex item** | text and caret both inside `.msg-body` (`.msg.agent.streaming .msg-body::after`) — still one node for N chunks |
| a bare long URL | pushed the chat 3717 px wide (flex item `min-width:auto`) | `.msg-body{flex:1 1 auto;min-width:0;overflow-wrap:anywhere}` → wraps; chat scrollWidth == clientWidth at 1440 px and at 390 px |
| wide markdown table | could widen the bubble | `md()` wraps it in `<div class="md-tw">` (scrolls inside, page does not); `pre.md-code` is `white-space:pre; max-width:100%` |
| sidebar label `#conn-cta` | `cta.textContent = 'Ready ' + ic('check')` → printed `Ready <svg class="ic-svg" …>` once Accessibility is granted | `innerHTML` for the tick, `textContent` for `Setup →` |
| Settings push-to-talk note | `pttHotkeyNote()` returned icon markup, dropped in with `esc()` / `textContent` | returns HTML (server text escaped inside), inserted as markup; `#s-ptt-status` compares via `dataset.h` |
| Dev ▸ code check output | `$('j4c-out').textContent = ic(…) + output` printed the icon code | output as text + `insertAdjacentHTML('afterbegin', ic(…))` |
| `tools_dev/e2e_live.py` "old design" | hardcoded `sidebar == 272` | compares against the saved `panels.sidebar` pref (the user's is 246) — brand 19 px / send 34 px still strict |

Proof (all against the **installed** `/Applications/Jdive v2.app`, port 8792):
`tools_dev/verify_reply_layout.py` → `FAIL []` — 11-block reply × dark/light/glass
× 1440/390 px, one left edge, 0 columns, no overflow · `tools_dev/verify_real_reply.py`
→ a real deepseek reply (885 chars: h3 + p + ul + ol + table + pre), 6 blocks, one
edge, `FAIL []`, OCR reads it in document order · `tools_dev/verify_labels.py` →
`bad_text: []` (19 panels) · `tools_dev/e2e_live.py --run` → 14/14 · `verify_all.py
--v1 <fresh v1>` → **10/10 green** (reply layout is now part of it) ·
`verify_notch.py`, `verify_themes.py`, `notch_live_drive.py` → `FAIL []` ·
`--selftest` inside the frozen bundle: exit 0, 19 sections.

---

## 0c. v2.3 — the way back to the notch

| | before | now (v2.3) |
| --- | --- | --- |
| the panel's toolbar | Record + Stop + Expand | Record + Stop + Expand + **Notch** (`#b-notch`, chevron-up, right-most): panel or full app → the 330 × 40 pill; `display:none` in the pill, so the pill is still only Record + Stop |
| the bar | a click did nothing unless the notch was a pill | tap the bar in the **panel or the full app** → straight back to the notch; a press that travels > 6 px is a drag and keeps it open (the window still moves) |
| first-click router | `__jdiveTap` only opened the panel | it presses a button under the point, else toggles the bar: pill → panel, panel/full app → pill |
| double-click | toggled wide both ways | grows the panel to the full app only (a double tap in the full app is just two back-to-notch taps) |
| bar tooltip | fixed text | "Jdive — click to open the panel" / "Click to go back to the notch · drag to move" |
| Escape | collapsed to the pill | unchanged |

Proof: `tools_dev/verify_notch.py` → `FAIL []`, including `tap_bar` [panel, pill],
`back_to_notch_btn` {panel→pill, wide→pill}, `tap_bar_in_wide` pill,
`drag_bar_keeps_panel` panel · `tools_dev/notch_live_drive.py` — the real
`NSPanel`: 330×40 → 470×640 → 940×784 → 470×640 → 330×40 → 470×640 → 330×40
(tap bar) → 940×784 → 330×40 (⌃ button) → 330×40 (tap the top of the app),
`FAIL []` · `tools_dev/verify_all.py` 9/9 green.

---

## 0b. v2.2 — the expand button, and a first run that just works

| | before | now (v2.2) |
| --- | --- | --- |
| the panel's toolbar | Record + Stop only | Record + Stop + **Expand** (`#b-size`, old ⤢ position) → the full app display 940 × 784; click again (icon flips to Collapse) → back to the 470 × 640 panel |
| the pill | Record + Stop | unchanged — the expand button is `display:none` there, so the pill stays exactly what the user asked for |
| other ways in | bar double-click opened wide, never closed it | double-click toggles; `Escape` still collapses to the pill; the first-click router (`__jdiveTap`) presses the expand button too |
| the shell | could be scrolled by the frame's focus (composer autofocus) | `overflow:clip` on `html, body, #island` — the notch can't slide out from under itself |
| first run | fresh `~/.jdive2` → every message answered "No API key" | `agent/loop.py::_import_v1_credentials` copies v1's **keys** (+ the provider they belong to) once, logs the line, never runs again |

Proof: `tools_dev/verify_notch.py` (offline sizes + panel/wide/collapse/Escape/
double-click/first-click, 0 console errors) · `tools_dev/notch_live_drive.py`
(the real `NSPanel`: 330×40 → 470×640 → 940×784 → 470×640 → 330×40, screenshot
+ OCR of the full app while wide) · `tools_dev/e2e_live.py --run` 14/14 with a
real model reply · `tools_dev/verify_all.py` 9/9.

---

## 0. v2.1 — the OLD design is back, with the new engine underneath

The v2 design pass (Prism 20-grid icons, token-ised type scale, 44 px targets,
a rewritten notch) is reverted.  What the user liked — the original Jdive look
— is the design again; everything built in v2 is kept.

| | before (v2.0) | now (v2.1) |
| --- | --- | --- |
| the page | token-ised, re-sized, Prism icons | **v1's CSS / markup / JS verbatim**, rebuilt by `tools_dev/build_old_page.py` |
| icons | 56 Prism glyphs, 20-grid | the **original 24-grid `ICON_PATHS`** glyphs, delivered through one `<symbol>` sprite + `ic()` → `<use>` (same look, no per-icon markup, no emoji walker) |
| type / radii / buttons | 8-step scale, 44 px targets | v1's literal sizes, the compact 34 px composer row |
| features kept | — | markdown + single-bubble streaming · local chart/diagram (no CDN) · poll backoff · capabilities · health · everything in `j4/` |
| notch | rewritten shell (260×36 pill, 3 buttons) | **the original notch** — 330×40 pill → 470×640 panel → 940×784 — from `tools_dev/build_old_notch.py` |
| pill controls | New / Bigger / Collapse | **Record** 🎙 + **Stop** ■, a waveform and a status line |
| replies | spoken when Voice mode was on | **always spoken while the notch is collapsed**, printed instead when the panel is open |
| theme | dark · light | dark · light · **Transparent glass** |

### The two deliberate deviations from v1's pixels

1. `--dim3` / `--dim4` were lifted from 3.0:1 / 2.4:1 to 4.66:1 (AA).  Same grey
   family; only `#footnote` (10.5 px) and the empty-chat line use them.
2. `#toast` gained an 8 px gap so the stroke icon and the text do not touch.

`tools_dev/verify_old_design.py` compares 21 elements × 14 computed properties
plus 14 CSS variables against a fresh v1 instance and reports **0 differences**
apart from those two.

### Record → auto-send → speak

* **Record** (`#b-rec`) calls the page's push-to-talk with `source='notch'`.
  `PttEngine._auto_stop_watch` watches the recognised words: `1.9 s` after the
  last change (and `7 s` of total silence if nothing was said) it closes the
  microphone, which bumps `final_seq` — the same path a released key takes, so
  `ptt_auto_send` sends the message exactly as before.
* **Stop** (`#b-stop`) cancels: `/api/ptt/cancel` while recording (nothing is
  sent), `stopRun()` while a run is going, `SS.cancel()` while it is speaking.
* Animations are CSS only: `body.recording` (red orb, pulsing dot, 5-bar
  waveform), `body.busy` (thinking), `body.speaking` (green waveform).  All of
  them collapse under `prefers-reduced-motion`.
* The switch is in **Settings ▸ Voice ▸ "Notch Record button: send by itself
  when I stop talking"** (`ptt_auto_stop`, default on).  A *held* push-to-talk
  key is never auto-stopped — it would cut a pause in half.

### Transparent glass

`body.glass` (third state of the theme button, also a chip in Appearance)
turns the sheet see-through and gives the things you must read a surface of
their own:

```
page      transparent (html.glass)          composer   rgba(40,44,55,.82) + blur(22px)
sidebar   rgba(14,16,21,.50)                bubbles    rgba(58,64,80,.86) / rgba(18,20,26,.42)
header    rgba(20,22,28,.34)                buttons    keep their solid colours
```

In the notch the shell's own sheet goes translucent too
(`rgba(28,30,38,.50) → rgba(12,14,19,.44)`) and the frame paints nothing, so
the desktop behind the window shows through.  A browser tab has no desktop, so
`html.glass-desk` lays a quiet radial gradient down instead.

### Proof

```
python3 app.py --selftest                                  # exit 0, sections 6 / 6b assert the old design
python3 tools_dev/verify_old_design.py  :8791 :8901        # 0 style differences vs v1
python3 tools_dev/verify_ui.py          :8901              # FAIL []
python3 tools_dev/verify_features.py    :8901              # markdown · streaming · charts · diagram
python3 tools_dev/verify_labels.py      :8901              # 19 panels, no code printed as a label
python3 tools_dev/verify_notch.py       :8901              # old pill · Record/Stop · animations · speaker rule
python3 tools_dev/verify_themes.py      :8901              # dark · light · glass (+ persistence)
python3 tools_dev/verify_voice_autosend.py                 # auto-send after speech stops
python3 tools_dev/verify_caps.py                           # capability model still intact
```

### Two more things this pass fixed

* **Tool-step lines printed their icon as text.**  `addMsg()` had lost the v2
  `html` parameter, so every `[3/7] ✓ step` line showed
  `<svg class="ic-svg" …>` instead of the tick.  `addMsg(role, text, extra, html)`
  is back and the step + “schedule fired” lines pass `true`; `verify_labels.py`
  now fails if a tool line ever prints markup again.
* **The first click on the collapsed pill** used to be spent opening the panel.
  Cocoa's local click monitor now hands the point to `window.__jdiveTap(x, y)`:
  on Record or Stop it presses that button, anywhere else it opens the panel —
  so one click is enough even when Jdive is in the background.

### The button that printed code

v2.0's emoji pass mistook template literals for quoted strings, so the
profiles panel shipped `…'>' + ic('save') + ' Backup</button>` as visible text
("' + ic('save') + '").  The rebuild replaces that script with
`tools_dev/emoji_swap.py`, a small JS lexer that knows `'…'`, `"…"`, `` `…` ``,
`${…}` and comments — and `verify_labels.py` now fails the build if any panel
ever prints code again.

---

## 1. Security — from a blocklist to capabilities (least privilege)

| | v1 | v2 |
| --- | --- | --- |
| model | "permissive by default", blocklist of bad things | **13 capabilities**, each allow / ask / deny |
| write access | everything under `~` | `~/Documents`, `~/Desktop`, `~/Downloads` (+ data folder + temp) — configurable |
| read access | unrestricted | your home folder + data folder |
| shell | blocklist of catastrophic commands | same blocklist **plus** a capability gate: `rm`, `mv`, `chmod`, redirects out of the work folders need a confirmation |
| network | unrestricted | GET allowed, `POST/PUT/PATCH/DELETE` ask |
| messaging / install / financial / vault | `ask` only for financial | all of them `ask` |
| audit | some actions | every capability decision (`capability_blocked`, `capability_confirm`, `capability_denied`, `capability_changed`) |

* `core/capabilities.py` — registry, grant file `<home>/capabilities.json`,
  `check(tool, args)`, `summary()`, `set_grant()`, `set_roots()`, `set_mode()`.
* Wired in `j4/security.py` → `gate_tool()` runs the capability check **before**
  the old blocklist, so the v1 rules still apply on top (defence in depth).
* New UI: **Settings ▸ Security ▸ Capabilities** — one row per capability with
  the risk, a description and an allow/ask/deny selector, plus the work-folder
  list, a "permissive (v1)" switch and "reset defaults".
* Routes: `GET /api/j4/security/capabilities`, `POST /api/j4/security/capability`
  (`{cap, level}` · `{roots}` · `{mode}` · `{reset}`).

Proof: `python3 app.py --selftest` → section **[19] Capability model**; plus
`python3 tools_dev/verify_caps.py` (11 scenarios: inside/outside write, read,
`ls` vs `rm`, messaging, install, blocked app, grant flip, custom roots,
permissive mode, audit trail).

## 2. Architecture — real packages instead of a flat pile

```
core/       config.py  design.py  capabilities.py  journal.py  profiles.py  selfrepair.py  voice.py
agent/      loop.py            ← was brain.py (model calls, tool loop, planning, prompt)
platforms/  macos/notch.py  macos/ptt.py
j4/         the 18 feature modules (unchanged, still dynamically loaded)
app.py      the HTTP server + the page (entry point)
```

The old top-level names still work: `brain.py`, `jdive_notch.py`, `ptt.py`,
`voice.py`, `journal.py`, `profiles.py`, `selfrepair.py` are 12-line **shims**
that replace themselves in `sys.modules`, so `import brain` *is* `agent.loop`
(identity check: `brain is agent.loop` → `True`).

The package is called `platforms/` on purpose — `platform/` would shadow
Python's own `platform` module.

`core/config.py` is the single place for brand, version, data folder and port.

## 3. Port — no more "check the logs"

* Default **8792** (v1 owns 8791, both can run side by side).
* `JDIVE_PORT=9000 python3 app.py` · `python3 app.py --port 9000` · `-p 9000` ·
  `--port 0` = any free port. The resolved port is printed as `UI: http://…`.
* The notch, the launcher and `j4/skyvoice.py` read the same default.

## 4. Data folder — a genuinely fresh app

`~/.jdive2` (override: `JDIVE2_HOME`). v2 **never** reads or copies `~/.jmak5`:
migration is off unless you explicitly set `JDIVE2_MIGRATE=1`.

## 5. Visual polish — one design system

`core/design.py` is now the only place colours, radii, type steps and easings
are defined, and **both** surfaces import it: `core/design.tokens_css()` is
injected into the app page and into the notch shell HTML. The old duplicate
`:root{}` / `body.light{}` blocks are gone.

* **Contrast (the audit's numbers, after the fix)** — on `--bg`:
  `--dim3` 3.02 → **4.66:1**, `--dim4` 2.41 → **4.66:1**. All text tokens now
  pass WCAG AA.
* **Type scale** — 19 ad-hoc sizes → 8 steps (`--fs-2xs … --fs-2xl`);
  219 `font-size` literals replaced.
* **Radius scale** — `--r-xs 6 · --r-sm 8 · --r-md 12 · --r-lg 20 · --r-xl 26 ·
  --r-pill 999`; 83 `border-radius` literals replaced.
* **Motion** — `--ease-expand` (the notch spring), `--ease-out`, three
  durations. Hovers, buttons, modals and the toast share one vocabulary.
* **Theming** — the notch shell paints with `var(--shell-top)`,
  `var(--shell-line)`, `var(--shell-glow)` … instead of `#1c1e25`, so the pill
  and the panel are one surface and a light/dark switch is one line.
* **`backdrop-filter` vibrancy** on the shell, behind
  `@supports (backdrop-filter: blur(1px))` so the fallback is untouched.
* **No white flash** — the iframe is `background:var(--bg)`.
* Hardcoded colours removed: `#fff` mermaid box, `#1e293b` visual iframe,
  `#f88` error red, `#cfd8ff` / `#4a5cd0` push-to-talk colours.

## 6. Accessibility

* `user-scalable=no` **removed** (WCAG 1.4.4) + `<meta name="color-scheme">`.
* Composer buttons **44 × 44** (were 34 × 34); panel buttons 44 px.
* `:focus-visible` = 2 px primary ring, 2 px offset, everywhere.
* `color-scheme: dark` / `light` so native scrollbars and controls follow.
* `aria-live="polite"` on the notch activity list and the voice transcript.
* `prefers-reduced-motion` kills every animation, transition and the waveform
  in both the app and the shell (verified: computed duration `1e-05s`).

## 7. Icons — a new family, and the emoji converter is gone

* **Prism** — 56 hand-written icons on a 20 × 20 grid, 1.6 stroke, a few filled
  accents, in **one `<symbol>` sprite**; `ic('name', size)` returns a `<use>`.
* `iconifyEmoji()` / `iconifyWatch()` / `EMOJI_ICON` / `EMOJI_RX` **deleted** —
  no `MutationObserver` on `document.body`, no `TreeWalker` over every text
  node on every message.
* Every emoji in the chrome (app **and** the j4 feature UI — 294 lines) is now
  an `ic()` call: `toast(msg, 'ok'|'err'|'mic')` draws the icon.
* Agent / persona avatars fall back to an icon when the user has not set one.
* **New app icon**: `jdive2_icon.png` / `.icns` (prism "J" + the notch).
  `Jdive.spec` points at it.

## 8. Streaming and markdown

* `stream` chunks append to **one** `.msg.agent` bubble (`streamPush`), the
  slide-in animation runs once, and the final answer commits markdown into the
  same node (`streamCommit`) — 12 chunks → 1 node (tested).
* `md()` — fences, inline code, bold/italic, lists, headings, tables,
  blockquotes, hr, http(s) links. **Escapes first, converts second**; only
  `http(s)` URLs become links, so `<img onerror>` and `javascript:` links are
  inert (tested).
* Scrolling only follows the stream when you are already near the bottom
  (`nearBottom()`), and `scroll-behavior` is `auto` while streaming.
* `poll()` backs off 250 ms → 8 s when the server is unreachable instead of
  spinning at 100 ms.

## 9. No blocking CDN

`chart.js` and `mermaid` (≈1 MB from jsdelivr, synchronous, in `<head>`) are
gone. Both renderers are local and theme-aware:

* `JD.chart` — bar, line/area, pie, doughnut, radar, scatter → SVG, with axes,
  gridlines, legend and token colours.
* `JD.diagram` — mermaid `flowchart`/`graph` (TD/TB/LR): node shapes
  `[] ( ) (( )) { }`, edges `--> --- -.-> ==> |label|`, layered layout,
  arrow markers. Anything else (sequence, gantt…) degrades to a readable
  source block with a note instead of a blank box.
* The visual iframe is sandboxed and themed; `chartInstances` is cleared on
  session switch (leak fixed).

## 10. The notch shell — rewritten to the spec

| state | size | what it shows |
| --- | --- | --- |
| pill | 260 × 36, r18 | orb · **token burn /m** · mic · status dot |
| panel | 480 × 470, r24 | title + ⚡STRICT · model/profile · **ACTIVITY** steps · **TOKENS** (burn, run total, cost, calls, session, bar) · Hard Stop · Voice · Open · New |
| voice | 500 × 340, r24 | LISTENING · waveform (44 bars) · transcript (`aria-live`) · Cancel · Re-record · Send |
| wide | 940 × 784 | the whole app |

* The iframe is **created on the first expansion** (`ensureFrame()`), not at
  boot — first paint no longer pays for the app.
* Hovering the pill reveals "Open".
* Hard Stop posts `/api/stop`; the panel reads a new `notch` block in
  `/api/status` every **500 ms** (run state, tokens, last 6 activity steps,
  hold-to-talk state) — the shell never scrapes the page any more.
* A push-to-talk push always wins over a stale poll (the transcript can't
  vanish while you are watching it).
* Reduced motion + focus rings + 44 px buttons, same as the app.

## 11. Native Swift bar (optional, source provided)

`native/JdiveBar.swift` + `native/build_bar.sh` — an `NSPanel` with
`.nonactivatingPanel`, real `NSVisualEffectView` vibrancy (`.hudWindow`,
`behindWindow`) and SF Symbols, reading the same `/api/status` every 500 ms and
driving `/api/stop` and `/api/run`. It is the only path to true macOS vibrancy.

> **It is not compiled.** This Mac's Swift toolchain is broken:
> `swiftc 6.2.4` against an SDK built by `6.2.3.3.2` →
> `error: redefinition of module 'SwiftBridging'` (fails even on
> `import Foundation` with every installed SDK). Reinstall the Command Line
> Tools (`xcode-select --install`) and run `./native/build_bar.sh`; the script
> prints the same diagnosis if the toolchain is still broken.

The web notch is the shipped default and does not depend on it.

---

## Verified

| check | command | result |
| --- | --- | --- |
| 19 selftest sections | `python3 app.py --selftest` | exit 0 |
| UI (icons, contrast, targets, overflow, console) | `python3 tools_dev/verify_ui.py <url>` | FAIL [] |
| notch shell (states, lazy iframe, a11y, reduced motion) | `python3 tools_dev/verify_notch.py <url>` | FAIL [] |
| markdown · streaming · charts · diagrams | `python3 tools_dev/verify_features.py <url>` | FAIL [] |
| capabilities (11 scenarios) | `python3 tools_dev/verify_caps.py` | FAIL [] |

## Changed file map

```
core/config.py          brand · data home · port           (new)
core/design.py          tokens for app + notch             (new)
core/capabilities.py    the capability model               (new)
agent/loop.py           brain.py, moved
platforms/macos/notch.py  notch shell, rewritten
platforms/macos/ptt.py    ptt.py, moved
app.py                  server + page (tokens, icons, markdown, streaming, notch status, selftest)
j4_ui.py                feature UI (icons, capability tab, markdown-safe toasts)
j4/security.py          capability gate + 2 routes
native/JdiveBar.swift   the native bar (not compiled — see §11)
tools_dev/              the generators + the four verifiers used above
```

`Jdive_WHATS_NEW.md` is the v1 changelog — kept for reference.

---

## §0d · Installed app (2.0.0) + data migration from v1

Built with `./build_mac.sh` → `Jdive-v2-2.0.0.dmg` (58 MB, the only build
artifact kept in this folder) and installed as **/Applications/Jdive v2.app**
(bundle id `com.jdive.v2`, signed "Jdive Local Signing"). It installs NEXT TO
v1 (`/Applications/Jdive.app`, port 8791, data `~/.jmak5`) — both run together.

* spec: `Jdive.spec` now lists the v2 packages as hidden imports
  (`agent`, `agent.loop`, `core.*`, `platforms.macos.*`, `jdive_notch`),
  version 2.0.0, bundle id `com.jdive.v2`, app name "Jdive v2.app".
* build script: sandboxed selftest (`JDIVE2_HOME` → temp copy of the data, so
  the build never touches real data), frozen selftest inside the bundle,
  stable signing identity, DMG with an Applications symlink + Read Me.
* selftest fix: `_selftest_home()` in app.py points ALL data-home env vars
  (JDIVE2_HOME → JDIVE_HOME → JMAK5_HOME → JMAK_HOME) at the sandbox and
  restores them — before, a caller-exported `JDIVE2_HOME` silently won and
  the [16] self-repair section wrote to the wrong folder.
* data: `~/.jmak5` → `~/.jdive2` (backup `~/.jdive2-backups/pre-v1-migration-*.tar.gz`):
  apps, attachments, bin, code, mcp, plugins, profiles, shortcuts, skills,
  selftest, j5_undo + 33 state files. Live config/skill text rewritten
  `~/.jmak5` → `~/.jdive2` (243 refs) so the skills are self-contained;
  logs/history left verbatim. `settings.json` merged (v1 values win, v2-only
  keys kept); v2 `capabilities.json` + `j5_appearance.json` preserved.
* verified on the installed app: 18/18 feature modules loaded, 66 GET + 145
  POST routes, 5 skills, 5 MCP servers (mac-system, chrome-devtools,
  playwright, metatrader, ay3), 2 profiles, 13 capabilities least-privilege,
  hold-to-talk key upstream `alt+/`, notch pill 330×40 at (555,0).
* folder cleaned 411 MB → 61 MB (removed build/, dist/, __pycache__, the icon
  source set, probe scripts, dev snapshots).

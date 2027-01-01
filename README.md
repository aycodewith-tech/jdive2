# Jdive v2 — Full + Test + Development files
[![How it works](https://www.gitskins.com/api/badge/diagram?repo=aycodewith-tech/jmak5-1)](https://www.gitskins.com/aycodewith-tech/jmak5-1)

This build takes the macOS agent harness to **Jdive v2: a full AI agent automation
harness**. 20 feature areas, a capability-based security model, markdown + local
charts, a Transparent glass theme — and, since v2.1, **Jdive's original design
is back**: the old page (v1 CSS, v1 24-grid icons, compact sizes) and the old
notch, with its pill reduced to **Record** and **Stop**.

> **What changed in v2 -> [`Jdive_NOTES.md`](Jdive_NOTES.md)** (security model,
> package layout, port, data folder, design tokens, icons, markdown + streaming,
> the notch spec, the native Swift bar, and the verification table).

## Design: the old look, the new engine

* `tools_dev/build_old_page.py` rebuilds the page from v1's `app.py` and
  `tools_dev/apply_old_page.py` splices it in — the CSS, the markup and the JS
  are v1's, untouched, and the v2 features are layered on top.
* `tools_dev/build_old_notch.py` does the same for `platforms/macos/notch.py`.
* `tools_dev/verify_old_design.py` diffs the computed style of 21 elements + 14
  CSS variables against a fresh v1 instance: **0 differences**, except the two
  documented ones (`--dim3/--dim4` raised to AA, the toast's 8 px icon gap).
* `JDIVE_NOTCH_X` / `JDIVE_NOTCH_Y` park the notch somewhere else (a second
  display, or off the centre when another app owns the notch spot).
* `python3 tools_dev/verify_all.py --v1 http://127.0.0.1:8902` runs every check
  in one go (9 suites) and prints one table.

### The notch: Record, Stop, Expand — and the way back

```
┌───────────────────────────────────────────────┐
│ ◉ Jdive   ● listening…      ▂▅▃▇▅   [🎙] [■]  │   330 × 40, the original pill
└───────────────────────────────────────────────┘
        click anywhere else on the pill → the panel (470 × 640)

┌───────────────────────────────────────────────┐
│ ◉ Jdive   ● idle         ▂▅▃▇▅ [🎙][■][⤢][⌃]│   the panel: the minimal UI
├───────────────────────────────────────────────┤
│           the Jdive app, compact               │   (Record · Stop · Expand · Notch)
└───────────────────────────────────────────────┘
        [⤢] Expand → the full app display (940 × 784, drag the corner to resize)
        [⌃] Back to the notch → the pill (330 × 40), from the panel or the full app

  [🎙] Record  tap once: the mic opens, a small waveform runs, and the message
               is sent by itself ~2 s after you stop talking
  [■]  Stop    cancels the recording (nothing is sent), the run, or the voice
  [⤢]  Expand  only in the panel: opens the full app display, and puts it back
               (it turns into "Collapse")
  [⌃]  Notch   the way back: the panel or the full app → the pill.  It is the
               right-most button, and it is never shown in the pill itself.
  Tap the bar  the top of the notch opens the panel; the top of the panel or of
               the full app goes straight back to the notch.  Dragging the bar
               still moves the window (a press that travels is a drag, not a
               tap).  Double-click on the panel's bar grows it to the full app;
               Escape always collapses to the notch.
```

Replies are **spoken while the notch is collapsed** and printed when the panel
is open.  Settings ▸ Voice has the switch for the auto-send.

### Themes

`Dark · Light · Transparent glass` — the theme button cycles through all three
and Appearance has a chip for each.  Glass makes the page and the notch
see-through while the composer, sidebar, bubbles and buttons keep a readable
surface (plus a 22 px backdrop blur).

## Quick start

```bash
python3 app.py                       # the app: notch window + local server
python3 app.py --port 8810           # or: JDIVE_PORT=8810 python3 app.py
python3 app.py --selftest            # 19 sections - must exit 0
JDIVE2_HOME=/tmp/jdive-test python3 app.py   # sandboxed data folder
```

* **Data folder:** `~/.jdive2` - v2 is a fresh app: no v1 chats, history or
  skills are carried over (opt in to the rest with `JDIVE2_MIGRATE=1`).  The
  one exception is **API keys**: on the very first run, if this install has no
  keys at all and `~/.jmak5/settings.json` has some, they are copied once
  (with the provider they belong to) and the start-up log says so.  It never
  runs again (`_v1_credentials_checked` in `settings.json`).
* **Port:** `8792` by default (v1 owns 8791, so both can run at once).
* **Layout:** `core/` (config - design - capabilities) - `agent/` (the loop) -
  `platforms/macos/` (notch - push-to-talk) - `j4/` (the feature hub).
  The old top-level names are shims, so every import keeps working.

---

## The new features

All of them live in `j4/` and are reachable from the sidebar.

| # | Feature | Module | Routes |
| --- | --- | --- | --- |
| 3 | Multi-agent system + personalities | `j4/agents.py` | `agents*` |
| 4 | Context awareness + self-correction | `j4/cognition.py` | `cognition/context*`, `cognition/selfcheck*` |
| 5 | Task planning + long-term memory | `j4/cognition.py` | `cognition/plan*`, `cognition/memory*` |
| 6 | Agent-activity warning + visual mouse | `j4/overlay.py` + UI | `overlay*` |
| 7 | Agent browser + code editor | `j4/devenv.py` | `devenv/browser*`, `devenv/code*` |
| 8 | Workflow automation engine | `j4/workflow.py` | `workflows*` |
| 9 | Multi-agent collaboration | `j4/agents.py` | `agents/collab*` |
| 10 | System intelligence & monitoring | `j4/sysmon.py` | `monitor*` |
| 11 | Knowledge base + personal memory | `j4/knowledge.py` | `knowledge*` |
| 12 | Brain Box + continuous mode | `j4/brainbox.py` | `brainbox*` |
| 13 | Web apps: integrations | `j4/integration.py` | `integrations*` |
| 14 | Security & permissions | `j4/security.py` | `security*` |
| 15 | Global AI overlay | `j4/overlay.py` | `overlay/show`, `overlay/hide`, `overlay/toggle` |
| 16 | Background agent mode | `j4/overlay.py` | `background*` |
| 17 | Local AI models (Ollama …) | `j4/devenv.py` | `devenv/models*` |
| 18 | Task replay | `j4/workspaces.py` | `replays*` |
| 19 | Project / session workspaces | `j4/workspaces.py` | `projects*` |
| 20 | Resizable panels · dashboard · alerts | `j4/dashboard.py` | `dashboard*`, `notifications*` |

`j4/__init__.py` is the hub: it imports each module, collects its `GET` /
`POST` routes, mounts them at `/api/j4/<route>` and gives every module the live
app handles at boot (`run_agent`, `call_tool`, `cancel_run`, the event bus).
A module that fails to import is skipped and reported by `/api/j4/health`
— it can never take the app down.

`j4_ui.py` holds the CSS/JS the page needs. `app.py` appends it with one
`WEB_HTML.replace("</body>", …)`, so the original HTML is untouched.

### Where the new features hook into the existing agent

| hook | file | what it does |
| --- | --- | --- |
| system prompt | `brain.py` | context, memory, personal profile, knowledge, project and integration blocks |
| tool dispatch | `brain.py` | `security.gate_tool()` before, `workspaces.record_action()` after |
| run start / end | `brain.py` | overlay activity + replay begin/end |
| `/api/run` | `app.py` | `brainbox.build_prefix()` appended to the message |
| Hard Stop | `app.py` | stops j4 workers, continuous mode and the overlay |
| `/api/j4/*` | `app.py` | 51 GET + 107 POST routes |

Every hook is wrapped in `try/except`, so a failure in one of them leaves the
original behaviour intact.

---

## Defaults worth knowing

* **Security is least-privilege by default (v2).** Every tool maps to one of
  **13 capabilities** (`fs.read`, `fs.write`, `fs.delete`, `shell.exec`,
  `net.fetch`, `app.launch`, `app.install`, `device.control`, `messaging`,
  `system.settings`, `financial`, `secrets`, `code.extend`) with an explicit
  **allow / ask / deny**. Writes only land in `~/Documents`, `~/Desktop`,
  `~/Downloads` (plus the data folder and temp) - configurable. `rm`, `mv`,
  `chmod`, a shell redirect out of the work folders, POST/PUT requests,
  messaging, app installs and anything financial **ask** first. The v1
  blocklist (catastrophic commands, protected paths, blocked apps) still runs
  on top as a second layer. Change anything in
  **Settings > Security > Capabilities** - or set the mode to `permissive`
  to get the v1 behaviour back.
* **Jdive's own data folder is always writable**, whatever `allowed_roots` says.
* **Continuous mode, collaborations, workflows and background tasks need a
  model runner.** Without an API key they are planned/saved and say so honestly
  instead of pretending to have run.
* **The global hotkey needs Accessibility permission.** macOS refuses to create
  a keyboard event tap without it (the app's own push-to-talk has the same
  requirement). Until it is granted, the overlay opens from the ✦ Overlay
  button or **Alt+Space** inside the app, and the API reports the exact reason.

## Verifying it yourself

```bash
python3 app.py --selftest        # sections [14]–[18] are the new ones
python3 app.py                   # the real app (native window)
```

The selftest now runs 19 sections, including `[17] Jdive feature hub`, which
exercises every one of the 20 feature areas against a temporary data folder
(real HTTP calls, real file writes, real rollbacks, real vault encryption).

---

## Layout fix — scrollable rail, resizing never hides a menu (CSS only)

Reported symptom: on a 720p-high window the sidebar's nav list ran past the
bottom of the window, so **Settings / Plugins / Schedules / Learned approaches
and the 10 Jdive panels below them — plus the device bar — were unreachable**.
The chat list had been squeezed to 8 px to make room.

What changed — **styling only, no logic, no computation, no routes, no JS**:

* `app.py` — one new commented block, `/* LAYOUT FIT … */`, placed just before
  the existing `RESPONSIVE` block:
  * `#side-foot` / `#actions` / `#device-bar` are now shrink-safe; the nav list
    scrolls inside the rail and the device bar stays pinned to the bottom.
  * `#side-foot` is capped at `min(calc(100% - 250px), 74%)`, which always
    leaves ~139 px of the rail for the chat list (`#side-scroll`), which keeps
    its own scrollbar.
  * `#sidebar` is capped at `86vw`, so a rail dragged very wide can no longer
    eat a small window.
  * `#header` gets `flex-wrap:wrap`, so its buttons wrap instead of being
    pushed off the edge (verified: it still renders as a single 54 px row at
    1320/1280/1024/940/900 px — nothing changes visually on the desktop).
  * thin scrollbars for the two scroll areas.
* `j4_ui.py` — two CSS one-liners:
  * `#sidebar{position:relative}` (the sidebar resize grip's positioning
    context) is now scoped to `@media (min-width:861px)`. Below 861 px `app.py`
    turns the rail into a `position:fixed` off-canvas drawer, and the old
    unscoped rule was silently overriding that — so the ☰ drawer was broken
    (the rail just slid off-screen and still ate layout width). The drawer
    works again; the resize grip still works on the desktop layout.
  * `#j4-right` (the slide-out live dashboard) gets `max-width:96vw`.

Verified with Playwright against the running app, in **Chromium and Firefox**,
at 1600×1000, 1440×900, 1320×900 (native window default), 1280×800, 1280×720,
1100×700, 1024×700, 940×620 (native window minimum), 900×650, 860×640,
800×600, 720×560, 640×520, 560×480 and 480×430: **no clipped or unreachable
button in the rail, the header or the composer**, no horizontal document
overflow, the nav list scrollable when it needs to be, the device bar always
visible. Also exercised for real: mouse-wheel scrolling of both lists, a click
on a nav button opening its panel, a drag of the sidebar resize grip
(296 → 356 px, and the stored width was put back to 236), the theme toggle and
the rail collapse/expand. `python3 app.py --selftest` → 19/19 sections, exit 0.

---

## Installing Jdive as a macOS app

```
./build_mac.sh          # → dist/Jdive.app  +  dist/Jdive-5.0.0.dmg
```

`build_mac.sh` runs five steps and stops on the first failure (v2 app icon: `jdive2_icon.icns`):

1. `python3 app.py --selftest` (source, 19 sections)
2. PyInstaller → `dist/Jdive.app` (from `Jdive.spec`)
3. bundle checks — executable, `plutil -lint`, `codesign --verify --deep --strict`
4. **the selftest again, inside the frozen bundle** (`…/MacOS/Jdive --selftest`,
   verdict = exit code, output in `~/Library/Logs/Jdive/jmak.log`)
5. the installer `dist/Jdive-5.0.0.dmg` — Jdive.app + an `Applications`
   symlink + a Read Me, verified with `hdiutil verify`

Install: open the `.dmg`, drag **Jdive** onto **Applications**. Double-click it
from Applications / Launchpad — it opens in its own window, no Terminal, no
browser tab. Data stays in `~/.jmak5`.

### What the bundle is

| | |
|---|---|
| identifier / version | `com.jmak5.app` · 4.0.0 |
| executable | `Contents/MacOS/Jdive` (x86_64, windowed: no console) |
| UI | pywebview 6.2.1 → WKWebView, 1320×900, min 940×620 |
| logs | `~/Library/Logs/Jdive/jmak.log` |
| data | `~/.jmak5` (`JMAK5_HOME` overrides it) |
| bundled | pyobjc (AppKit/WebKit/Quartz/Vision/Speech/AVFoundation), psutil, cryptography, numpy, sounddevice, pynput, bottle, PIL |
| signing | ad-hoc (`codesign --deep`) — runs locally; not notarised |

### Notes for a packaged build

* The app is **ad-hoc signed**. A copy that travelled through AirDrop or a
  download gets a quarantine flag and macOS will refuse the first launch:
  right-click ▸ **Open** once, or
  `xattr -dr com.apple.quarantine /Applications/Jdive.app`. A copy made on the
  same Mac (or installed from the local `.dmg`) has no quarantine flag and
  opens straight away.
* `jmak_launcher.py` (the frozen entry point) adds the standard Homebrew
  locations to `PATH`, because an app opened from Finder only gets
  `/usr/bin:/bin:/usr/sbin:/sbin` — without that `cliclick`, `node`, `ollama`
  and `brew` would look "not installed" in the GUI although they work in a
  terminal.
* `j4/devenv.py` resolves a real `python3` for the code editor's syntax check
  and Run button when it is running frozen, and falls back to an in-process
  `compile()` for the check when the Mac has no Python at all.
* macOS permission prompts (Accessibility, Screen Recording, Microphone) are
  granted per app: the first time you use those features in **Jdive.app** you
  will be asked again — grant them in System Settings ▸ Privacy & Security.
* `LSMultipleInstancesProhibited` is set: clicking the icon while Jdive is
  already running brings the existing window forward. If the default port
  8791 is busy the app picks a free one and logs it.

---

## Sky voice bar — voice-only floating window (`j4/skyvoice.py`)

A small always-on-top glass bar that floats over every app with **one control:
the mic**. Tap it → Jdive is listening in the same frame. Tap again → the
sentence is sent to the agent, the answer is written in the bar and spoken out
loud. No text box, no history, no keyboard.

* Sidebar ▸ **Sky voice** (or `POST /api/j4/sky/show` · `sky/toggle` · `sky/hide`)
* Global shortcut: **⌥Space** (needs Accessibility permission, like the rest of
  Jdive's global keys; the API reports the exact reason when it is missing)
* The bar is an AppKit `NSPanel`: borderless, non-activating, status level,
  joins all Spaces, visible over full-screen apps, `acceptsFirstMouse_` so the
  **first** click works while another app is still key. It is drawn entirely in
  `drawRect:` — no subviews, no web view.

### Why the click is instant — measured, not claimed

`python3 _sky_bench.py` (same machine, same moment):

| what                                            | before      | in the bar |
|-------------------------------------------------|-------------|------------|
| click → microphone hot (`ptt.start_recording`)   | 553 / 171 / 74 ms | **1.48 – 2.36 ms** (median 1.74 ms) |
| reap: release → text (`ptt.stop_recording`)      | 2110 ms     | returns on the recogniser's final result, ≤ 2 s ceiling |
| one-off cost paid when the **bar is shown**      | —           | ~1.1 s (`arm()` + two priming utterances) |
| UI painted before any audio work                 | —           | 0.79 ms paint + 2.39 ms mic arm, measured inside `mouseDown_` |

The whole one-off cost (SFSpeechRecognizer 202 ms, `AVAudioEngine.inputNode()`
216 ms, `engine.start` 110 ms, plus the speech service's first-connect 112 ms)
is paid **once at show time**, because the microphone is kept warm: the audio
engine runs while the bar is visible and simply receives no recognition request
until you tap. macOS shows its orange microphone dot for that whole time, so
the engine is released the instant the bar is hidden, and `keep_warm` can be
switched off (`POST /api/j4/sky/settings {"keep_warm": false}`).

### API

| route | what it does |
|---|---|
| `GET  /api/j4/sky` | full state: `phase` (idle/listening/stopping/thinking/speaking/error), live `transcript`, `reply`, `hot_ms`, `paint_ms`, `stop_ms`, `run_ms`, frame, hotkey status |
| `POST /api/j4/sky/show` · `sky/hide` · `sky/toggle` | show / hide the native panel (show arms and primes the mic) |
| `POST /api/j4/sky/listen` · `sky/stop` · `sky/interrupt` | drive the microphone (click semantics: `sky/click` is the one-button action) |
| `POST /api/j4/sky/settings` | `enabled`, `hotkey`, `keep_warm`, `auto_send`, `auto_speak`, `show_latency`, `width`, `height`, `margin_bottom` |
| `POST /api/j4/sky/hotkey` | (re)register the global shortcut |

### Verifying it

```bash
python3 -c "import j4.skyvoice as s; raise SystemExit(s._selftest())"  # headless state machine
python3 _sky_bench.py        # arm cost, click cost, comparison with ptt.py
python3 _sky_click_test.py   # a real NSEvent -> mouseDown_ on the real panel
python3 _sky_shot.py         # screenshots every phase to _sky_shots/
python3 _sky_ocr.py _sky_shots/2_listening_crop.png   # reads the text off the PNG
```

The bar falls back to the app's hold-to-talk engine when Apple Speech is
unavailable, and every AppKit call is wrapped, so a browser-only run or a
headless test still answers every route (and says why there is no panel).

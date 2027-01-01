s = open('README.md', encoding='utf-8').read()
head_old = s[:s.index("## The new features")]
head_new = """# Jdive v2 — Full + Test + Development files
[![How it works](https://www.gitskins.com/api/badge/diagram?repo=aycodewith-tech/jmak5-1)](https://www.gitskins.com/aycodewith-tech/jmak5-1)

This build takes the macOS agent harness to **Jdive v2: a full AI agent automation
harness**. 20 feature areas, a rewritten notch shell, a capability-based security
model and one shared design system.

> **What changed in v2 -> [`Jdive_NOTES.md`](Jdive_NOTES.md)** (security model,
> package layout, port, data folder, design tokens, icons, markdown + streaming,
> the notch spec, the native Swift bar, and the verification table).

## Quick start

```bash
python3 app.py                       # the app: notch window + local server
python3 app.py --port 8810           # or: JDIVE_PORT=8810 python3 app.py
python3 app.py --selftest            # 19 sections - must exit 0
JDIVE2_HOME=/tmp/jdive-test python3 app.py   # sandboxed data folder
```

* **Data folder:** `~/.jdive2` - v2 is a fresh app and never touches v1's
  `~/.jmak5` (opt in with `JDIVE2_MIGRATE=1`).
* **Port:** `8792` by default (v1 owns 8791, so both can run at once).
* **Layout:** `core/` (config - design - capabilities) - `agent/` (the loop) -
  `platforms/macos/` (notch - push-to-talk) - `j4/` (the feature hub).
  The old top-level names are shims, so every import keeps working.

---

"""
s = s.replace(head_old, head_new, 1)

old = """* **Security is permissive out of the box** so the app behaves exactly as it did
  before, *except* for the things the brief asked to block: catastrophic
  commands (`rm -rf /`, `sudo`, `curl | sh`, ...), protected system paths
  (`/System`, `/usr/bin`, `~/.ssh`, ...), blocked apps (Terminal, Keychain,
  1Password, ...) and confirmation before deleting files or anything financial.
  Flip any area to `ask` or `deny` in **Settings • Security • Permissions**."""
new = """* **Security is least-privilege by default (v2).** Every tool maps to one of
  **13 capabilities** (`fs.read`, `fs.write`, `fs.delete`, `shell.exec`,
  `net.fetch`, `app.launch`, `app.install`, `device.control`, `messaging`,
  `system.settings`, `financial`, `secrets`, `code.extend`) with an explicit
  **allow / ask / deny**. Writes only land in `~/Documents`, `~/Desktop`,
  `~/Downloads` (plus the data folder and temp) - configurable. `rm`, `mv`,
  `chmod`, a shell redirect out of the work folders, POST/PUT requests,
  messaging, app installs and anything financial **ask** first. The v1
  blocklist (catastrophic commands, protected paths, blocked apps) still runs
  on top as a second layer. Change anything in
  **Settings • Security • Capabilities** - or set the mode to `permissive` to
  get v1 behaviour back."""
if old in s:
    s = s.replace(old, new, 1)
else:
    print("!! security paragraph not found")

s = s.replace("python3 app.py --selftest        # sections [14]-[18] are the new ones",
              "python3 app.py --selftest        # 19 sections")
s = s.replace("The selftest now runs 18 sections", "The selftest now runs 19 sections")
s = s.replace("(source, 18 sections)", "(source, 19 sections)")
s = s.replace("Your data lives in  ~/.jmak5", "Your data lives in  ~/.jdive2")
s = s.replace("`build_mac.sh` runs five steps and stops on the first failure:",
              "`build_mac.sh` runs five steps and stops on the first failure (v2 app icon: `jdive2_icon.icns`):")
open('README.md', 'w', encoding='utf-8').write(s)
print("README updated · jmak5 mentions left:", s.count("jmak5"))

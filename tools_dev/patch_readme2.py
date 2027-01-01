lines = open('README.md', encoding='utf-8').read().split('\n')
start = next(i for i, l in enumerate(lines)
             if l.startswith('* **Security is permissive out of the box**'))
end = next(i for i, l in enumerate(lines)
           if l.startswith("* **Jdive's own data folder is always writable**"))
new = [
 "* **Security is least-privilege by default (v2).** Every tool maps to one of",
 "  **13 capabilities** (`fs.read`, `fs.write`, `fs.delete`, `shell.exec`,",
 "  `net.fetch`, `app.launch`, `app.install`, `device.control`, `messaging`,",
 "  `system.settings`, `financial`, `secrets`, `code.extend`) with an explicit",
 "  **allow / ask / deny**. Writes only land in `~/Documents`, `~/Desktop`,",
 "  `~/Downloads` (plus the data folder and temp) - configurable. `rm`, `mv`,",
 "  `chmod`, a shell redirect out of the work folders, POST/PUT requests,",
 "  messaging, app installs and anything financial **ask** first. The v1",
 "  blocklist (catastrophic commands, protected paths, blocked apps) still runs",
 "  on top as a second layer. Change anything in",
 "  **Settings > Security > Capabilities** - or set the mode to `permissive`",
 "  to get the v1 behaviour back.",
]
lines[start:end] = new
s = '\n'.join(lines)
s = s.replace("`python3 app.py --selftest` → 18/18 sections, exit 0.",
              "`python3 app.py --selftest` → 19/19 sections, exit 0.")
open('README.md', 'w', encoding='utf-8').write(s)
print("replaced lines", start + 1, "-", end, "| 18/18 left:", s.count("18/18"))

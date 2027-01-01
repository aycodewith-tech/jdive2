#!/usr/bin/env python3
"""One command: rebuild the page from v1 + splice it into app.py."""
import subprocess
import sys

HERE = __file__.rsplit("/", 1)[0]

subprocess.run([sys.executable, HERE + "/build_old_page.py"], check=True)

new = open("/tmp/j2/newpage.txt", encoding="utf-8").read()
app = open("app.py", encoding="utf-8").read()
s = app.index("WEB_HTML = r'''")
e = app.index("</html>'''", s) + len("</html>'''")
app = app[:s] + new + app[e:]
open("app.py", "w", encoding="utf-8").write(app)
import ast
ast.parse(app)
print("spliced into app.py — parses OK ·", new.count("\n"), "page lines")

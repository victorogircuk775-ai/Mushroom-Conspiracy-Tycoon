# -*- coding: utf-8 -*-
"""Кладе PNG у SHEETS_B64 гри під заданим ім'ям (додає або оновлює).

  python3 tools/embed_sheet.py ім'я шлях.png [ще_ім'я шлях.png ...]
"""
import base64, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAME = os.path.join(ROOT, "chapter2_60.html")
s = open(GAME, encoding="utf-8").read()
args = sys.argv[1:]
assert len(args) % 2 == 0, "пари ім'я-файл"
for name, path in zip(args[::2], args[1::2]):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    i = s.index("const SHEETS_B64 = {")
    j = s.index("\n};", i)
    block = s[i:j]
    pat = re.compile(r'^(\s*)%s:\s*"[A-Za-z0-9+/=]+",?' % re.escape(name), re.M)
    if pat.search(block):
        block = pat.sub(lambda m: '%s%s: "%s",' % (m.group(1), name, b64), block, count=1)
        print("оновлено", name)
    else:
        head = "const SHEETS_B64 = {"
        block = block.replace(head, head + '\n  %s: "%s",' % (name, b64), 1)
        print("додано", name)
    s = s[:i] + block + s[j:]
open(GAME, "w", encoding="utf-8").write(s)

# -*- coding: utf-8 -*-
"""Кладе нові спрайти з assets/items у ITEM_B64 гри (додає або оновлює)."""
import base64, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAME = os.path.join(ROOT, "chapter2_60.html")
ITEMS = os.path.join(ROOT, "assets/items")

s = open(GAME, encoding="utf-8").read()
i = s.index("const ITEM_B64 = {")
j = s.index("};", i)
block = s[i:j]
added = updated = 0
for f in sorted(os.listdir(ITEMS)):
    if not f.endswith(".png"):
        continue
    key = f[:-4]
    b64 = base64.b64encode(open(os.path.join(ITEMS, f), "rb").read()).decode()
    pat = re.compile(r'"%s":\s*"[A-Za-z0-9+/=]+"' % re.escape(key))
    if pat.search(block):
        block = pat.sub('"%s": "%s"' % (key, b64), block)
        updated += 1
    else:
        block = block + ', "%s": "%s"' % (key, b64)
        added += 1
s = s[:i] + block + s[j:]
open(GAME, "w", encoding="utf-8").write(s)
print("додано", added, "оновлено", updated)

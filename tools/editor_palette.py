#!/usr/bin/env python3
"""Розбирає аркуші паків на записи палітри редактора.

Два способи. Тайлові аркуші (підлога, стіни) ріжемо по сітці 16 — там кожна
клітинка самодостатня. Аркуші реквізиту ріжемо на зв'язні плями: інакше
скриня розпалася б на чотири шматки, які довелось би складати руками.
"""
import json, sys
from collections import deque
from PIL import Image

PACKS = sys.argv[1]
OUT   = sys.argv[2]

V  = PACKS + "/Pixel_Lands_Village/Pixel Lands Village/"
D  = PACKS + "/Pixel Lands Dungeons/"
CV = PACKS + "/Cute_Fantasy_Volcano/Cute_Fantasy_Volcano/"

def tiles(path, sheet, cat, prefix, name, skip_rows=()):
    """Кожна непорожня клітинка 16x16 — окремий запис."""
    im = Image.open(path).convert("RGBA"); px = im.load()
    out = []
    for ty in range(im.size[1] // 16):
        if ty in skip_rows: continue
        for tx in range(im.size[0] // 16):
            n = sum(1 for j in range(16) for i in range(16) if px[tx*16+i, ty*16+j][3] > 8)
            if n < 40: continue                     # майже порожня — пропускаємо
            out.append({"id": f"{prefix}_{tx}_{ty}", "name": f"{name} {tx}·{ty}",
                        "sheet": sheet, "fr": [tx*16, ty*16], "w": 16, "h": 16, "cat": cat})
    return out

def blobs(path, sheet, cat, prefix, name, maxw=96, maxh=128):
    """Зв'язні плями непрозорих пікселів — по одному запису на предмет."""
    im = Image.open(path).convert("RGBA"); px = im.load()
    W, H = im.size
    seen = bytearray(W*H)
    out = []
    for y0 in range(H):
        for x0 in range(W):
            if seen[y0*W+x0] or px[x0,y0][3] <= 8: continue
            q = deque([(x0,y0)]); seen[y0*W+x0] = 1
            minx=maxx=x0; miny=maxy=y0; n=0
            while q:
                x,y = q.popleft(); n += 1
                if x<minx: minx=x
                if x>maxx: maxx=x
                if y<miny: miny=y
                if y>maxy: maxy=y
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                    a,b = x+dx, y+dy
                    if 0<=a<W and 0<=b<H and not seen[b*W+a] and px[a,b][3] > 8:
                        seen[b*W+a] = 1; q.append((a,b))
            w, h = maxx-minx+1, maxy-miny+1
            if n < 24 or w > maxw or h > maxh: continue     # пил і завеликі злиття
            out.append({"id": f"{prefix}_{minx}_{miny}", "name": f"{name} {minx}·{miny}",
                        "sheet": sheet, "fr": [minx, miny], "w": w, "h": h, "cat": cat})
    return out

res = []
# --- стіни: тайлові аркуші ---
# walls.png з паку села не беремо: це не стіни, а конструктор — шматки, з
# яких треба скласти будинок. У редакторі, де кладуть готові речі, з них
# користі немає, а в палітру вони давали 390 кнопок.
res += tiles(V + "windows_doors.png", "vwindows", "wall", "wd", "Вікно/двері")
res += tiles(D + "floors_walls.png",  "dg_fw",    "wall", "dw", "Стіна данжеона")
# --- данжеон: увесь реквізит однією категорією ---
res += blobs(D + "objects.png",       "dg_obj",   "dungeon", "dg", "Данжеон")
# --- вулкан ---
res += blobs(CV + "Volcano_Props/Volcano_Rocks.png",  "volc_rocks",  "volc", "vr", "Камінь")
res += blobs(CV + "Volcano_Props/Volcano_Plants.png", "volc_plants", "volc", "vp", "Рослина")
res += blobs(CV + "Volcano_Props/Volcano_Fence.png",  "volc_fence",  "fence", "vf", "Паркан вулкана")

json.dump(res, open(OUT, "w"), ensure_ascii=False)
from collections import Counter
print(Counter(r["cat"] for r in res), "разом", len(res))

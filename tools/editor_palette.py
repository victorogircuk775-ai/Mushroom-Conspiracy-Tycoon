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

def _mask(path):
    im = Image.open(path).convert("RGBA"); px = im.load(); W, H = im.size
    m = bytearray(W*H)
    for y in range(H):
        for x in range(W):
            if px[x,y][3] > 8: m[y*W+x] = 1
    return m, W, H

def _components(m, W, H, minpx=20):
    seen = bytearray(W*H); out = []
    for y0 in range(H):
        for x0 in range(W):
            if seen[y0*W+x0] or not m[y0*W+x0]: continue
            q = deque([(x0,y0)]); seen[y0*W+x0] = 1
            mnx=mxx=x0; mny=mxy=y0; n=0
            while q:
                x,y = q.popleft(); n += 1
                if x<mnx: mnx=x
                if x>mxx: mxx=x
                if y<mny: mny=y
                if y>mxy: mxy=y
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                    a,b = x+dx, y+dy
                    if 0<=a<W and 0<=b<H and not seen[b*W+a] and m[b*W+a]:
                        seen[b*W+a] = 1; q.append((a,b))
            if n >= minpx: out.append((mnx,mny,mxx-mnx+1,mxy-mny+1))
    return out

def _grid_split(m, W, box, G, maxw, maxh, tol):
    """Ріже пляму по лініях сітки паку там, де через лінію проходить мало
    пікселів.

    Самих лише зв'язних плям мало: предмети в паках стоять по сітці й часто
    торкаються сусіда основою або тінню, і тоді цілий ряд каменів збирався
    в одну пляму 96x25. Різати наосліп теж не можна — велике дерево чи
    книжкова шафа мають лишитись цілими. Тому ріжемо лише там, де перехід
    через лінію сітки тонкий: значить, це стик двох речей, а не тіло однієї.
    """
    x, y, w, h = box
    out = []; stack = [(x, y, w, h)]
    while stack:
        bx, by, bw, bh = stack.pop()
        cut = None
        if bw > maxw:
            best = None
            for gx in range((bx//G+1)*G, bx+bw, G):
                c = sum(1 for j in range(by, by+bh) if m[j*W+gx-1] and m[j*W+gx])
                if c <= max(2, tol*bh) and (best is None or c < best[1]): best = (gx, c)
            if best: cut = ("v", best[0])
        if not cut and bh > maxh:
            best = None
            for gy in range((by//G+1)*G, by+bh, G):
                c = sum(1 for i in range(bx, bx+bw) if m[(gy-1)*W+i] and m[gy*W+i])
                if c <= max(2, tol*bw) and (best is None or c < best[1]): best = (gy, c)
            if best: cut = ("h", best[0])
        if not cut: out.append((bx, by, bw, bh)); continue
        if cut[0] == "v":
            stack.append((bx, by, cut[1]-bx, bh)); stack.append((cut[1], by, bx+bw-cut[1], bh))
        else:
            stack.append((bx, by, bw, cut[1]-by)); stack.append((bx, cut[1], bw, by+bh-cut[1]))
    # кожен шматок підтискаємо до його справжніх пікселів
    tight = []
    for bx, by, bw, bh in out:
        mnx=mny=1<<30; mxx=mxy=-1; n=0
        for j in range(by, by+bh):
            for i in range(bx, bx+bw):
                if m[j*W+i]:
                    n += 1
                    if i<mnx: mnx=i
                    if i>mxx: mxx=i
                    if j<mny: mny=j
                    if j>mxy: mxy=j
        if n >= 20: tight.append((mnx, mny, mxx-mnx+1, mxy-mny+1))
    return tight

def blobs(path, sheet, cat, prefix, name, maxw=20, maxh=20, tol=0.25, cap=(112,144)):
    """Один запис на предмет."""
    m, W, H = _mask(path)
    boxes = []
    for b in _components(m, W, H):
        if b[2] <= maxw and b[3] <= maxh: boxes.append(b)
        else: boxes += _grid_split(m, W, b, 16, maxw, maxh, tol)
    out = []
    for bx, by, bw, bh in boxes:
        if bw > cap[0] or bh > cap[1]: continue
        out.append({"id": f"{prefix}_{bx}_{by}", "name": f"{name} {bx}·{by}",
                    "sheet": sheet, "fr": [bx, by], "w": bw, "h": bh, "cat": cat})
    return out

res = []
# --- стіни: тайлові аркуші ---
# walls.png з паку села не беремо: це не стіни, а конструктор — шматки, з
# яких треба скласти будинок. У редакторі, де кладуть готові речі, з них
# користі немає, а в палітру вони давали 390 кнопок.
# Аркуші стін по клітинках не ріжемо: стіна в редакторі — інструмент, а не
# набір шматків. Вікна й двері села теж не беремо — це той самий конструктор.
# --- данжеон: увесь реквізит однією категорією ---
res += blobs(D + "objects_no_shadows.png", "dg_obj", "dungeon", "dg", "Данжеон")
# Анімовані аркуші: кадри лежать смужками, кожен кадр — окремий запис.
# Редактор кладе статичну картинку, а який саме кадр — вибирає той, хто ставить.
res += blobs(D + "Animations/chests_animated.png",  "dg_chests",  "dungeon", "dgc", "Скриня")
res += blobs(D + "Animations/traps_animated.png",   "dg_traps",   "dungeon", "dgt", "Пастка")
# Свічки: аркуш містить по чотири кадри вогню на кожен світильник, і так
# двічі — помаранчевий і синій. Беремо лише перший кадр кожного: колонки 0
# і 12. Інакше в палітру падає 288 майже однакових кнопок замість 42.
res += [d for d in blobs(D + "Animations/candles_animated.png", "dg_candles",
                         "dungeon", "dgk", "Свічка")
        if d["fr"][0] // 16 in (0, 12)]
res += blobs(D + "Animations/pipes_animated.png",   "dg_pipes",   "dungeon", "dgp", "Труба")
res += blobs(D + "Animations/doors_animated.png",   "dg_doors",   "dungeon", "dgo", "Двері")
# --- вулкан ---
res += blobs(CV + "Volcano_Props/Volcano_Rocks.png",  "volc_rocks",  "volc", "vr", "Камінь")
res += blobs(CV + "Volcano_Props/Volcano_Plants.png", "volc_plants", "volc", "vp", "Рослина")
res += blobs(CV + "Volcano_Props/Volcano_Fence.png",  "volc_fence",  "fence", "vf", "Паркан вулкана")

json.dump(res, open(OUT, "w"), ensure_ascii=False)
from collections import Counter
print(Counter(r["cat"] for r in res), "разом", len(res))

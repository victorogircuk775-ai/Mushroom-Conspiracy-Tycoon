# -*- coding: utf-8 -*-
"""Малює мапу так само, як її збере MapBuilder у Unity.

Unity тут немає, тож єдиний спосіб побачити, що вийде, — намалювати те
саме своїми руками, за тими самими правилами: ті самі таблиці автотайлів,
той самий зсув стежки на пів клітинки, той самий порядок за Y, ті самі
повороти навколо центру. Якщо картинка правильна — правильним буде й те,
що постане в Unity.

  python3 tools/unity_preview.py maps/village.json out.png
"""
import json, math, os, sys
from PIL import Image

D = "unity/MushroomImport/"
TILE = 16
BY = [None, "TL", "TR", "T", "BL", "L", "C", "IN_NW",
      "BR", "C", "R", "IN_NE", "B", "IN_SW", "IN_SE", "C"]

_sheets = {}


def sheet(folder, name):
    key = (folder, name)
    if key not in _sheets:
        p = D + "Art/%s/%s.png" % (folder, name)
        _sheets[key] = Image.open(p).convert("RGBA") if os.path.exists(p) else None
    return _sheets[key]


def load(name):
    return json.load(open(D + "Data/" + name, encoding="utf-8"))["items"]


class Art:
    def __init__(self):
        self.spr = {s["name"]: s for s in load("sprites.json")}
        self.obj = {o["key"]: o for o in load("objects.json")}
        self.paths = {p["index"]: p for p in load("paths.json")}
        self.walls = {w["index"]: w for w in load("walls.json")}
        self.lands = {g["index"]: g for g in load("ground.json")}

    def crop(self, name):
        s = self.spr.get(name)
        if not s:
            return None
        im = sheet(s.get("folder", "Sheets"), s["sheet"])
        if im is None:
            return None
        return im.crop((s["x"], s["y"], s["x"] + s["w"], s["y"] + s["h"]))


def read_map(path):
    m = json.load(open(path, encoding="utf-8"))
    objs = []
    raw = m.get("objects") or {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            x, y = (int(t) for t in k.split(","))
            if isinstance(v, dict):
                objs.append((x, y, v.get("id"), v.get("rot", 0), bool(v.get("flip"))))
            else:
                objs.append((x, y, v, 0, False))
    else:
        for o in raw:
            objs.append((o["x"], o["y"], o.get("key") or o.get("id"),
                         o.get("rot", 0), bool(o.get("flip"))))
    m["objs"] = objs
    return m


def ground_key(land, x, y):
    n, s, w, e = not land(x, y-1), not land(x, y+1), not land(x-1, y), not land(x+1, y)
    if n and s: return "T"
    if w and e: return "L"
    if n and w: return "TL"
    if n and e: return "TR"
    if s and w: return "BL"
    if s and e: return "BR"
    if n: return "T"
    if s: return "B"
    if w: return "L"
    if e: return "R"
    nw, ne, sw, se = (not land(x-1, y-1), not land(x+1, y-1),
                      not land(x-1, y+1), not land(x+1, y+1))
    if se: return "IN_SE"
    if sw: return "IN_SW"
    if ne: return "IN_NE"
    if nw: return "IN_NW"
    return "C"


def render(src, dst, pad=2):
    a = Art()
    m = read_map(src)
    W, H = m["w"], m["h"]

    def cell(arr, x, y):
        if not arr or len(arr) != W * H or x < 0 or y < 0 or x >= W or y >= H:
            return 0
        return arr[y * W + x]

    G  = lambda x, y: cell(m.get("ground"), x, y)
    L  = lambda x, y: G(x, y) != 0
    P  = lambda x, y: cell(m.get("path"), x, y)
    WA = lambda x, y: cell(m.get("wall"), x, y)
    WH = lambda x, y: cell(m.get("wallh"), x, y) or 3

    # ріжемо по тому, що намальовано, — інакше 200x200 це майже сама вода
    xs = [x for y in range(H) for x in range(W) if L(x, y) or P(x, y) or WA(x, y)]
    ys = [y for y in range(H) for x in range(W) if L(x, y) or P(x, y) or WA(x, y)]
    for (x, y, *_rest) in m["objs"]:
        xs.append(x); ys.append(y)
    x0, x1 = max(0, min(xs) - pad), min(W - 1, max(xs) + pad)
    y0, y1 = max(0, min(ys) - pad), min(H - 1, max(ys) + pad)

    cw, ch = (x1 - x0 + 1) * TILE, (y1 - y0 + 1) * TILE
    out = Image.new("RGBA", (cw, ch), (59, 110, 224, 255))

    def put(im, px, py):
        if im is not None:
            out.alpha_composite(im, (int(px - x0 * TILE), int(py - y0 * TILE)))

    # ── земля, вода, суцільні підлоги ───────────────────────────────────
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            k = G(x, y)
            if k and k in a.lands:
                put(a.crop("%s_%s" % (a.lands[k]["sheet"], ground_key(L, x, y))),
                    x * TILE, y * TILE)
            elif not k:
                sh = "water"
                for j in (-1, 0, 1):
                    for i in (-1, 0, 1):
                        g2 = a.lands.get(G(x + i, y + j))
                        if g2 and g2["water"] != "water":
                            sh = g2["water"]
                put(a.crop("%s_%d" % (sh, ((x * 7 + y * 13) & 3) * 4)), x * TILE, y * TILE)
            p = P(x, y)
            if p and p in a.paths and a.paths[p]["solid"]:
                put(a.crop("path%d_C" % p), x * TILE, y * TILE)

    # ── стежка й верх стін: по вершинах, зсув пів клітинки ──────────────
    for y in range(y0, y1 + 2):
        for x in range(x0, x1 + 2):
            cs = [P(x-1, y-1), P(x, y-1), P(x-1, y), P(x, y)]
            for mat in sorted({v for v in cs if v}):
                pd = a.paths.get(mat)
                if not pd or pd["solid"]:
                    continue
                mask = sum(b for b, c in zip((8, 4, 2, 1), cs) if c == mat)
                if BY[mask]:
                    put(a.crop("path%d_%s" % (mat, BY[mask])),
                        x * TILE - TILE // 2, y * TILE - TILE // 2)
            cs = [WA(x-1, y-1), WA(x, y-1), WA(x-1, y), WA(x, y)]
            for kind in sorted({v for v in cs if v}):
                if kind not in a.walls:
                    continue
                mask = sum(b for b, c in zip((8, 4, 2, 1), cs) if c == kind)
                if BY[mask]:
                    im = a.crop("wall%d_%s" % (kind, BY[mask])) or a.crop("wall%d_C" % kind)
                    put(im, x * TILE - TILE // 2, y * TILE - TILE // 2)

    # ── лице стін ───────────────────────────────────────────────────────
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            k = WA(x, y)
            if not k or k not in a.walls or WA(x, y + 1) == k:
                continue
            h = max(1, min(8, WH(x, y)))
            for i in range(h):
                row = 2 if h == 1 else (0 if i == 0 else (2 if i == h - 1 else 1))
                put(a.crop("wall%d_f%d" % (k, row)), x * TILE, (y + i) * TILE)

    # ── речі: хто нижче, той спереду ────────────────────────────────────
    def inset(x, y, oh):
        if not WA(x, y):
            return 0
        hw = max(1, WH(x, y))
        if hw < 2:
            return 0
        return min(hw * TILE / 2 + oh / 2 - TILE, (hw - 1) * TILE)

    drawn = miss = 0
    for (x, y, key, rot, flip) in sorted(m["objs"], key=lambda o: o[1]):
        d = a.obj.get(key) or {}
        cx = (x + 0.5) * TILE

        # Бічний вигляд. Паркан, повернутий як картинка, стає ЛЕЖАЧИМ
        # парканом, а не парканом, що йде вглиб. Для повороту на 90° у паку
        # є окремий спрайт; прогін у ньому — одна клітинка, тому його
        # повторюємо vrep разів.
        if rot in (90, 270) and d.get("vert"):
            vim = a.crop(key + "__v")
            if vim is not None:
                vh = d["vert"][3]
                base = (y + 1) * TILE + inset(x, y, d.get("h", vh))
                for k in range(max(1, d.get("vrep", 1))):
                    put(vim, cx - vim.size[0] / 2, base - k * vh - vim.size[1])
                drawn += 1
                continue

        im = a.crop(key)
        if im is None:
            miss += 1
            continue
        w, h = im.size
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        cy = (y + 1) * TILE + inset(x, y, d.get("h", h)) - h / 2      # центр речі
        if rot:
            im = im.rotate(-rot, expand=True, resample=Image.NEAREST)
        put(im, cx - im.size[0] / 2, cy - im.size[1] / 2)
        drawn += 1

    out.convert("RGB").save(dst)
    print("%s -> %s  %dx%d px, речей %d%s"
          % (os.path.basename(src), dst, cw, ch, drawn,
             (", без спрайта %d" % miss) if miss else ""))


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])

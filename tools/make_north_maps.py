# -*- coding: utf-8 -*-
"""Дві мапи півночі у форматі редактора мап.

  maps/frost_outpost.json — крижане поселення на 31 500 м: пристань, площа,
                            кам'яні хати, крамниця Мези, стражник, люди;
  maps/frozen_throne.json — край світу на 36 000 м: коло з крижаних
                            кристалів і каміння, посередині — король.

Мапи — звичайні JSON редактора, тож їх можна відкрити в mapeditor_16.html
й переробити руками; гра бере їх як є.
"""
import json, math, os, random

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def blob(w, h, cx, cy, rx, ry, seed, rough=0.18):
    """Острів з нерівним берегом: еліпс, край якого гуляє синусами."""
    random.seed(seed)
    ph = [random.random() * 6.28 for _ in range(4)]
    g = [0] * (w * h)
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            a = math.atan2(dy, dx)
            wob = 1 + rough * (math.sin(a * 3 + ph[0]) * 0.5 + math.sin(a * 5 + ph[1]) * 0.3
                               + math.sin(a * 7 + ph[2]) * 0.2)
            if dx * dx + dy * dy <= wob * wob:
                g[y * w + x] = 1
    return g


def carve_path(path, w, pts, width=1):
    """Стежка ламаною між точками, завширшки width клітинок по обидва боки."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(n + 1):
            x = round(x0 + (x1 - x0) * t / max(1, n))
            y = round(y0 + (y1 - y0) * t / max(1, n))
            for dy in range(-width + 1, width):
                for dx in range(-width + 1, width):
                    path[(y + dy) * w + (x + dx)] = 1


def outpost():
    W, H = 72, 54
    g = blob(W, H, 36, 27, 29, 21, seed=31)
    path = [0] * (W * H)
    obj = {}
    # головна вулиця: від пристані на півдні вгору до площі й уздовж хат
    carve_path(path, W, [(36, 46), (36, 30), (36, 24)], width=1)
    carve_path(path, W, [(16, 24), (56, 24)], width=1)
    # хати рядом над вулицею (якір — нижній край по центру)
    for x, h in ((19, "vbs_stone1"), (29, "vbs_long1"), (43, "vbs_stone2"), (53, "vbs_house8")):
        obj["%d,22" % x] = h
    # люди перед хатами
    obj["21,25"] = "npc_meza"
    obj["31,25"] = "npc_janik"
    obj["45,25"] = "npc_julz"
    obj["38,40"] = "npc_guard"       # стоїть на вулиці коло пристані
    # ліхтарі, колодязь, вказівник, ящики
    for x in (24, 34, 40, 50):
        obj["%d,26" % x] = "vo_lamp"
    obj["40,31"] = "vo_well"
    obj["34,42"] = "vo_signpost"
    obj["25,30"] = "vo_crates"
    obj["47,30"] = "s_snowman"
    # ялини й каміння по краю острова
    random.seed(7)
    for _ in range(140):
        x, y = random.randrange(W), random.randrange(H)
        if not g[y * W + x] or path[y * W + x]:
            continue
        # тримаємось подалі від хат, вулиці й людей
        if 14 <= x <= 58 and 12 <= y <= 33:
            continue
        if 30 <= x <= 42 and y >= 28:
            continue
        # лише вглибині острова, не на самому березі
        if not all(g[(y + dy) * W + (x + dx)] for dy in (-2, 0, 2) for dx in (-2, 0, 2)
                   if 0 <= x + dx < W and 0 <= y + dy < H):
            continue
        k = "%d,%d" % (x, y)
        if any(abs(x - int(o.split(",")[0])) < 3 and abs(y - int(o.split(",")[1])) < 3 for o in obj):
            continue
        r = random.random()
        obj[k] = ("s_pine_big" if r < 0.35 else "s_pine_small" if r < 0.62 else
                  "s_rock_big" if r < 0.74 else "s_bush" if r < 0.86 else
                  "s_rock_small" if r < 0.95 else "s_dead_tree")
    return {"version": 1, "game": "mushroom-conspiracy-tycoon", "w": W, "h": H,
            "ground": g, "path": path, "wall": [0] * (W * H), "wallh": [0] * (W * H),
            "objects": obj}


def throne():
    W, H = 64, 56
    g = blob(W, H, 32, 28, 25, 22, seed=36, rough=0.12)
    obj = {}
    # трон просто за спиною короля (король стоїть у 32,28)
    obj["32,27"] = "s_throne"
    # щільне коло з кристалів довкола арени, з проходом на півдні
    N = 30
    for i in range(N):
        a = i / N * 2 * math.pi
        if math.sin(a) > 0.96:                # південь — вхід завширшки в три кроки
            continue
        x = round(32 + math.cos(a) * 15)
        y = round(28 + math.sin(a) * 12)
        obj["%d,%d" % (x, y)] = "s_rock_big" if i % 4 == 2 else "s_crystal"
    # голі дерева й каміння за колом, але не на стежці до входу
    random.seed(11)
    for _ in range(70):
        x, y = random.randrange(W), random.randrange(H)
        if not g[y * W + x]:
            continue
        dx, dy = (x - 32) / 15, (y - 28) / 12
        if dx * dx + dy * dy < 1.5:
            continue
        if 27 <= x <= 37 and y >= 38:
            continue
        if not all(g[(y + ddy) * W + (x + ddx)] for ddy in (-2, 0, 2) for ddx in (-2, 0, 2)
                   if 0 <= x + ddx < W and 0 <= y + ddy < H):
            continue
        if any(abs(x - int(o.split(",")[0])) < 3 and abs(y - int(o.split(",")[1])) < 3 for o in obj):
            continue
        obj["%d,%d" % (x, y)] = random.choice(["s_dead_tree", "s_rock_big", "s_rock_small",
                                               "s_crystal", "s_dead_tree", "s_pine_small"])
    return {"version": 1, "game": "mushroom-conspiracy-tycoon", "w": W, "h": H,
            "ground": g, "path": [0] * (W * H), "wall": [0] * (W * H), "wallh": [0] * (W * H),
            "objects": obj}


if __name__ == "__main__":
    for name, m in (("frost_outpost", outpost()), ("frozen_throne", throne())):
        p = os.path.join(ROOT, "maps", name + ".json")
        json.dump(m, open(p, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
        print(name, m["w"], "x", m["h"], "суші", sum(m["ground"]), "речей", len(m["objects"]))

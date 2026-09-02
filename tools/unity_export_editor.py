# -*- coding: utf-8 -*-
"""Доливає в експорт під Unity те, що є лише в редакторі мап.

Данжеон у грі не існує: його стіни, підлоги, отруйна вода й 396 предметів
живуть тільки в mapeditor_16.html. Тому експорт іде у два заходи —
спершу tools/unity_export.py бере гру, потім цей скрипт додає редактор.

Що додається:
  * аркуші, яких у грі немає (dg_fw, dg_obj, пастки, вулканічні тощо);
  * 695 предметів редактора замість 244 ігрових;
  * 21 матеріал стежки й підлоги;
  * 7 видів стін — верх автотайлом і три ряди лиця;
  * 5 типів землі.

Іменування спрайтів навмисно плоске: path7_TL, wall3_C, wall3_f0,
island_TL. Так C# шукає їх за іменем і не тягне з собою жодних таблиць.
"""
import base64, json, os, sys

ROOT = "unity/MushroomImport"
TILE = 16

# ключі автотайлу — ті самі, що в грі й редакторі
KEYS = ["TL", "T", "TR", "L", "C", "R", "BL", "B", "BR",
        "IN_SE", "IN_SW", "IN_NE", "IN_NW"]
TOP_KEYS = ["TL", "T", "TR", "L", "R", "C", "IN_NW", "IN_NE"]


def write_png(path, b64):
    raw = base64.b64decode(b64)
    open(path, "wb").write(raw)
    return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")


def load(name):
    return json.load(open(os.path.join(ROOT, "Data", name), encoding="utf-8"))


def save(name, items):
    json.dump({"items": items},
              open(os.path.join(ROOT, "Data", name), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def rect(sheet, name, x, y, w=TILE, h=TILE, pivot=(0.5, 0.5), folder="Sheets"):
    return {"sheet": sheet, "name": name, "x": x, "y": y, "w": w, "h": h,
            "pivot": list(pivot), "folder": folder}


def run(dump):
    sheets_dir = os.path.join(ROOT, "Art/Sheets")
    mobs_dir = os.path.join(ROOT, "Art/Mobs")
    os.makedirs(mobs_dir, exist_ok=True)

    have = {f[:-4] for f in os.listdir(sheets_dir) if f.endswith(".png")}
    added = 0
    for name, b in dump["sheets"].items():
        if name in have or not b:
            continue
        write_png(os.path.join(sheets_dir, name + ".png"), b)
        added += 1
    for name, b in dump.get("mobs", {}).items():
        if b:
            write_png(os.path.join(mobs_dir, name + ".png"), b)

    sprites = load("sprites.json")["items"]
    known = {s["name"] for s in sprites}

    # Коробки зіткнень (solid) є тільки в ігровій таблиці: у редакторі вони
    # ні до чого, там нічим не ходять. Тому перед тим, як перезаписати
    # objects.json списком редактора, запам'ятовуємо їх і повертаємо назад —
    # інакше в Unity можна було б проходити крізь дерева й будинки.
    game_solid = {o["key"]: o["solid"] for o in load("objects.json")["items"]
                  if o.get("solid")}

    # ── предмети редактора: їх 695 проти 244 ігрових ────────────────────
    # Селяни й моби не мають sheet: вони беруть кадр зі свого аркуша.
    # Аркуш 4 колонки по 16 px; ряд 0 — вигляд ЗБОКУ, анфас лежить у ряду 2,
    # тому спокійний кадр обличчям до гравця — це (0, 32).
    NPC_IDLE = (0, 32)

    objs = []
    for key, o in dump["objects"].items():
        if o.get("npc") or o.get("mob"):
            who = o.get("npc") or o.get("mob")
            folder = "Npc" if o.get("npc") else "Mobs"
            d = dict(o); d["key"] = key; d["sheet"] = who
            if key in game_solid: d["solid"] = game_solid[key]
            objs.append(d)
            if key not in known:
                sprites.append(rect(who, key, NPC_IDLE[0], NPC_IDLE[1],
                                    16, 16, (0.5, 0.0), folder))
                known.add(key)
            continue
        # У редакторі кадр лежить або в fr, або першим у frames — там, де
        # річ анімована (свічки, факели, вода). Беремо перший кадр.
        fr = o.get("fr") or (o.get("frames") or [None])[0]
        if not o.get("sheet") or not fr:
            continue
        d = dict(o); d["key"] = key; d["fr"] = list(fr)
        d.pop("frames", None)
        if key in game_solid: d["solid"] = game_solid[key]
        objs.append(d)

        # Бічний вигляд: паркани й лавки мають окремий спрайт для повороту
        # на 90°, а не крутяться. Крутити їх не можна — паркан, повернутий
        # як картинка, стає лежачим парканом, а не парканом, що йде вглиб.
        v = o.get("vert")
        if v and len(v) == 4:
            n = key + "__v"
            if n not in known:
                sprites.append(rect(o["sheet"], n, v[0], v[1], v[2], v[3], (0.5, 0.0)))
                known.add(n)
        if key not in known:
            sprites.append(rect(o["sheet"], key, fr[0], fr[1],
                                o["w"], o["h"], (0.5, 0.0)))
            known.add(key)
    save("objects.json", objs)

    # ── стежки й підлоги ────────────────────────────────────────────────
    paths = []
    for i, p in enumerate(dump["paths"], start=1):
        T = p.get("T") or {}
        solid = bool(p.get("solid"))
        paths.append({"index": i, "name": p["name"], "sheet": p["sheet"],
                      "solid": solid})
        for k in (["C"] if solid else KEYS):
            if k not in T:
                continue
            n = "path%d_%s" % (i, k)
            if n not in known:
                sprites.append(rect(p["sheet"], n, T[k][0], T[k][1]))
                known.add(n)
    save("paths.json", paths)

    # ── стіни: верх автотайлом, лице трьома рядами ──────────────────────
    walls = []
    for i, w in enumerate(dump["walls"], start=1):
        walls.append({"index": i, "name": w["name"], "sheet": w["sheet"]})
        for k in TOP_KEYS:
            fr = w["top"].get(k)
            if not fr:
                continue
            n = "wall%d_%s" % (i, k)
            if n not in known:
                sprites.append(rect(w["sheet"], n, fr[0], fr[1]))
                known.add(n)
        for j, fr in enumerate(w["face"]):
            n = "wall%d_f%d" % (i, j)
            if n not in known:
                sprites.append(rect(w["sheet"], n, fr[0], fr[1]))
                known.add(n)
    save("walls.json", walls)

    # ── типи землі ──────────────────────────────────────────────────────
    GTD = {"TL": [0, 0], "T": [16, 0], "TR": [32, 0],
           "L": [0, 16], "C": [16, 16], "R": [32, 16],
           "BL": [0, 32], "B": [16, 32], "BR": [32, 32],
           "IN_SE": [48, 0], "IN_SW": [64, 0], "IN_NE": [48, 16], "IN_NW": [64, 16]}
    ground = []
    for k, g in dump["ground"].items():
        ground.append({"index": int(k), "name": g["name"],
                       "sheet": g["sheet"], "water": g["water"]})
        if g["sheet"] == "island":
            continue                       # острів уже нарізаний грою
        for key, (x, y) in GTD.items():
            n = "%s_%s" % (g["sheet"], key)
            if n not in known:
                sprites.append(rect(g["sheet"], n, x, y))
                known.add(n)
    save("ground.json", ground)

    save("sprites.json", sprites)
    return added, len(objs), len(sprites)


if __name__ == "__main__":
    a, o, s = run(json.load(open(sys.argv[1], encoding="utf-8")))
    print("додано аркушів:", a, " предметів:", o, " спрайтів усього:", s)

# -*- coding: utf-8 -*-
"""Витягує все з chapter2_60.html у дерево файлів під Unity.

Гра — один HTML, де кожна картинка сидить у base64. Unity такого не їсть,
їй потрібні окремі PNG і своя тека. Цей скрипт розкладає все по місцях і
дописує JSON-таблиці (предмети, об'єкти, репліки, крамниці), щоб код на C#
читав ті самі дані, а не переписані руками.

Джерело даних — tools/unity_dump.js: він відкриває гру в браузері й
віддає всі словники як є. Розбирати HTML регулярками не варто: там і
`ім'я: "b64"`, і `["ім'я","b64"]`, і картинки, зібрані в циклі.
"""
import base64, json, os, sys, shutil

ROOT = "unity/MushroomImport"

# куди що кладемо: ключ у дампі -> тека
GROUPS = [("sheets", "Art/Sheets"), ("npc", "Art/Npc"), ("item", "Art/Items"),
          ("foe", "Art/Foes"), ("critter", "Art/Critters"), ("shop", "Art/Shop")]


# ── таблиці автотайлів, зняті з гри один в один ─────────────────────────
# GT  — острів (трава), GTD — пісок, вулкан і лід ріжуться за тим самим
# трафаретом. PT — стежка. Ключі однакові, бо логіка вибору теж однакова.
GT = {"TL":[58,2],  "T":[76,2],  "TR":[94,2],
      "L":[58,20],  "C":[76,20], "R":[94,20],
      "BL":[58,38], "B":[76,38], "BR":[94,38],
      "IN_SE":[1,1], "IN_SW":[37,1], "IN_NE":[1,37], "IN_NW":[37,37]}
GTD = {"TL":[0,0],  "T":[16,0],  "TR":[32,0],
       "L":[0,16],  "C":[16,16], "R":[32,16],
       "BL":[0,32], "B":[16,32], "BR":[32,32],
       "IN_SE":[48,0], "IN_SW":[64,0], "IN_NE":[48,16], "IN_NW":[64,16]}
PT = {"TL":[32,48], "T":[48,48], "TR":[64,48],
      "L":[32,64],  "C":[48,64], "R":[64,64],
      "BL":[32,80], "B":[48,80], "BR":[64,80],
      "IN_SE":[0,48], "IN_SW":[16,48], "IN_NE":[0,64], "IN_NW":[16,64]}
WATER = [[1,1],[18,1],[35,1],[52,1], [1,18],[18,18],[35,18],[52,18],
         [1,35],[18,35],[35,35],[52,35], [1,52],[18,52],[35,52],[52,52]]

# який аркуш під який ґрунт
TERRAIN = [("island", GT), ("desert", GTD), ("volcano", GTD), ("ice", GTD),
           ("vpath", PT)]


def terrain_sprites():
    """Тайли ландшафту — теж спрайти, тількиїх складаємо самі."""
    out = []
    for sheet, tab in TERRAIN:
        for key, (x, y) in tab.items():
            out.append({"sheet": sheet, "name": sheet + "_" + key,
                        "x": x, "y": y, "w": 16, "h": 16,
                        "pivot": [0.5, 0.5], "folder": "Sheets"})
    for sheet in ("water", "water_des", "water_volc"):
        for i, (x, y) in enumerate(WATER):
            out.append({"sheet": sheet, "name": "%s_%d" % (sheet, i),
                        "x": x, "y": y, "w": 16, "h": 16,
                        "pivot": [0.5, 0.5], "folder": "Sheets"})
    return out


# ── JsonUtility не вміє ні словників, ні масиву на верхньому рівні ──────
# Тому все, що в грі було словником, тут стає масивом із полем key, а сам
# файл загортається в {"items": [...]}. Так C# читає його без Newtonsoft
# і взагалі без жодної сторонньої бібліотеки.
def as_items(obj, key_name="key"):
    if isinstance(obj, dict):
        out = []
        for k, v in obj.items():
            if isinstance(v, dict):
                d = dict(v); d[key_name] = k
            else:
                d = {key_name: k, "value": v}
            out.append(d)
        return out
    return list(obj)


def dump_items(path, obj, key_name="key"):
    json.dump({"items": as_items(obj, key_name)},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def convert_map(src, dst):
    m = json.load(open(src, encoding="utf-8"))
    objs = [{"x": int(k.split(",")[0]), "y": int(k.split(",")[1]),
             "key": v if isinstance(v, str) else v.get("id", ""),
             "flip": bool(v.get("flip")) if isinstance(v, dict) else False,
             "rot": int(v.get("rot", 0)) if isinstance(v, dict) else 0}
            for k, v in m.get("objects", {}).items()]
    out = {"w": m["w"], "h": m["h"],
           "ground": m.get("ground", []), "path": m.get("path", []),
           "wall": m.get("wall", []), "wallh": m.get("wallh", []),
           "objects": objs}
    json.dump(out, open(dst, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    return len(objs)


# Теки, які експорт складає сам і тому може чистити. Editor і Scripts у
# цьому списку НЕМАЄ навмисно: там лежить написаний руками код на C#, і
# один необережний rmtree колись уже стер його разом з ассетами.
GENERATED = ("Art", "Data", "Fonts", "Audio", "Tiles")


# ── герой і човен ───────────────────────────────────────────────────────
# Аркуш Хани — 4 колонки по 16 px; рядки: 0 право, 1 ліво, 2 вниз, 3 вгору
# (спокій), 4..7 те саме в ходьбі, 8..11 удар. Ряд 0 — це вигляд ЗБОКУ,
# анфас лежить у ряду 2, тому «спокій вниз» — саме (0, 2).
#
# Точка опори. Гра малює кадр у (x-8, y-15), тобто вузол персонажа сидить
# у пікселі (8, 15) від лівого верхнього кута. У Unity точка рахується від
# НИЗУ й у частках: (8/16, (16-15)/16) = (0.5, 0.0625). Човен малюється від
# центра, тож у нього (0.5, 0.5).
CHAR_ROWS = 12
CHAR_PIVOT = [0.5, 1.0 / 16.0]
BOAT_FRAME = 64


def actor_sprites():
    out = []
    for row in range(CHAR_ROWS):
        for col in range(4):
            out.append({"sheet": "hana", "name": "hana_%d_%d" % (row, col),
                        "x": col * 16, "y": row * 16, "w": 16, "h": 16,
                        "pivot": CHAR_PIVOT, "folder": "Sheets"})
    for i in range(4):                       # up, right, down, left
        out.append({"sheet": "boat", "name": "boat_%d" % i,
                    "x": i * BOAT_FRAME, "y": 0,
                    "w": BOAT_FRAME, "h": BOAT_FRAME,
                    "pivot": [0.5, 0.5], "folder": "Sheets"})
    return out


def wipe():
    for d in GENERATED:
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            shutil.rmtree(p)
    for d in ("Art", "Data", "Data/Maps", "Editor", "Scripts", "Fonts", "Audio"):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)


def write_png(path, b64):
    raw = base64.b64decode(b64)
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", path
    open(path, "wb").write(raw)
    # ширина й висота лежать у заголовку IHDR
    w = int.from_bytes(raw[16:20], "big")
    h = int.from_bytes(raw[20:24], "big")
    return w, h


def export(dump):
    wipe()
    size = {}
    for key, sub in GROUPS:
        d = os.path.join(ROOT, sub)
        os.makedirs(d, exist_ok=True)
        for name, b in dump["b64"].get(key, {}).items():
            if not b:
                continue
            size[key + "/" + name] = write_png(os.path.join(d, name + ".png"), b)

    ad = os.path.join(ROOT, "Audio")
    for name, b in dump["sfx"].items():
        open(os.path.join(ad, name + ".mp3"), "wb").write(base64.b64decode(b))

    # ── нарізка аркушів: беремо ті самі прямокутники, якими малює гра ──
    # Жодної рівної сітки в паках немає — кожен об'єкт має свій fr/w/h,
    # тому автонарізка Unity по клітинках тут не годиться.
    sprites = []
    for k, o in dump["data"]["OBJECTS"].items():
        if not o.get("sheet") or not o.get("fr"):
            continue
        sprites.append({"sheet": o["sheet"], "name": k,
                        "x": o["fr"][0], "y": o["fr"][1],
                        "w": o["w"], "h": o["h"],
                        # гра ставить річ основою на клітинку
                        "pivot": [0.5, 0.0], "folder": "Sheets"})

    sprites += terrain_sprites()
    sprites += actor_sprites()

    data = dict(dump["data"])
    data["SPRITES"] = sprites
    data["TILES"] = {"island": GT, "desert": GTD, "volcano": GTD, "ice": GTD,
                     "path": PT, "water": WATER}
    data["SHEET_SIZE"] = {k.split("/", 1)[1]: v for k, v in size.items()
                          if k.startswith("sheets/")}
    data["IMAGE_SIZE"] = size

    dd = os.path.join(ROOT, "Data")
    for key, fn in [("OBJECTS", "objects"), ("ITEMS", "items"),
                    ("NPC_INFO", "npc"), ("SHOP_STOCK", "shops"),
                    ("THOUGHTS", "thoughts"), ("ORC_KIND", "foes"),
                    ("CRITTERS", "critters"), ("SHEET_SIZE", "sheet_size")]:
        dump_items(os.path.join(dd, fn + ".json"), data[key])
    dump_items(os.path.join(dd, "sprites.json"), data["SPRITES"])
    dump_items(os.path.join(dd, "places.json"), data["PLACES"])

    # village_mockup сюди не кладемо: це моя чернетка, зчитана зі скріншота,
    # і поруч зі справжнім селом вона тільки збиває з пантелику.
    for m in ("village", "dungeon"):
        src = "maps/%s.json" % m
        if os.path.exists(src):
            convert_map(src, os.path.join(dd, "Maps", m + ".json"))

    if os.path.exists("assets/ui/mushroom_pixel.ttf"):
        shutil.copy("assets/ui/mushroom_pixel.ttf", os.path.join(ROOT, "Fonts"))
    for f in ("dlg_frame.png", "dlg_arrow.png"):
        p = "assets/ui/" + f
        if os.path.exists(p):
            os.makedirs(os.path.join(ROOT, "Art/UI"), exist_ok=True)
            shutil.copy(p, os.path.join(ROOT, "Art/UI", f))
    return size, sprites


if __name__ == "__main__":
    dump = json.load(open(sys.argv[1], encoding="utf-8"))
    size, sprites = export(dump)
    print("картинок:", len(size), " спрайтів у нарізці:", len(sprites))
    print("аркушів:", sum(1 for k in size if k.startswith("sheets/")))

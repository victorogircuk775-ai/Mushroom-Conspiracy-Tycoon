#!/usr/bin/env python3
"""Збирає аркуші для редактора мапи: частину бере з гри (щоб редактор і гра
малювали однакове), частину — з розпакованих паків."""
import base64, io, json, os, re, sys

GAME = sys.argv[1] if len(sys.argv) > 1 else "chapter2_60.html"
PACKS = sys.argv[2] if len(sys.argv) > 2 else "packs"
OUT   = sys.argv[3] if len(sys.argv) > 3 else "editor_sheets.json"

src = open(GAME, encoding="utf-8").read()

def block(name):
    """Витягує все, що схоже на пари ім'я -> base64, з одного літерала гри."""
    i = src.index("const " + name)
    seg = src[i : src.index("\n}", i)]
    out = {}
    # у грі трапляються обидва записи: `name: "b64"` і `["name", "b64"]`
    for m in re.finditer(r'["\'\[]?\s*["\']?([A-Za-z0-9_]+)["\']?\s*[:,]\s*["\']([A-Za-z0-9+/=]{40,})["\']', seg):
        out[m.group(1)] = m.group(2)
    return out

game_sheets  = block("SHEETS_B64")
foe_sheets   = block("FOE_SHEETS")
crit_sheets  = block("CRITTER_SHEETS")

# --- що беремо з гри ---
FROM_GAME = ["volcano","volclava","volclavaf","vprops","vbridge","vcastle",
             "vfloor","vwall","water_volc","dall","ice","iceprops"]

sheets = {}
for k in FROM_GAME:
    if k in game_sheets: sheets[k] = game_sheets[k]
    else: print("! немає в грі:", k)

mobs = {}
for k, v in foe_sheets.items():  mobs["foe_" + k] = v
for k, v in crit_sheets.items(): mobs["crit_" + k] = v

# --- що беремо з паків ---
V  = PACKS + "/Pixel_Lands_Village/Pixel Lands Village/"
D  = PACKS + "/Pixel Lands Dungeons/"
CV = PACKS + "/Cute_Fantasy_Volcano/Cute_Fantasy_Volcano/"
DT = PACKS + "/DesertTileset16x16/DesertTileset16x16/Tileset16x16/"
CE = PACKS + "/Creature_Extended_Supporter_Pack/Creature Extended- Supporter Pack/"

FROM_PACKS = {
    "vwalls":     V + "walls.png",
    "vwindows":   V + "windows_doors.png",
    "vroofs":     V + "roofs.png",
    "dg_fw":      D + "floors_walls.png",
    "dg_obj":     D + "objects.png",
    "dg_doors":   D + "Animations/doors_animated.png",
    "dg_chests":  D + "Animations/chests_animated.png",
    "dg_traps":   D + "Animations/traps_animated.png",
    "dg_candles": D + "Animations/candles_animated.png",
    "dg_terrain": D + "Animations/terrain_animated.png",
    "dg_pipes":   D + "Animations/pipes_animated.png",
    "foe_bat":    D + "Critters/bat.png",
    "foe_rat":    D + "Critters/rat.png",
    "foe_spider": D + "Critters/spider.png",
    "foe_dgslime":D + "Slime - BONUS/slime_idle.png",
    "volc_fence": CV + "Volcano_Props/Volcano_Fence.png",
    "volc_plants":CV + "Volcano_Props/Volcano_Plants.png",
    "volc_rocks": CV + "Volcano_Props/Volcano_Rocks.png",
    "volc_tower": CV + "Buildings/Volcano_Tower.png",
    "des_tiles":  DT + "DesertTilemap16x16.png",
}
for name, path in FROM_PACKS.items():
    if not os.path.exists(path):
        print("! немає файлу:", path); continue
    b = base64.b64encode(open(path, "rb").read()).decode()
    (mobs if name.startswith("foe_") else sheets)[name] = b

json.dump({"sheets": sheets, "mobs": mobs}, open(OUT, "w"))
tot = sum(len(v) for v in list(sheets.values()) + list(mobs.values()))
print(f"аркушів {len(sheets)}, мобів {len(mobs)}, разом {tot/1024/1024:.2f} МБ base64")
print("аркуші:", ", ".join(sorted(sheets)))
print("моби:  ", ", ".join(sorted(mobs)))

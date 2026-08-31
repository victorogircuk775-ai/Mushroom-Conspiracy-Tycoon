#!/usr/bin/env python3
"""Данжеон, зчитаний із фото клітинка за клітинкою.

Пак інший (перевірено кореляцією: 0.51 проти 0.86-0.97 у села), тож копіюємо
не малюнок, а розкладку — і вона читається з фото точно. Кожен тайл 16x16
відносимо до однієї з родин кольорів:

    бірюза                       -> кислота
    майже чорне                  -> порожнеча, туди нічого не кладемо
    синювато-сіре, гладке        -> рівна підлога
    синювато-сіре, з розчином    -> цегляна поверхня

Останні дві колір не розрізняє — цегла стіни того ж відтінку, що й підлога.
Розрізняє ТЕКСТУРА: темний розчин між цеглинами. У гладкої підлоги таких
пікселів 0-13%, у цегляної 19-45%.

Справжню стіну ставимо там, де цегляна поверхня межує з порожнечею: у фото
саме там і видно її лицьову стінку.
"""
import json, random, sys
import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from read_dungeon_photo import tiles, classify, FLOOR, WALL, ACID, VOID, OTHER

SHOT = 'shots/image-1788077371004.png'
try:
    a = np.asarray(Image.open(SHOT).convert('RGB'))
except FileNotFoundError:
    a = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
grid = tiles(a)
GH, GW = grid.shape
PAD = 1
W, H = GW + PAD*2, GH + PAD*2

# матеріали з PATHS редактора
STONE, CRACKED, SLABS, PLANKS, ACIDW, VOIDM = 10, 11, 12, 13, 20, 21
BRICK = 1                                    # вид стіни

ground = [1]*(W*H)
path   = [21]*(W*H)          # рамка навколо кадру — теж чорна
wall   = [0]*(W*H)
wallh  = [0]*(W*H)
objs   = {}
def idx(x, y): return (y+PAD)*W + (x+PAD)
def at(x, y):  return grid[y][x] if 0 <= x < GW and 0 <= y < GH else VOID

for y in range(GH):
    for x in range(GW):
        v = grid[y][x]
        if v == ACID:  path[idx(x,y)] = ACIDW
        elif v == FLOOR: path[idx(x,y)] = STONE
        elif v == WALL:  path[idx(x,y)] = SLABS      # цегляна поверхня
        elif v == OTHER: path[idx(x,y)] = STONE      # під предметом — підлога
        else:            path[idx(x,y)] = VOIDM      # поза кімнатами — чорне, як у фото

# стіна там, де цегла межує з порожнечею
for y in range(GH):
    for x in range(GW):
        if grid[y][x] != WALL: continue
        if any(at(x+dx, y+dy) == VOID for dx, dy in ((0,-1),(0,1),(-1,0),(1,0))):
            wall[idx(x,y)] = BRICK
            wallh[idx(x,y)] = 3

def put(oid, x, y):
    k = f'{x+PAD},{y+PAD}'
    if k not in objs: objs[k] = oid

# ---- предмети ----
# Координати не на око: скрипт photo_props.py знайшов у фото 52 плями —
# усе, що не підлога, не стіна, не кислота й не порожнеча — і дав розмір,
# колір та клітинку кожної. Що саме кожна пляма означає, вирішую я, бо
# автопідбір за кольором плутав вітраж із глеком, а смолоскип із монетами.
random.seed(7)

# верхня зала
put('dg_35_181', 10, 1)      # купа золота     (пляма 24x24, золота)
put('dgd_192_0', 10, 5)      # ґрати           (дві смуги 2x48)
put('dg_224_96', 14, 6)      # скелет          (біла пляма 14x12)
put('dg_209_144',  5, 8)     # статуя          — крилата з фото
put('dg_176_176', 10, 9)     # магічне коло    — світлий квадрат із фото
put('dg_338_161', 17, 8)     # чотири глеки    (помаранчеві плями 20-28 px)
put('dg_306_162', 18, 8)
put('dg_338_161', 16, 9)
put('dg_306_162', 19, 10)

# нижня частина зали: каміння, кістки, надгробки
for x, y, o in [(11,11,'dg_304_65'), (13,12,'dg_322_64'), (15,11,'dg_243_144'),
                (11,14,'dg_322_64'), (15,15,'dg_304_65'), (13,15,'dg_243_144'),
                (12,13,'dg_241_132'), (14,13,'dg_241_132')]:
    put(o, x, y)
put('dg_224_96', 18, 14)     # другий скелет
put('dg_306_162', 26, 15)    # темна пляма 12x8 — казан на місці гармати

# права зала: канделябри, вітражі, скелет, двері, стіл
for x in (29, 31, 33): put('dg_258_224', x, 1)
put('dg_224_96', 33, 2)
put('dgd_260_4', 35, 1); put('dgd_324_4', 37, 1)
put('dgd_260_4', 39, 1); put('dgd_324_4', 41, 1)
put('dgd_240_176', 37, 14)   # двері         (темна пляма 20x36)
put('dg_224_32', 41, 15)     # стіл

# смолоскипи на стінах — саме вони й дають світло
for x, y in [(11,5), (17,11), (20,13), (27,13), (35,13), (26,3), (22,8), (4,13)]:
    put('dg_273_244', x, y)

# низ: місток, драбина, золото, бочка, ящики
put('dg_176_42', 24, 18)     # дошки        (коричнева пляма 80x32)
put('dgd_410_80', 26, 21)    # драбина
put('dg_0_181',  6, 25); put('dg_65_192', 8, 26)
put('dg_35_181', 7, 27)
put('dg_48_236', 5, 28)      # бочка        (пляма 20x26)
put('dg_129_43', 34, 28)     # ящики        (пляма 66x58)
put('dg_176_42', 32, 29)

# два поля дрібноти з фото (там кристали) — засипаємо камінням через клітинку
for x0, y0, x1, y1 in [(8, 18, 18, 27), (36, 22, 40, 29)]:
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            if (xx*2 + yy) % 3 or grid[yy][xx] == VOID: continue
            put(random.choice(['dg_304_65', 'dg_322_64', 'dg_243_144']), xx, yy)

out = {"version":1, "game":"mushroom-conspiracy-tycoon", "w":W, "h":H,
       "ground":ground, "path":path, "wall":wall, "wallh":wallh, "objects":objs}
OUT = sys.argv[2] if len(sys.argv) > 2 else 'maps/dungeon.json'
json.dump(out, open(OUT,'w'), ensure_ascii=False)
from collections import Counter
c = Counter(int(v) for v in grid.ravel())
print(f'мапа {W}x{H}; з фото: підлога {c[FLOOR]}, цегла {c[WALL]}, '
      f'кислота {c[ACID]}, порожньо {c[VOID]}')
print('стіна:', sum(1 for v in wall if v), '| предмети:', len(objs))

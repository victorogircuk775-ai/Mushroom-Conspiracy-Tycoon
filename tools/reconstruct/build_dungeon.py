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
import json, sys
import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from read_dungeon_photo import tiles, FLOOR, WALL, ACID, VOID, OTHER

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

def put(oid, x, y): objs[f'{x+PAD},{y+PAD}'] = oid

# ---- предмети: координати зняті з тієї ж сітки фото ----
put('dg_35_181', 11, 2)      # купа золота вгорі
put('dgd_192_0', 10, 6)      # ґрати
put('dg_209_144', 5, 9)      # статуя — замість крилатої з фото
put('dg_224_96', 12, 8)      # скелет
put('dg_176_176', 11, 9)     # магічне коло на місці світлого квадрата
put('dg_338_161', 14, 9)     # чотири глеки
put('dg_306_162', 16, 9)
put('dg_338_161', 17, 9)
put('dg_306_162', 16, 10)
put('dg_51_17', 12, 11)      # каміння й уламки
put('dg_3_18', 15, 11)
put('dg_35_18', 11, 13)
put('dg_3_34', 14, 15)
put('dg_35_34', 16, 16)
put('dg_241_132', 12, 14)    # надгробки з фото -> кістки
put('dg_64_32', 15, 14)
put('dg_224_96', 19, 15)     # другий скелет
put('dg_273_244', 11, 5)     # смолоскипи на стінах — саме вони й світять
put('dg_273_244', 17, 12)
put('dg_273_244', 20, 14)
put('dg_273_244', 27, 13)
put('dg_273_244', 35, 14)
put('dg_273_244', 26, 3)
put('dg_258_224', 31, 3)     # канделябри
put('dg_258_224', 33, 3)
put('dgd_260_4', 36, 5)      # вітражі
put('dgd_324_4', 38, 5)
put('dgd_260_4', 40, 5)
put('dgd_324_4', 42, 5)
put('dgd_240_176', 40, 15)   # двері
put('dg_224_32', 41, 16)     # стіл
put('dgd_410_80', 26, 22)    # драбина
put('dg_0_181', 6, 27)       # золото внизу
put('dg_65_192', 8, 28)
put('dg_48_236', 5, 29)      # бочка
put('dg_129_43', 26, 30)     # ящики
put('dg_176_42', 28, 30)

out = {"version":1, "game":"mushroom-conspiracy-tycoon", "w":W, "h":H,
       "ground":ground, "path":path, "wall":wall, "wallh":wallh, "objects":objs}
OUT = sys.argv[2] if len(sys.argv) > 2 else 'maps/dungeon.json'
json.dump(out, open(OUT,'w'), ensure_ascii=False)
from collections import Counter
c = Counter(int(v) for v in grid.ravel())
print(f'мапа {W}x{H}; з фото: підлога {c[FLOOR]}, цегла {c[WALL]}, '
      f'кислота {c[ACID]}, порожньо {c[VOID]}')
print('стіна:', sum(1 for v in wall if v), '| предмети:', len(objs))

# -*- coding: utf-8 -*-
"""Backrooms: тайли й спрайти → assets/backrooms/backrooms.png (128x96).

Усе намальовано з нуля, піксель за пікселем: підлоги й стіни — процедурно з
зерном (щоб тайл стикувався сам із собою без швів), дрібні речі — з
текстових сіток, як у pixelkit.from_grid. Рампи — у стилі паків: тінь іде
в червоне/фіолетове, світло — в жовте.

Розкладка аркуша (клітинка 16 px):
  ряд 0  рівень 0 «жовті кімнати»: килим A, килим B, пляма, шпалери,
         верх стіни, шпалери з патьоком, лампа, мертва лампа
  ряд 1  рівень 1 «труби»: бетон A, бетон із тріщиною, калюжа, стіна з
         трубою, верх стіни, стіна з вентилем, лампа в клітці, решітка стоку
  ряди 2–3 (висота 32): двері EXIT, шов у світі, Порожній ×4 кадри,
         вимикач, дзеркало (запас)
  ряд 4  дрібниці: записка, стілець, коробка, лежак, плямка води, взуття

  python3 tools/make_backrooms.py
"""
import os, random, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "backrooms", "backrooms.png")
T = 16
H = pk.hex2rgb


def rgba(h, a=255):
    return H(h) + (a,)


def put(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), rgba(c) if isinstance(c, str) else c)


def noise_fill(im, ox, oy, w, h, weights, seed):
    """Заливка з зерном: weights — [(колір, вага), ...]."""
    rnd = random.Random(seed)
    cols = [c for c, _ in weights]
    ws = [w_ for _, w_ in weights]
    for y in range(h):
        for x in range(w):
            put(im, ox + x, oy + y, rnd.choices(cols, ws)[0])


def grid(im, ox, oy, rows, legend):
    for y, row in enumerate(rows):
        assert len(row) == 16, (len(row), row)
        for x, ch in enumerate(row):
            if ch != "." and ch in legend:
                put(im, ox + x, oy + y, legend[ch])


# ── рівень 0: жовті кімнати ─────────────────────────────────────────────
CARPET = [("#a08c4c", 56), ("#958243", 20), ("#ab985a", 16), ("#88763e", 8)]
PAPER = {"base": "#cdb95e", "stripe": "#bba553", "dot": "#ddcc80",
         "hi": "#e6d78f", "base_hi": "#d6c46b"}


def carpet(im, ox, oy, seed):
    noise_fill(im, ox, oy, T, T, CARPET, seed)
    # ворс: де-не-де світліша нитка по діагоналі — щоб не було «телевізійного шуму»
    rnd = random.Random(seed + 7)
    for _ in range(6):
        x, y = rnd.randrange(T - 1), rnd.randrange(T - 1)
        put(im, ox + x, oy + y, "#b6a462")
        put(im, ox + x + 1, oy + y + 1, "#ab985a")


def carpet_stain(im, ox, oy):
    carpet(im, ox, oy, 33)
    rnd = random.Random(5)
    cx, cy = 9, 8
    for y in range(T):
        for x in range(T):
            d = ((x - cx) / 5.2) ** 2 + ((y - cy) / 3.8) ** 2
            d += (rnd.random() - 0.5) * 0.35
            if d < 0.45:
                put(im, ox + x, oy + y, "#6d5c31")
            elif d < 1.0:
                put(im, ox + x, oy + y, "#7c6a38")


def wallpaper(im, ox, oy, streak=False):
    """Лице стіни: смуги, крапки-ромбики, плінтус унизу."""
    for y in range(13):
        for x in range(T):
            c = PAPER["stripe"] if x % 4 == 0 else PAPER["base"]
            if y <= 1:
                c = PAPER["hi"] if x % 4 else PAPER["base_hi"]   # світло зверху
            if (x % 8 == 2 and y % 6 == 3) or (x % 8 == 6 and y % 6 == 0 and y > 1):
                c = PAPER["dot"]
            put(im, ox + x, oy + y, c)
    put_row = lambda y, c: [put(im, ox + x, oy + y, c) for x in range(T)]
    put_row(13, "#ebdfb0")     # верх плінтуса
    put_row(14, "#7a6338")
    put_row(15, "#4e3e22")
    if streak:
        # патьок води зі стелі: вниз звужується
        rnd = random.Random(3)
        for y in range(11):
            w = 3 if y < 4 else (2 if y < 8 else 1)
            x0 = 9 + (1 if y > 6 else 0)
            for x in range(x0, x0 + w):
                put(im, ox + x, oy + y, "#a88f45" if x % 4 else "#9a8240")
            if rnd.random() < 0.4:
                put(im, ox + x0 - 1, oy + y, "#b9a44f")


def wall_top(im, ox, oy, base, var, seed):
    noise_fill(im, ox, oy, T, T, [(base, 80), (var[0], 12), (var[1], 8)], seed)


def light_panel(im, ox, oy, on=True):
    frame, inner, tube = ("#8f8b80", "#fffbe6", "#fff2b8") if on else ("#6e6b62", "#a8a593", "#8c8a7c")
    for y in range(5, 11):
        for x in range(2, 14):
            edge = y in (5, 10) or x in (2, 13)
            put(im, ox + x, oy + y, frame if edge else inner)
    for x in range(3, 13):
        put(im, ox + x, oy + 7, tube)
        put(im, ox + x, oy + 8, tube if on else "#7a786c")


# ── рівень 1: бетон і труби ─────────────────────────────────────────────
CONC = [("#7a807c", 55), ("#727874", 20), ("#848a86", 18), ("#6a706c", 7)]


def concrete(im, ox, oy, seed, crack=False):
    noise_fill(im, ox, oy, T, T, CONC, seed)
    if crack:
        pts = [(1, 3), (4, 5), (5, 8), (8, 9), (10, 12), (14, 13)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                x = round(x0 + (x1 - x0) * i / n)
                y = round(y0 + (y1 - y0) * i / n)
                put(im, ox + x, oy + y, "#4c524f")
                put(im, ox + x, oy + y + 1, "#8f9590")     # світлий край тріщини


def puddle(im, ox, oy):
    concrete(im, ox, oy, 61)
    for y in range(T):
        for x in range(T):
            d = ((x - 8) / 5.6) ** 2 + ((y - 8.5) / 3.6) ** 2
            if d < 0.7:
                put(im, ox + x, oy + y, "#33434b")
            elif d < 1.0:
                put(im, ox + x, oy + y, "#4f5f67")
    for x, y in ((5, 7), (6, 7), (7, 6), (10, 10)):
        put(im, ox + x, oy + y, "#8fa5ad")


def block_wall(im, ox, oy, valve=False):
    for y in range(T):
        for x in range(T):
            row = y // 4
            off = 4 if row % 2 else 0
            mort = (y % 4 == 3) or ((x + off) % 8 == 7)
            c = "#4e5450" if mort else "#878d88"
            if not mort and ((y % 4 == 0) or ((x + off) % 8 == 0)):
                c = "#9ba19c"                                  # світлий край блока
            put(im, ox + x, oy + y, c)
    # іржава труба через усю стіну
    for x in range(T):
        put(im, ox + x, oy + 4, "#d08a52")
        put(im, ox + x, oy + 5, "#a85c34")
        put(im, ox + x, oy + 6, "#6e3320")
        put(im, ox + x, oy + 7, "#3a2a26")                     # тінь під трубою
    for y in range(3, 8):                                       # хомут
        put(im, ox + 6, oy + y, "#3b3f3d")
        put(im, ox + 7, oy + y, "#5d625f")
    for x in range(T):
        put(im, ox + x, oy + 15, "#3a3e3c")
    if valve:
        for y in range(8, 15):
            put(im, ox + 11, oy + y, "#a85c34")
            put(im, ox + 12, oy + y, "#6e3320")
        ring = [(10, 9), (11, 8), (12, 8), (13, 9), (13, 10), (12, 11), (11, 11), (10, 10)]
        for x, y in ring:
            put(im, ox + x, oy + y, "#c8303a")
        put(im, ox + 11, oy + 9, "#ff6a5a")


def caged_bulb(im, ox, oy, on=True):
    bulb = ("#fff3c0", "#ffe08a") if on else ("#6b6b5e", "#555549")
    for y in range(5, 11):
        for x in range(5, 11):
            if y in (5, 10) or x in (5, 10) or x == 8:
                put(im, ox + x, oy + y, "#5b5f5c")
    for y in range(6, 10):
        for x in range(6, 10):
            if x != 8:
                put(im, ox + x, oy + y, bulb[0] if (x + y) % 3 else bulb[1])


def grate(im, ox, oy):
    concrete(im, ox, oy, 71)
    for y in range(2, 14):
        for x in range(2, 14):
            edge = y in (2, 13) or x in (2, 13)
            c = "#4c524f" if edge else ("#6a706c" if y % 2 == 1 else "#101315")
            put(im, ox + x, oy + y, c)
    for x in range(3, 13):
        put(im, ox + x, oy + 3, "#8f9590")


# ── великі спрайти 16x32 ────────────────────────────────────────────────
EXIT_ROWS = [
    "oooooooooooooooo",
    "orrrrrrrrrrrrrro",
    "orwwwrwrwrwrwwwo",
    "orwrrrwrwrwrrwro",
    "orwwrrrwrrwrrwro",
    "orwrrrwrwrwrrwro",
    "orwwwrwrwrwrrwro",
    "orrrrrrrrrrrrrro",
    "oooooooooooooooo",
    "......o..o......",
    "......o..o......",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".oooooooooooooo.",
    ".ohhhhhhhhhhhho.",
    ".ohGGGGGGGGGkho.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohssssssssskbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".ohGgggggggGkbo.",
    ".okkkkkkkkkkkbo.",
    ".oooooooooooooo.",
]
EXIT_LEG = {"o": "#1c1416", "r": "#c8202c", "w": "#ffe6d6", "h": "#8e8a94",
            "G": "#4a4650", "g": "#5f5b66", "k": "#2a2730", "b": "#050407",
            "s": "#b4b0ba"}


def exit_door(im, ox, oy):
    # «EXIT» зроблено на 16 у ширину: E X I T, між літерами по пікселю
    rows = [r[:16].ljust(16, ".") for r in EXIT_ROWS]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                put(im, ox + x, oy + y, EXIT_LEG[ch])


def seam(im, ox, oy):
    """Шов у світі: шматок жовтої стіни стоїть посеред трави, в ньому щілина."""
    tmp = Image.new("RGBA", (T, T * 2), (0, 0, 0, 0))
    wallpaper(tmp, 0, 0)
    wallpaper(tmp, 0, 13)
    rnd = random.Random(9)
    top = [6 + int(rnd.random() * 3) for _ in range(T)]       # рваний верх
    for x in range(2, 14):
        for y in range(top[x], 29):
            c = tmp.getpixel((x, y - 3))
            put(im, ox + x, oy + y, c)
        for y in range(top[x], 29):
            if 7 <= x <= 8 and y >= 12:                         # щілина
                put(im, ox + x, oy + y, "#0a0806" if y > 13 else "#3a2e1c")
            if x == 6 and y >= 13 or x == 9 and y >= 13:
                put(im, ox + x, oy + y, "#9c8642")              # тінь край щілини
    # обвідка темним відтінком шпалер
    for x in range(1, 15):
        for y in range(0, 32):
            p = im.getpixel((ox + x, oy + y))
            if p[3]:
                continue
            nb = [im.getpixel((ox + x + dx, oy + y + dy))[3] if 0 <= x + dx < T and 0 <= y + dy < 32 else 0
                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if any(nb) and 1 <= x <= 14:
                put(im, ox + x, oy + y, "#2c2418")
    # латка килима на траві
    for x in range(1, 15):
        put(im, ox + x, oy + 29, "#88763e")
        put(im, ox + x, oy + 30, "#a08c4c" if x % 3 else "#958243")
        put(im, ox + x, oy + 31, "#2c2418")


HOLLOW = [
    "................",
    "................",
    "......dkkd......",
    ".....dkkkkd.....",
    ".....kkkkkk.....",
    ".....kekkek.....",
    ".....kkkkkk.....",
    "......kkkk......",
    ".......kk.......",
    ".....dkkkkd.....",
    "....dkkkkkkd....",
    "...dkkkkkkkkd...",
    "...kk.kkkk.kk...",
    "...kk.kkkk.kk...",
    "...kk.kkkk.kk...",
    "...kk.kkkk.kk...",
    "...kd.kkkk.dk...",
    "..dk..kkkk..kd..",
    "..kk..kkkk..kk..",
    "..kk..kkkk..kk..",
    "..kd..kkkk..dk..",
    "..k...kkkk...k..",
    ".dk...kkkk...kd.",
    ".k.d..kkkk..d.k.",
    "......kkkk......",
    "......k..k......",
    "......k..k......",
    "......k..k......",
    "......k..k......",
    "......k..k......",
    ".....kk..kk.....",
    "................",
]


def hollow(im, ox, oy, frame):
    """Порожній: чорний, без світла, з двома точками очей. Край тремтить."""
    rnd = random.Random(100 + frame)
    leg = {"k": "#0b0a10", "d": "#1d1a28", "e": "#f2efe0"}
    sway = [0, 1, 0, -1][frame]
    for y, row in enumerate(HOLLOW):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            c = leg[ch]
            if frame == 2 and ch == "e":
                c = "#8a8aa0"                                 # моргнув
            xx = x
            if y >= 17 and (x <= 4 or x >= 11):
                xx = x + sway                                 # руки гойдаються
            if ch == "d" and rnd.random() < 0.5:
                continue                                      # край то є, то нема
            put(im, ox + xx, oy + y, c)


def switch_box(im, ox, oy):
    rows = [
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "................", "................", "................", "................",
        "................", "................", "....oooooooo....", "....osssssso....",
        "....os.oo.so....", "....os.ow.so....", "....os.ow.so....", "....os.oo.so....",
        "....osssssso....", "....oooooooo....", "................", "................",
        "................", "................", "................", "................",
    ]
    grid(im, ox, oy, rows, {"o": "#2f2a22", "s": "#d8cfb0", "w": "#f4ecd0"})


# ── дрібниці 16x16 ──────────────────────────────────────────────────────
NOTE = [
    "................",
    "................",
    "................",
    "....ooooooo.....",
    "....opppppoo....",
    "....opppppplo...",
    "....olllllppo...",
    "....oppppppo....",
    "....olllllpo....",
    "....oppppppo....",
    "....olllppppo...",
    "....oppppppo....",
    "....oooooooo....",
    "................",
    "................",
    "................",
]
CHAIR = [
    "................",
    "................",
    "....oooooooo....",
    "....owwwwwwo....",
    "....owsssswo....",
    "....owwwwwwo....",
    "....osssssso....",
    "...oowwwwwwoo...",
    "...owwwwwwwwo...",
    "...owwwwwwwwo...",
    "...osssssssso...",
    "...odoooooodo...",
    "...od......do...",
    "...od......do...",
    "...oo......oo...",
    "................",
]
BOX = [
    "................",
    "................",
    "................",
    "..oooooooooooo..",
    "..olllllttllll o".replace(" ", ""),
    "..olllllttlllo..",
    "..ommmmmttmmmo..",
    "..oooooooooooo..",
    "..oMMMMMttMMMo..",
    "..oMMMMMMMMMMo..",
    "..oMMdMMMMMMMo..",
    "..oMMddMMMMMMo..",
    "..oMMMMMMMMMMo..",
    "..oooooooooooo..",
    "................",
    "................",
]
BEDROLL = [
    "................",
    "................",
    "................",
    "................",
    ".oooooooooooooo.",
    ".opppoLLLLLLLLo.",
    ".opPpoggggggggo.",
    ".opppoggggggggo.",
    ".opppoGGGGGGGGo.",
    ".oooooooooooooo.",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
]
SHOE = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "......ooooo.....",
    ".....obbbbbo....",
    "....obbbbbbbo...",
    "....obwwbbbbbo..",
    "....oooooooooo..",
    "................",
    "................",
    "................",
    "................",
]


def fix(rows):
    return [r.ljust(16, ".")[:16] for r in rows]


def main():
    im = Image.new("RGBA", (128, 96), (0, 0, 0, 0))
    # ряд 0
    carpet(im, 0, 0, 11)
    carpet(im, 16, 0, 12)
    carpet_stain(im, 32, 0)
    wallpaper(im, 48, 0)
    wall_top(im, 64, 0, "#3b3324", ("#352e20", "#433a2a"), 21)
    wallpaper(im, 80, 0, streak=True)
    light_panel(im, 96, 0, True)
    light_panel(im, 112, 0, False)
    # ряд 1
    concrete(im, 0, 16, 41)
    concrete(im, 16, 16, 42, crack=True)
    puddle(im, 32, 16)
    block_wall(im, 48, 16)
    wall_top(im, 64, 16, "#262a2b", ("#212526", "#2d3233"), 51)
    block_wall(im, 80, 16, valve=True)
    caged_bulb(im, 96, 16, True)
    grate(im, 112, 16)
    # ряди 2–3: високі
    exit_door(im, 0, 32)
    seam(im, 16, 32)
    for f in range(4):
        hollow(im, 32 + f * 16, 32, f)
    switch_box(im, 96, 32)
    # ряд 4: дрібниці
    grid(im, 0, 64, fix(NOTE), {"o": "#5b4a30", "p": "#efe6cc", "l": "#9c917a"})
    grid(im, 16, 64, fix(CHAIR), {"o": "#3c3c44", "w": "#e6e6e0", "s": "#b8b8b4", "d": "#8a8a88"})
    grid(im, 32, 64, fix(BOX), {"o": "#4a2e18", "l": "#d4a364", "m": "#b8874e", "t": "#e8d9b0",
                                 "M": "#a2733f", "d": "#7e5530"})
    grid(im, 48, 64, fix(BEDROLL), {"o": "#22301f", "p": "#d8d0c0", "P": "#b8ae9a",
                                     "g": "#4f7a46", "G": "#355a33", "L": "#6f9a5c"})
    grid(im, 64, 64, fix(SHOE), {"o": "#1c1416", "b": "#6a3a2a", "w": "#d8cfc0"})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT)
    print("збережено", OUT, im.size)


if __name__ == "__main__":
    main()

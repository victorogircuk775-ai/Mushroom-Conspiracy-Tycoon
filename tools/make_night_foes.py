# -*- coding: utf-8 -*-
"""Нічні вороги — намальовані з нуля, не перефарбовані.

  * shade    — Тінь: каптур із темряви, жовті очі, рване «волосся» знизу
               гойдається; б'є, витягуючись уперед, очі червоніють;
  * nightbat — Нічний кажан: махає крилами, червоні очі, кусає ікластим ротом.

Аркуш — як у орків (64x224, кадр 16x16): рядки 0-3 спокій, 4-7 хода,
8-11 удар; у кожній четвірці напрямки вниз, вліво, вправо, вгору.
Стиль — як у паків (assets/STYLE.md): істоти мають чорну обвідку, світло
падає згори зліва, тіні йдуть у фіолетове.

  python3 tools/make_night_foes.py  ->  assets/night/shade.png, nightbat.png
"""
import math, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "night")
DIRS = ["down", "left", "right", "up"]


def put(px, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        px[x, y] = pk.hex2rgb(c) + (255,)


def shade_frame(d, anim, f):
    """Тінь. d — напрямок, anim — idle/walk/hit, f — кадр 0..3."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    bob = [0, -1, 0, 1][f] if anim != "hit" else 0
    lean = {"left": -1, "right": 1}.get(d, 0) * (1 if anim == "walk" else 0)
    if anim == "hit":
        lean = {"left": -1, "right": 1}.get(d, 0) * [0, 1, 2, 1][f]
    stretch = [0, 1, 1, 0][f] if anim == "hit" and d in ("down", "up") else 0
    mask = set()
    cy = 6 + bob - (stretch if d == "up" else 0)
    for y in range(16):
        for x in range(16):
            # каптур: коло
            if (x - 7.5 - lean * 0.5) ** 2 + (y - cy) ** 2 <= 4.6 ** 2:
                mask.add((x, y))
            # тіло: розширюється донизу
            if cy <= y <= 12 + stretch:
                t = (y - cy) / max(1, 12 + stretch - cy)
                hw = 4.4 + 1.6 * t
                c = 7.5 + lean * t
                if abs(x - c) <= hw:
                    mask.add((x, y))
    # рване волосся знизу: три пасма, що гойдаються
    speed = 2 if anim == "walk" else 1
    for i, tx in enumerate((4, 7, 10)):
        ln = 1 + ((f * speed + i) % 3)
        sway = [0, 1, 0, -1][(f * speed + i) % 4]
        for k in range(ln):
            for dx in (0, 1):
                mask.add((tx + dx + (sway if k == ln - 1 else 0) + lean, 13 + stretch + k))
    mask = {(x, y) for x, y in mask if 0 <= x < 16 and 0 <= y < 16}
    for x, y in mask:
        left_open = (x - 1, y) not in mask
        top_open = (x, y - 1) not in mask
        right_open = (x + 1, y) not in mask
        if (left_open or top_open) and y < 12:
            c = "#4b3b6e"           # обідок світла згори зліва
        elif right_open or y >= 12:
            c = "#1a1229"           # тінь справа й унизу
        elif y < cy + 2:
            c = "#33264d"
        else:
            c = "#261c3b"
        put(px, x, y, c)
    # обличчя — глибока порожнеча в каптурі
    if d != "up":
        fx = {"down": 0, "left": -2, "right": 2}[d] + lean
        for x in range(6 + fx, 10 + fx):
            for y in (cy, cy + 1):
                if (x, y) in mask:
                    put(px, x, y, "#0d0816")
        eye = "#ff5a4a" if anim == "hit" and f in (1, 2) else "#ffe45c"
        core = "#ffd0c0" if eye == "#ff5a4a" else "#fffbd0"
        if d == "down":
            eyes = [(6 + lean, cy), (9 + lean, cy)]
        elif d == "left":
            eyes = [(5 + lean, cy), (7 + lean, cy)]
        else:
            eyes = [(8 + lean, cy), (10 + lean, cy)]
        for i, (ex, ey) in enumerate(eyes):
            put(px, ex, ey, core if i == 0 else eye)
            put(px, ex, ey + 1, eye)
        if anim == "hit" and f in (1, 2):           # роззявлена паща
            mx = {"down": 7, "left": 5, "right": 9}[d] + lean
            put(px, mx, cy + 3, "#0d0816"); put(px, mx + 1, cy + 3, "#0d0816")
            put(px, mx, cy + 4, "#7a1e3a"); put(px, mx + 1, cy + 4, "#0d0816")
    else:
        # зі спини: темніша середина каптура
        for y in range(cy - 2, cy + 3):
            put(px, 7 + lean // 2, y, "#261c3b"); put(px, 8 + lean // 2, y, "#261c3b")
    return pk.outline(im, "#000000")


def bat_frame(d, anim, f):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    flap = f if anim != "idle" else [0, 1, 1, 0][f] + 1     # у спокої махає ліниво
    tip_y = [3, 7, 10, 7][flap % 4]
    lunge = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}[d]
    lx, ly = (lunge[0] * [0, 1, 2, 1][f], lunge[1] * [0, 1, 2, 1][f]) if anim == "hit" else (0, 0)
    cx, cy = 7.5 + lx, 8 + ly + ([0, -1, 0, 1][f] if anim == "idle" else 0)
    mask = {}
    # крила: від плеча до кінчика, низ фестонами
    for side in (-1, 1):
        sx = cx + side * 1.5
        tipx = cx + side * 7
        for x in range(16):
            t = (x - sx) / (tipx - sx) if (x - sx) * side >= 0 else -1
            if not 0 <= t <= 1:
                continue
            top = (cy - 1) + (tip_y - (cy - 1)) * t
            bottom = top + 3.2 - 2.2 * t
            # фестони: кожні 2 пікселі низ підрізаний
            if int(abs(x - sx)) % 3 == 2:
                bottom -= 1
            for y in range(int(round(top)), int(round(bottom)) + 1):
                mask[(x, y)] = "w"
    # тіло й вуха
    for y in range(16):
        for x in range(16):
            if ((x - cx) / 2.3) ** 2 + ((y - cy) / 3.0) ** 2 <= 1:
                mask[(x, y)] = "b"
    for ex in (cx - 1.5, cx + 1.5):
        mask[(int(round(ex)), int(round(cy - 3.5)))] = "b"
    mask = {k: v for k, v in mask.items() if 0 <= k[0] < 16 and 0 <= k[1] < 16}
    for (x, y), kind in mask.items():
        if kind == "w":
            c = "#5a4470" if (x, y - 1) not in mask else "#3a2a48"
        else:
            if (x - 1, y) not in mask or (x, y - 1) not in mask:
                c = "#6a5577"
            elif (x + 1, y) not in mask:
                c = "#21182b"
            else:
                c = "#3b2c4a"
        put(px, x, y, c)
    if d != "up":
        ox = {"down": 0, "left": -1, "right": 1}[d]
        put(px, int(cx - 1) + ox, int(cy), "#ff4d5e")
        put(px, int(cx + 1) + ox, int(cy), "#ff4d5e")
        if anim == "hit" and f in (1, 2):
            put(px, int(cx) + ox, int(cy + 2), "#ffffff")
            put(px, int(cx) + ox + (1 if ox >= 0 else -1), int(cy + 2), "#1a0f1f")
    return pk.outline(im, "#000000")


def sheet(fn):
    sh = Image.new("RGBA", (64, 224), (0, 0, 0, 0))
    for ai, anim in enumerate(("idle", "walk", "hit")):
        for di, d in enumerate(DIRS):
            for f in range(4):
                sh.alpha_composite(fn(d, anim, f), (f * 16, (ai * 4 + di) * 16))
    return sh


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("shade", shade_frame), ("nightbat", bat_frame)):
        sh = sheet(fn)
        sh.save(os.path.join(OUT, name + ".png"))
        print(name, sh.size)
    if len(sys.argv) > 1:
        a = Image.open(os.path.join(OUT, "shade.png")); b = Image.open(os.path.join(OUT, "nightbat.png"))
        both = Image.new("RGBA", (136, 192), (70, 80, 70, 255))
        both.alpha_composite(a.crop((0, 0, 64, 192)), (0, 0))
        both.alpha_composite(b.crop((0, 0, 64, 192)), (72, 0))
        both.resize((136 * 5, 192 * 5), Image.NEAREST).save(sys.argv[1])

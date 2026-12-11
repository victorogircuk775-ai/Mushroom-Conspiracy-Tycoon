# -*- coding: utf-8 -*-
"""Крижаний трон для фінального острова — свій спрайт, у стилі паків.

Форма будується з простих частин (спинка з п'ятьма зубцями, бильця,
сидіння, сходинка), а тон кожного пікселя береться з того, яка це
грань: верх — світліший, лицьова — середній, правий бік — у тінь.
Світло, як у паках, падає згори зліва. Обвідка — темна синя, не чорна:
так у паках обведені речі (assets/STYLE.md), чорну мають лише істоти.

  python3 tools/make_throne.py   ->  assets/snow/ice_throne.png (32x40)
"""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 32, 40
# рампа льоду: тінь іде в синьо-фіолетове, світло — в бірюзове й біле
OUT_C = "#1b2547"
R = ["#2c3d6e", "#3f64a0", "#5f93c8", "#93c6e6", "#cdeefa", "#ffffff"]


def build():
    g = [[None] * W for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = c

    # ── спинка: прямокутник із п'ятьма крижаними зубцями зверху ──
    spikes = [(16, 1, 3), (11, 5, 2), (21, 5, 2), (7, 10, 2), (25, 10, 2)]   # центр, верх, пів-ширина
    for x in range(6, 27):
        for y in range(13, 30):
            put(x, y, 2)
    for cx, top, hw in spikes:
        for y in range(top, 14):
            # зубець ширшає донизу
            w = hw * (y - top + 1) // max(1, 13 - top) + 1
            for x in range(cx - w, cx + w + 1):
                put(x, y, 2)
    # світло зліва на кожному зубці, тінь справа
    for cx, top, hw in spikes:
        for y in range(top, 30):
            if g[y][cx - 1] is not None and y < 14:
                put(cx - 1, y, 4)
            if g[y][cx] is not None and y < 14:
                put(cx, y, 3)
    for y in range(13, 30):
        put(6, y, 3)
        put(26, y, 1)
    # вертикальні жилки льоду на спинці
    for x in (10, 16, 22):
        for y in range(15, 27):
            put(x, y, 3 if x < 16 else 1)
    put(9, 16, 5); put(15, 9, 5); put(15, 3, 5); put(20, 8, 4)

    # ── бильця ──
    for x0 in (2, 25):
        for x in range(x0, x0 + 5):
            for y in range(22, 34):
                put(x, y, 2)
        for x in range(x0, x0 + 5):
            put(x, 22, 4); put(x, 23, 3)            # верх бильця
        put(x0, 24, 3); put(x0 + 4, 24, 1)
        for y in range(24, 34):
            put(x0 + 4, y, 1)
    # ── сидіння ──
    for x in range(7, 25):
        for y in range(27, 30):
            put(x, y, 4 if y == 27 else 3)          # верх — світлий
        for y in range(30, 34):
            put(x, y, 2)
    for y in range(30, 34):
        put(24, y, 1)
    # ── сходинка ──
    for x in range(1, 31):
        put(x, 34, 3)
        for y in range(35, 38):
            put(x, y, 1)
    for x in range(1, 31, 5):
        put(x, 34, 4)

    rows = []
    for y in range(H):
        rows.append("".join("." if c is None else str(c) for c in g[y]))
    legend = {str(i): R[i] for i in range(len(R))}
    im = pk.from_grid(rows, legend)
    im = pk.outline(im, OUT_C)
    # тінь на снігу під сходинкою
    px = im.load()
    for x in range(2, 31):
        if px[x, 38][3] == 0:
            px[x, 38] = (*pk.hex2rgb("#9fb2c6"), 255)
    for x in range(4, 29):
        if px[x, 39][3] == 0:
            px[x, 39] = (*pk.hex2rgb("#b9c9d8"), 255)
    return im


if __name__ == "__main__":
    im = build()
    out = os.path.join(ROOT, "assets", "snow", "ice_throne.png")
    im.save(out)
    pk.preview(im, 8).save(os.path.join(ROOT, "assets", "snow", "_ice_throne_x8.png"))
    print(out, im.size)

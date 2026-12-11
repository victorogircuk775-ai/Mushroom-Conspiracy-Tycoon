# -*- coding: utf-8 -*-
"""Вогняний вибух бомби: 6 кадрів по 32 px → assets/fx/fireblast.png (192x32).

Малюється з нуля, але в палітрі паку (PICO-8, як вибух мерця): біле ядро,
жовте й помаранчеве полум'я, червоний і вишневий край, далі дим. Краї
кульки рвані — шум із зерном, щоб кожен кадр був «намальований», а не коло
циркулем. Жодного згладжування: кожен піксель або є, або нема.

  python3 tools/make_fireblast.py
"""
import math, os, random
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "fx", "fireblast.png")

# палітра паку
WHITE = (255, 241, 232, 255)
YEL = (255, 236, 39, 255)
ORA = (255, 163, 0, 255)
RED = (255, 0, 77, 255)
WINE = (126, 37, 83, 255)
SMK_L = (194, 195, 199, 255)
SMK_M = (131, 118, 156, 255)
SMK_D = (95, 87, 79, 255)
FS = 32


def noise_r(ang, seed, amp):
    """Рваний край: кілька синусоїд із випадковими фазами."""
    rnd = random.Random(seed)
    v = 0
    for k in (3, 5, 7):
        v += math.sin(ang * k + rnd.random() * 6.28) * amp / k * 2
    return v


def fireball(im, ox, r, layers, seed, hole=0.0):
    """Кулька з шарами кольорів від краю до центру. hole — дим усередині."""
    cx, cy = FS // 2, FS // 2                  # у межах кадру
    for y in range(FS):
        for x in range(FS):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            edge = r + noise_r(ang, seed, max(1.0, r * 0.18))
            if d > edge:
                continue
            t = d / max(edge, 0.01)                 # 0 центр … 1 край
            if hole and t < hole:
                continue
            # шари: перший у списку — край
            n = len(layers)
            idx = min(n - 1, int((1 - t) * n))
            im.putpixel((ox + x, y), layers[idx])


def sparks(im, ox, n, rmin, rmax, cols, seed):
    rnd = random.Random(seed)
    cx, cy = ox + FS // 2, FS // 2
    for _ in range(n):
        a = rnd.random() * 6.28
        r = rmin + rnd.random() * (rmax - rmin)
        x, y = int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)
        if ox <= x < ox + FS and 0 <= y < FS:
            im.putpixel((x, y), rnd.choice(cols))


def puff(im, ox, cx, cy, r, cols, seed):
    """Клубок диму: світлий верх, темний низ. cx, cy — у межах кадру."""
    for y in range(FS):
        for x in range(FS):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if d > r + noise_r(math.atan2(dy, dx), seed, 0.8):
                continue
            c = cols[0] if dy < -r * 0.3 else (cols[2] if dy > r * 0.35 else cols[1])
            im.putpixel((ox + x, y), c)


def main():
    im = Image.new("RGBA", (FS * 6, FS), (0, 0, 0, 0))
    # 0 — спалах
    fireball(im, 0, 4, [ORA, YEL, WHITE], 1)
    sparks(im, 0, 6, 5, 8, [YEL, WHITE], 2)
    # 1 — розгорається
    fireball(im, 32, 8, [WINE, RED, ORA, YEL, WHITE], 3)
    sparks(im, 32, 10, 9, 12, [YEL, ORA], 4)
    # 2 — найбільший
    fireball(im, 64, 11, [WINE, RED, ORA, ORA, YEL, YEL, WHITE], 5)
    sparks(im, 64, 14, 12, 15, [ORA, RED, YEL], 6)
    # 3 — у середині вже дим
    fireball(im, 96, 12, [WINE, RED, ORA, YEL], 7, hole=0.0)
    for (dx, dy, r) in ((0, 0, 6), (-3, -3, 4)):
        puff(im, 96, 16 + dx, 16 + dy, r, [SMK_L, SMK_M, SMK_D], 8 + r)
    sparks(im, 96, 10, 13, 15, [ORA, RED], 9)
    # 4 — дим клубками, жарини
    for (dx, dy, r, sd) in ((-5, 1, 6, 10), (5, 2, 5, 11), (0, -5, 6, 12)):
        puff(im, 128, 16 + dx, 16 + dy, r, [SMK_L, SMK_M, SMK_D], sd)
    sparks(im, 128, 8, 10, 15, [ORA, RED, WINE], 13)
    # 5 — дим тане й піднімається
    for (dx, dy, r, sd) in ((-5, -3, 4, 14), (4, -6, 4, 15), (0, -10, 3, 16)):
        puff(im, 160, 16 + dx, 16 + dy, r, [SMK_M, SMK_M, SMK_D], sd)
    sparks(im, 160, 5, 8, 14, [RED, WINE], 17)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT)
    print("збережено", OUT, im.size)


if __name__ == "__main__":
    main()

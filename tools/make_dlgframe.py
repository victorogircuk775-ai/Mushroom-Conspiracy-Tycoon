# -*- coding: utf-8 -*-
"""Рамка вікна розмови — така, як на зразку від автора гри.

Темно-червона рамка з тонким світлим пасмом усередині, бірюзовий самоцвіт
у кожному куті, персикове тіло. Малюється як 9-фрагментна картинка 36x36
зі шматком 12: у CSS border-width:24px, тож усе стає рівно вдвічі більшим
і жоден піксель не розмивається.
"""
from PIL import Image
import base64, io, os

OUT   = "assets/ui"
DARK  = (43, 16, 22, 255)      # зовнішній контур
RED   = (143, 58, 60, 255)     # тіло рамки
LITE  = (189, 96, 98, 255)     # світле пасмо всередині рамки
DEEP  = (109, 38, 44, 255)     # тінь під пасмом
TAN   = (242, 194, 155, 255)   # тіло вікна

GEM_E = (18, 62, 74, 255)
GEM_B = (58, 169, 187, 255)
GEM_H = (127, 224, 236, 255)

LAYER = [DARK, RED, RED, LITE, DEEP, DEEP, DARK]

GEM = ["..#..",
       ".###.",
       "#####",
       ".###.",
       "..#.."]


def frame(n=36):
    im = Image.new("RGBA", (n, n), TAN)
    px = im.load()
    for y in range(n):
        for x in range(n):
            d = min(x, y, n - 1 - x, n - 1 - y)
            if d < len(LAYER):
                px[x, y] = LAYER[d]
    # самоцвіт у кожному куті, центр — на четвертому пікселі рамки
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4), (n - 4, n - 4)):
        for j, row in enumerate(GEM):
            for i, ch in enumerate(row):
                if ch != "#":
                    continue
                x, y = cx - 2 + i, cy - 2 + j
                edge = (i in (0, 4) or j in (0, 4) or
                        abs(i - 2) + abs(j - 2) == 2)
                px[x, y] = GEM_E if edge else GEM_B
        px[cx - 1, cy - 1] = GEM_H
        px[cx, cy] = GEM_B
    return im


def arrow():
    """Бірюзовий трикутник «далі» — 9x6, з темним обідком."""
    a = ["..#####..",
         "..#···#..",
         ".##···##.",
         "..#···#..",
         "...###...",
         "....#...."]
    a = ["#########",
         "#·······#",
         ".#·····#.",
         "..#···#..",
         "...#·#...",
         "....#...."]
    im = Image.new("RGBA", (9, 6), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(a):
        for x, ch in enumerate(row):
            if ch == "#":
                px[x, y] = GEM_E
            elif ch == "·":
                px[x, y] = GEM_B
    for x in range(1, 8):
        if px[x, 1][3]:
            px[x, 1] = GEM_H
    return im


def b64(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return base64.b64encode(b.getvalue()).decode()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    f, a = frame(), arrow()
    f.save(OUT + "/dlg_frame.png")
    a.save(OUT + "/dlg_arrow.png")
    print("FRAME", b64(f))
    print("ARROW", b64(a))

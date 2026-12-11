# -*- coding: utf-8 -*-
"""Крижані вороги — з авторських аркушів ворогів, заміною кольорів.

Скелети, привид і зомбі в паках намальовані палітрою PICO-8 (чорна
обвідка, #c2c3c7 кістка, #7e2553 тканина…). Кожен колір палітри має свою
холодну пару, тож аркуш перефарбовується цілим — усі 14 рядків анімації
лишаються авторськими, міняються лише кольори.

Фінальний бос — замерзлий король: брат із піраміди (фараон), у якого
золото стало сріблом, сині смуги — крижаними, а шкіра — синюватою.

  python3 tools/make_frost_foes.py [превʼю.png]
"""
import os, sys, colorsys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FOES = os.path.join(ROOT, "unity/MushroomImport/Art/Foes")
OUT = os.path.join(ROOT, "assets/frost")

# PICO-8 → холод
PICO_FROST = {
    "#5f574f": "#2c4a66",   # тінь кістки
    "#c2c3c7": "#a9dcf0",   # кістка → лід
    "#fff1e8": "#ffffff",   # відблиск
    "#7e2553": "#29366f",   # тканина
    "#ab5236": "#5a7fa8",   # дерево лука, іржа
    "#1d2b53": "#102033",   # темно-синій
    "#83769c": "#7fb4d6",   # обладунок
    "#ff004d": "#33e0ff",   # очі
    "#847c77": "#8fb0c8",   # сірий
}

FOE_SRC = {
    "frost_skelly": "skelly",
    "frost_archer": "skelly_archer",
    "frost_warrior": "skelly_warrior",
    "ice_wraith": "wraith",
    "frost_zombie": "zombie",
}


def frost_king():
    """Фараон → замерзлий король."""
    im = pk.load(os.path.join(FOES, "brother.png"))

    def warm(h, s, l):
        return s > 0.25 and (h < 70 or h > 330)          # червоне, помаранчеве, золоте

    def skin(h, s, l):
        return 15 <= h <= 40 and 0.15 < s <= 0.75 and l > 0.45

    # золото й червоне — у срібло з холодним відблиском
    im = pk.hue_recolor(im, pick=lambda h, s, l: warm(h, s, l) and not skin(h, s, l),
                        hue=205, sat=lambda s: s * 0.35, light=lambda l: min(0.97, l * 1.08))
    # шкіра — синювата, замерзла
    im = pk.hue_recolor(im, pick=skin, hue=210, sat=0.28, light=lambda l: min(0.9, l * 1.02))
    # сині смуги — крижані, світліші
    im = pk.hue_recolor(im, pick=lambda h, s, l: 180 <= h <= 230 and s > 0.4,
                        hue=190, sat=lambda s: min(1, s * 1.0), light=lambda l: min(0.92, l * 1.35 + 0.08))
    return im


def build():
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for k, src in FOE_SRC.items():
        im = pk.swap(pk.load(os.path.join(FOES, src + ".png")), PICO_FROST)
        im.save(os.path.join(OUT, k + ".png"))
        out[k] = im
    k = frost_king()
    k.save(os.path.join(OUT, "frost_king.png"))
    out["frost_king"] = k
    return out


if __name__ == "__main__":
    sheets = build()
    if len(sys.argv) > 1:
        items = []
        for k, im in sheets.items():
            fw = 32 if k == "frost_king" else 16
            items.append((k, im.crop((0, 0, fw, fw))))
        ref = [("skelly", pk.load(os.path.join(FOES, "skelly.png")).crop((0, 0, 16, 16))),
               ("wraith", pk.load(os.path.join(FOES, "wraith.png")).crop((0, 0, 16, 16))),
               ("brother", pk.load(os.path.join(FOES, "brother.png")).crop((0, 0, 32, 32)))]
        pk.sheet(ref + items, scale=5, cols=9).save(sys.argv[1])
    print("готово:", ", ".join(sheets))

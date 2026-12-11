# -*- coding: utf-8 -*-
"""Нові предмети, намальовані з нуля піксель за пікселем (не перефарбовані).

  lantern    — ліхтар Картографа: уночі світить удвічі далі (нагорода Backrooms)
  glowcap    — світляний гриб: росте вночі на траві; їжа + нічний зір
  firebomb   — вогняна бомба: кидається вперед і вибухає (кузня Грима)
  moon_charm — місячний оберіг: уночі меч б'є на третину сильніше (рідко з нічних)
  hot_tea    — термос із чаєм: ситість, здоров'я й повна витривалість (Лейла)

Стиль паків (assets/STYLE.md): 16x16, обвідка темна, але кольорова (не
чорна), світло згори зліва, тіні в холодне/фіолетове, 7–15 кольорів.

  python3 tools/make_new_items.py [прев'ю.png]  ->  assets/items/*.png
"""
import math, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "items")

LANTERN = [
    "................",
    "......oooo......",
    ".....o....o.....",
    ".....o....o.....",
    "....oooooooo....",
    "...occbbbbbbao..",
    "...obbbbbbbbao..",
    "....oaaaaaaao...",
    "....ohryyyrgo...",
    "....ohywwyrgo...",
    "....ogywwyrgo...",
    "....ogryyrrgo...",
    "....oaaaaaaao...",
    "...occbbbbbbao..",
    "...oaaaaaaaaao..",
    "....ooooooooo...",
]
LANTERN_PAL = {"o": "#2a1a12", "a": "#4a3a36", "b": "#6e5a50", "c": "#9c8676",
               "g": "#c98a2e", "h": "#ffe9a8", "y": "#ffd75e", "w": "#fff6c8", "r": "#f08a2a"}

GLOWCAP = [
    "............g...",
    "......oooo......",
    "....oolllmoo....",
    "...olsllmmmdo...",
    "..olllmmsmmmdo..",
    "..olmsmmmmmddo..",
    "..oddmmmmmdddo..",
    "...oooottuoooo..",
    "g.....otuo......",
    "......ottuo.....",
    "......otuuo...g.",
    ".....ottuuo.....",
    ".....otuuuo.....",
    "....oqqqqqqo....",
    ".....oooooo.....",
    "................",
]
GLOWCAP_PAL = {"o": "#1b2a4a", "d": "#2b6f9e", "m": "#3fa7d6", "l": "#8ee8ff",
               "s": "#e8fbff", "t": "#e9e2cf", "u": "#b9ad95", "q": "#4f7a3a", "g": "#b8ffff"}

FIREBOMB = [
    "..........s.s...",
    "...........S....",
    "..........sfs...",
    "..........f.....",
    ".........ff.....",
    "......ooooo.....",
    "....oocbbbboo...",
    "...ocdbbbbbbao..",
    "..ocdbbbbbbbbao.",
    "..obbbbbbbbbaao.",
    "..orrrrRrrrrrro.",
    "..oaaaaaaaaaaao.",
    "...oaaaaaaaaao..",
    "....ooaaaaaoo...",
    "......ooooo.....",
    "................",
]
FIREBOMB_PAL = {"o": "#1a1018", "a": "#2e2433", "b": "#4a3d52", "c": "#7a6b85", "d": "#c9bfd4",
                "f": "#b98a52", "s": "#ffd75e", "S": "#fff6c8", "r": "#b8322a", "R": "#e8574a"}

HOT_TEA = [
    "......s...s.....",
    ".....s...s......",
    "......s...s.....",
    ".....oooooo.....",
    "....onnnnnmo....",
    "....oddddddo....",
    ".....onnnmo.....",
    "....occbbbao....",
    "....ocbbbbao....",
    "....onnnnnmo....",
    "....ocbbbbao....",
    "....ocbbbbao....",
    "....ocbbbbao....",
    "....onnnnnmo....",
    "....oddddddo....",
    ".....oooooo.....",
]
HOT_TEA_PAL = {"o": "#2a1a20", "a": "#8c2f39", "b": "#c0444f", "c": "#e86a6f",
               "m": "#9aa3b0", "n": "#c9d1dc", "d": "#5e6672", "s": "#eaf2f8"}


def moon_charm():
    """Півмісяць на шнурку: коло мінус зсунуте коло, тон — за відстанню
    від освітленого лівого краю; у вигині — блакитний камінчик."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    cx, cy, r = 7.2, 10.0, 4.9
    ix, iy, ir = 9.4, 8.9, 4.0
    ramp = [pk.hex2rgb(c) for c in ("#eef2ff", "#bcc6e6", "#8a93b8", "#5d6590")]
    for y in range(16):
        for x in range(16):
            inside = (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r
            cut = (x + 0.5 - ix) ** 2 + (y + 0.5 - iy) ** 2 <= ir * ir
            if inside and not cut:
                d = (x - (cx - r)) + (y - (cy - r)) * 0.6
                k = 0 if d < 2.2 else 1 if d < 4.2 else 2 if d < 6.5 else 3
                px[x, y] = ramp[k] + (255,)
    # камінчик у вигині
    for (x, y, c) in ((9, 11, "#7ad7ff"), (10, 11, "#3a8fc0"), (9, 12, "#3a8fc0"), (10, 12, "#245f8c")):
        px[x, y] = pk.hex2rgb(c) + (255,)
    im = pk.outline(im, "#1d1a3a")
    px = im.load()
    # шнурок: V від верхніх кутів до вушка над місяцем
    cord = pk.hex2rgb("#7a5a9a") + (255,)
    for i in range(5):
        px[2 + i, i] = cord
        px[13 - i, i] = cord
    px[7, 4] = pk.hex2rgb("#c9a24a") + (255,)       # золоте вушко
    px[8, 4] = pk.hex2rgb("#c9a24a") + (255,)
    px[7, 5] = pk.hex2rgb("#8a6a2a") + (255,)
    return im


def grid(rows, pal):
    for r in rows:
        assert len(r) == 16, (r, len(r))
    assert len(rows) == 16
    return pk.from_grid(rows, pal)


def build():
    return {
        "lantern": grid(LANTERN, LANTERN_PAL),
        "glowcap": grid(GLOWCAP, GLOWCAP_PAL),
        "firebomb": grid(FIREBOMB, FIREBOMB_PAL),
        "moon_charm": moon_charm(),
        "hot_tea": grid(HOT_TEA, HOT_TEA_PAL),
    }


if __name__ == "__main__":
    items = build()
    os.makedirs(OUT, exist_ok=True)
    for k, im in items.items():
        im.save(os.path.join(OUT, k + ".png"))
        print(k, len(pk.palette(im)), "кольорів")
    if len(sys.argv) > 1:
        sh = Image.new("RGBA", (5 * 20, 20), (58, 50, 62, 255))
        for i, im in enumerate(items.values()):
            sh.alpha_composite(im, (i * 20 + 2, 2))
        sh.resize((sh.width * 8, sh.height * 8), Image.NEAREST).save(sys.argv[1])

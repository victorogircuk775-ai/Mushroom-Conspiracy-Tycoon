# -*- coding: utf-8 -*-
"""Новий сніговий біом — з авторських спрайтів.

Старі асети льоду (бірюзове кругле дерево, кущ, синя квітка) замінюються.
Основа — те, що вже є в паках гри:
  * ялини (tree_big, tree_small): найсвітліший зелений у них лежить на
    верхньому краї кожного ярусу — його замінюємо на сніг, і сніг сідає
    рівно туди, куди падав би насправді; решта зелених — холодна зимова
    зелень;
  * голе дерево з пустелі (d_dead_tree): гілки під снігом;
  * камені (rock_big, rock_2): синьо-сірі, з шапкою снігу, а замість
    травички під ними — замет;
  * кущ (v_bush): зимовий, під снігом;
  * кристали вулкана (v_crystals): перефарбовані в лід;
  * сніговик — новий, намальований за правилами паків.
Результат — assets/snow/*.png і аркуш assets/snow/snow_props.png.

  python3 tools/make_snow.py [превʼю.png]
"""
import os, sys, colorsys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = os.path.join(ROOT, "unity/MushroomImport/Art/Sheets/")
OUT = os.path.join(ROOT, "assets/snow")


def crop(sh, x, y, w, h):
    return pk.load(A + sh + ".png").crop((x, y, x + w, y + h))


def is_green(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return 70 <= h * 360 <= 170 and s > 0.25


# ── ялини ───────────────────────────────────────────────────────────────
# зелена рампа ялини від найтемнішого до найсвітлішого
PINE_SRC = ["#123708", "#194b0c", "#1b520d", "#1d620a", "#226610", "#297a13",
            "#379d1b", "#46c025", "#51dc2c"]
# зимова: темна синьо-зелена хвоя, два найсвітліші тони — сніг
PINE_DST = ["#0b1d22", "#10303a", "#143843", "#1a4550", "#1f505c", "#2a6470",
            "#3a7f86", "#e3edf5", "#ffffff"]
TRUNK_SRC = ["#371d11", "#4e2e1e", "#7a4831"]
TRUNK_DST = ["#2a1712", "#40261c", "#64402e"]


FOLIAGE = {"#379d1b", "#226610", "#1b520d"}       # тони самої хвої
MOUND = {"#51dc2c": "#ffffff", "#46c025": "#f2f6fa", "#297a13": "#e3edf5",
         "#1d620a": "#d2e0ea", "#226610": "#c4d5e2", "#194b0c": "#afc3d2",
         "#123708": "#9db3c4", "#1b520d": "#b9cbd8", "#379d1b": "#e3edf5"}


def snowy_pine(src):
    # Травичка під деревом: рядки, де вже немає жодного тону хвої, — там
    # тепер замет зі своєю тінню, а стовбур лишається.
    src = src.copy()
    px = src.load()
    W, H = src.size
    base = H
    for y in range(H - 1, -1, -1):
        row = {pk.rgb2hex(px[x, y][:3]) for x in range(W) if px[x, y][3]}
        if row & FOLIAGE:
            break
        base = y
    for y in range(base, H):
        for x in range(W):
            r, g, b, a = px[x, y]
            h = pk.rgb2hex((r, g, b))
            if a and h in MOUND:
                px[x, y] = pk.hex2rgb(MOUND[h]) + (a,)
    im = pk.ramp_swap(src, PINE_SRC, PINE_DST)
    im = pk.ramp_swap(im, TRUNK_SRC, TRUNK_DST)
    # шапка по верхньому силуету, лише на хвою
    hv = {pk.hex2rgb(c) for c in PINE_DST[:7]}
    return pk.snowcap(im, depth=2, only=lambda r, g, b: (r, g, b) in hv)


# ── голе дерево під снігом ──────────────────────────────────────────────
DEAD_SRC = ["#3f2832", "#684945", "#7f5b4d", "#a37865"]
DEAD_DST = ["#2b2230", "#4d4150", "#665a66", "#8a7f88"]


def blue_shadow(im):
    """Тінь у паках — напівпрозорий чорний. На снігу тінь блакитна."""
    out = im.copy(); px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a and a < 255 and r < 40 and g < 40 and b < 40:
                px[x, y] = (70, 98, 132, max(1, int(a * 0.55)))
    return out


def snowy_dead(src):
    im = pk.ramp_swap(src, DEAD_SRC, DEAD_DST)
    im = blue_shadow(im)
    return pk.snowcap(im, depth=2, only=lambda r, g, b: (r, g, b) != (0, 0, 0))


# ── камені ──────────────────────────────────────────────────────────────
ROCK_SRC = ["#5e5e5e", "#8d8d8d", "#a7aaad"]
ROCK_DST = ["#4a5566", "#748296", "#9aa8ba"]


def snowy_rock(src):
    im = pk.ramp_swap(src, ROCK_SRC, ROCK_DST)
    # травичка під каменем → замет
    im = pk.swap(im, {"#194b0c": "#aebfce", "#1d620a": "#c9d9e6"})
    return pk.snowcap(im, depth=2)


# ── кущ ─────────────────────────────────────────────────────────────────
BUSH_SRC = ["#13383a", "#205d41", "#37994b", "#5ab644", "#9ad570"]
BUSH_DST = ["#173647", "#27566a", "#3f7c86", "#e3edf5", "#ffffff"]


def snowy_bush(src):
    im = pk.ramp_swap(src, BUSH_SRC, BUSH_DST)
    return pk.snowcap(im, depth=2, only=lambda r, g, b: (r, g, b) != (0x0e, 0x1d, 0x2c))


# ── крижаний кристал ────────────────────────────────────────────────────
def ice_crystal(src):
    """Теплі відтінки → холодний блакитний і світліше; темна порода під
    кристалами — синьо-сіра, а зверху на ній сніг."""
    im = pk.hue_recolor(src, pick=lambda h, s, l: s > 0.15, hue=192,
                        sat=lambda s: min(1, s * 0.8 + 0.15),
                        light=lambda l: min(0.98, l * 1.25 + 0.08))
    im = pk.hue_recolor(im, pick=lambda h, s, l: s <= 0.15 and l > 0.04, hue=215,
                        sat=0.18, light=lambda l: min(0.9, l * 1.6 + 0.12))
    return pk.snowcap(im, depth=1, only=lambda r, g, b: not (r > 150 and b > 200))


# ── сніговик: новий, у стилі персонажів (чорна обвідка, світло зліва) ──
SNOWMAN = [
    "................",
    "......0000......",
    ".....0bbbb0.....",
    ".....0hhhh0.....",
    "....00000000....",
    ".....0wwww0.....",
    "....0wwkwkw0....",
    "....0wwwowl0....",
    ".....0wwww0.....",
    "...0rrrrrrrr0...",
    "..0wwwwrrwwwl0..",
    ".0wwwwwkwwwwll0.",
    ".0wwwwwwwwwwll0.",
    ".0wwwwwkwwwwll0.",
    "..0wwwwwwwwll0..",
    "...0lllllllll0..",
]
SNOWMAN_PAL = {"0": "#000000", "w": "#ffffff", "l": "#c6d6e3", "k": "#1d1b22",
               "o": "#f08a2a", "b": "#2b2b3a", "h": "#4a4a5e", "r": "#c0283c"}


def snowman():
    # 15 рядків поверху + 16-й — тінь; ширина рівно 16
    rows = [r[:16].ljust(16, ".") for r in SNOWMAN]
    return pk.from_grid(rows, SNOWMAN_PAL)


def build():
    os.makedirs(OUT, exist_ok=True)
    props = {
        "s_pine_big":   snowy_pine(crop("trees", 36, 3, 34, 61)),
        "s_pine_small": snowy_pine(crop("trees", 5, 16, 22, 32)),
        "s_dead_tree":  snowy_dead(crop("dprops", 192, 1, 36, 57)),
        "s_rock_big":   snowy_rock(crop("details", 9, 13, 17, 14)),
        "s_rock_small": snowy_rock(crop("details", 29, 22, 12, 9)),
        "s_bush":       snowy_bush(crop("vobj", 321, 131, 30, 28)),
        "s_crystal":    ice_crystal(crop("vprops", 50, 1, 32, 16)),   # нижче в паку лежать чужі уламки
        "s_snowman":    snowman(),
    }
    for k, im in props.items():
        im.save(os.path.join(OUT, k + ".png"))
    return props


def pack(props):
    """Усе в один аркуш одним рядом, з координатами для таблиці OBJECTS."""
    order = list(props)
    W = sum(props[k].width + 1 for k in order)
    H = max(props[k].height for k in order)
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    where = {}
    x = 0
    for k in order:
        im = props[k]
        sheet.alpha_composite(im, (x, 0))
        where[k] = (x, 0, im.width, im.height)
        x += im.width + 1
    sheet.save(os.path.join(OUT, "snow_props.png"))
    return where


if __name__ == "__main__":
    props = build()
    where = pack(props)
    for k, v in where.items():
        print("%-14s fr:[%d,%d] w:%d h:%d" % (k, v[0], v[1], v[2], v[3]))
    if len(sys.argv) > 1:
        ref = [("tree_big", crop("trees", 36, 3, 34, 61)), ("i_tree (старе)", crop("iceprops", 0, 0, 30, 32))]
        pk.sheet(ref + list(props.items()), scale=3, cols=10).save(sys.argv[1])

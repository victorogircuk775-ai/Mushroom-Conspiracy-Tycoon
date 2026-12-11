# -*- coding: utf-8 -*-
"""Нове спорядження гри — з авторських спрайтів, заміною рампи кольорів.

Метод той самий, що автор схвалив на залізному мечі: форма лишається його,
міняється лише рампа відтінків (див. assets/STYLE.md і tools/pixelkit.py).
Результат — assets/items/*.png; звідти tools/embed_items.py кладе їх у гру.

  python3 tools/make_items.py [аркуш-превʼю.png]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "unity/MushroomImport/Art/Items")
OUT = os.path.join(ROOT, "assets/items")

# ── меч: клинок, гарда й руків'я мають свої кольори в бронзовому мечі ──
BLADE_SRC = ["#361414", "#5b2c28", "#815553", "#d7996e", "#dfbda5", "#ffffff"]
GUARD_SRC = ["#361414", "#5b2c28", "#815553", "#d7996e"]
HANDLE_SRC = ["#271e17", "#433421", "#806535"]


def in_guard(x, y):
    """Гарда — хрестовина в лівій нижній частині (рядки 7-11)."""
    return 7 <= y <= 11 and x <= 7


def sword(blade, guard, handle=None, gem=None):
    """blade — 6 кольорів від обвідки до відблиску, guard — 4, handle — 3.
    gem — (x, y, колір, відблиск): самоцвіт у гарді."""
    src = pk.load(os.path.join(SRC, "bronze_sword.png"))
    bm = dict(zip(BLADE_SRC, blade))
    gm = dict(zip(GUARD_SRC, guard))
    hm = dict(zip(HANDLE_SRC, handle)) if handle else {}
    px = src.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h = pk.rgb2hex((r, g, b))
            if in_guard(x, y) and h in gm:
                px[x, y] = pk.hex2rgb(gm[h]) + (a,)
            elif h in bm:
                px[x, y] = pk.hex2rgb(bm[h]) + (a,)
            elif h in hm:
                px[x, y] = pk.hex2rgb(hm[h]) + (a,)
    if gem:
        gx, gy, c, hl = gem
        px[gx, gy] = pk.hex2rgb(c) + (255,)
        if hl:
            px[gx - 1, gy] = pk.hex2rgb(hl) + (255,)
    return src


# ── броня: мідна рампа з восьми кольорів, від обвідки до блиску ─────────
ARMOR_SRC = ["#2c1515", "#51302e", "#61433d", "#9f6a5c", "#9c7978", "#cda081", "#d5c3b7", "#f5f5f5"]


def armor(piece, ramp):
    return pk.ramp_swap(pk.load(os.path.join(SRC, "cu_%s.png" % piece)), ARMOR_SRC, ramp)


# ── рампи ───────────────────────────────────────────────────────────────
# Кожна зсуває відтінок так само, як паки: тінь — у фіолетове/червоне,
# світло — у жовте чи блакитне, найсвітліший піксель — майже білий.
IRON_BLADE = ["#1d1b2b", "#3b4058", "#65708c", "#a7b4c8", "#d3dde8", "#ffffff"]
IRON_GUARD = ["#1d1b2b", "#2c3043", "#4c546b", "#7d8ca5"]

SUN_BLADE = ["#3a1d0c", "#6b3a12", "#a8641c", "#e3a83a", "#f5d27a", "#fff6d0"]
SUN_GUARD = ["#2a1408", "#5a2e0e", "#8c4f16", "#c98a2a"]
SUN_HANDLE = ["#2a1114", "#5a1e25", "#8e3a3a"]

OBS_BLADE = ["#0c050a", "#24101f", "#3a1a38", "#5a2a52", "#ff7a3d", "#ffc06b"]
OBS_GUARD = ["#0c050a", "#1e1a24", "#353041", "#57506a"]
OBS_HANDLE = ["#140e10", "#2e2226", "#4e3a40"]

FROST_BLADE = ["#0e1a2a", "#1f4a6b", "#3f86b0", "#8fd3ea", "#c9f1fb", "#ffffff"]
FROST_GUARD = ["#0e1a2a", "#2a4560", "#5a7f9c", "#a9c6da"]
FROST_HANDLE = ["#141a33", "#24305c", "#3c4f8a"]

IRON_ARMOR = ["#191c26", "#343a4a", "#464e60", "#6b7890", "#7f8899", "#a8b4c6", "#c9d2de", "#f4f7fb"]
FROST_ARMOR = ["#0f2233", "#1f4561", "#2c5d7d", "#4e95b8", "#6aa3bf", "#9ad8ea", "#c6eef7", "#ffffff"]

# ── серце: нове, намальоване за правилами паків ─────────────────────────
# Обвідка — темний відтінок свого ж червоного, світло зверху зліва,
# білий відблиск, тінь справа знизу.
HEART = [
    "................",
    "..0000....0000..",
    ".033320..022220.",
    "0344332002222210",
    "0344322222222210",
    "0343222222222110",
    "0332222222221110",
    ".02222222221110.",
    "..022222221110..",
    "...0222221110...",
    "....02221110....",
    ".....022110.....",
    "......0210......",
    ".......00.......",
    "................",
    "................",
]
HEART_PAL = {"0": "#4a0d1c", "1": "#8e1c32", "2": "#d63a4a", "3": "#ff8f96", "4": "#ffffff"}


def heart():
    assert all(len(r) == 16 for r in HEART), "серце має бути рівно 16 у ширину"
    return pk.from_grid(HEART, HEART_PAL)


def build():
    os.makedirs(OUT, exist_ok=True)
    items = {
        "iron_sword": sword(IRON_BLADE, IRON_GUARD),
        "sun_sabre": sword(SUN_BLADE, SUN_GUARD, SUN_HANDLE, gem=(4, 9, "#d01c3c", "#ff8a9a")),
        "obsidian_blade": sword(OBS_BLADE, OBS_GUARD, OBS_HANDLE),
        "frost_blade": sword(FROST_BLADE, FROST_GUARD, FROST_HANDLE, gem=(4, 9, "#7fe8ff", "#ffffff")),
        "iron_helm": armor("helm", IRON_ARMOR),
        "iron_chest": armor("chest", IRON_ARMOR),
        "iron_legs": armor("legs", IRON_ARMOR),
        "frost_helm": armor("helm", FROST_ARMOR),
        "frost_chest": armor("chest", FROST_ARMOR),
        "frost_legs": armor("legs", FROST_ARMOR),
        "heart_crystal": heart(),
    }
    for k, im in items.items():
        im.save(os.path.join(OUT, k + ".png"))
    return items


if __name__ == "__main__":
    items = build()
    if len(sys.argv) > 1:
        ref = [("bronze_sword", pk.load(os.path.join(SRC, "bronze_sword.png"))),
               ("cu_chest", pk.load(os.path.join(SRC, "cu_chest.png")))]
        pk.sheet(ref + list(items.items()), scale=6, cols=7).save(sys.argv[1])
    print("готово:", ", ".join(items))

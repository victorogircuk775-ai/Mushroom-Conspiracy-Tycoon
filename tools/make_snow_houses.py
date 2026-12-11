# -*- coding: utf-8 -*-
"""Хати крижаної застави — ті самі хати села, але з дахами під снігом.

Береться черепиця кожної хати (за відтінком і лише вище за низ даху, щоб
не зачепити червоні двері чи коричневі балки) і переводиться в рампу
снігу за яскравістю: найтемніша черепиця стає синьо-сірою тінню, світла —
білою. Візерунок черепиці лишається, тільки тепер він засипаний.
На гребені й верхніх краях — ще й шапка (pixelkit.snowcap).

  python3 tools/make_snow_houses.py
    -> assets/snow/houses_snow.png і координати для таблиці EOBJ
"""
import base64, colorsys, io, os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelkit as pk

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAME = os.path.join(ROOT, "chapter2_60.html")

# id: (x, y, w, h, перевірка відтінку черепиці, низ даху в рядках спрайта)
HOUSES = {
    "vbs_stone1": (17, 769, 94, 127, lambda h, s, l: 185 <= h <= 225 and s > 0.25, 94),
    "vbs_long1":  (17, 669, 158, 83, lambda h, s, l: (h <= 32 or h >= 330) and s > 0.15, 49),
    "vbs_stone2": (145, 769, 94, 127, lambda h, s, l: 90 <= h <= 200 and s > 0.12 and l < 0.55, 94),
    "vbs_house8": (913, 37, 94, 123, lambda h, s, l: (h <= 50 or h >= 330) and s > 0.2 and l < 0.6, 84),
}
# темніше за це вважається обвідкою, якщо межує з чимось, що не черепиця
OUTLINE_L = {}
SNOW = ["#55667f", "#7f93ad", "#adbfd3", "#d6e2ee", "#f4f8fc"]


def sheet():
    s = open(GAME, encoding="utf-8").read()
    m = re.search(r'vbuild:\s*"([^"]+)"', s)
    return Image.open(io.BytesIO(base64.b64decode(m.group(1)))).convert("RGBA")


def snow_roof(im, pick, bottom, cut=0.13):
    px = im.load()
    W, H = im.width, im.height
    # 1) усе, що за відтінком схоже на черепицю
    cand = {}
    for y in range(min(bottom, H)):
        for x in range(W):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if pick(h * 360, s, l):
                cand[(x, y)] = (l, pk.lum((r, g, b)))
    # 2) темне, що межує з порожнечею чи з іншим матеріалом (камінь, скло),
    #    — це обвідка; її лишаємо, інакше дах зливається з фронтоном
    sel = []
    for (x, y), (l, L) in cand.items():
        if l < cut:
            border = any((x + dx, y + dy) not in cand for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if border:
                continue
        sel.append((x, y, L))
    if not sel:
        return im
    ls = sorted(t[2] for t in sel)
    # межі рампи — за квантилями, щоб кожен відтінок черепиці мав свій сніг
    cuts = [ls[int(len(ls) * q)] for q in (0.12, 0.35, 0.62, 0.86)]
    for x, y, L in sel:
        k = sum(L > c for c in cuts)
        px[x, y] = (*pk.hex2rgb(SNOW[k]), 255)
    return im


def build():
    src = sheet()
    out = {}
    for k, (x, y, w, h, pick, bottom) in HOUSES.items():
        im = src.crop((x, y, x + w, y + h))
        im = snow_roof(im, pick, bottom, OUTLINE_L.get(k, 0.13))
        out[k] = im
    order = list(out)
    W = sum(out[k].width + 1 for k in order)
    H = max(out[k].height for k in order)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    where, x = {}, 0
    for k in order:
        sh.alpha_composite(out[k], (x, 0))
        where[k] = (x, 0, out[k].width, out[k].height)
        x += out[k].width + 1
    p = os.path.join(ROOT, "assets", "snow", "houses_snow.png")
    sh.save(p)
    for k, v in where.items():
        print(k, "fr:[%d,%d] w:%d h:%d" % v)
    return sh


if __name__ == "__main__":
    im = build()
    pk.preview(im, 3).save("/tmp/houses_snow_x3.png" if len(sys.argv) < 2 else sys.argv[1])

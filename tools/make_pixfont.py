# -*- coding: utf-8 -*-
"""Атлас того самого шрифту для полотна крамниці.

Полотно крамниці розтягують утричі, тому ctx.fillText там мазався навіть
рівним кеглем. Тому крамниця малює текст картинкою: смуга з усіма літерами
плюс табличка «символ -> [зсув, ширина]». Літери білі — гра підфарбовує їх
через composite source-in.

Дає два розміри: sm (1 піксель шрифту = 1 піксель полотна) і lg (вдвічі).
"""
import base64, io, json, sys
from PIL import Image

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from make_uafont import cells, rects, BASE

ROWS = 9          # 7 рядків над базовою лінією + 2 виносних


def atlas(scale):
    cs = cells()
    order = sorted(cs, key=ord)
    meta, x = {}, 0
    for ch in order:
        top, rows = cs[ch]
        w = max(len(r) for r in rows)
        adv = (3 if ch == " " else w + 1) * scale
        meta[ch] = [x, adv]
        x += adv
    im = Image.new("RGBA", (max(1, x), ROWS * scale), (0, 0, 0, 0))
    px = im.load()
    for ch in order:
        x0 = meta[ch][0]
        top, rows = cs[ch]
        for (rx, ry, rw, rh) in rects(top, rows):
            for j in range(rh * scale):
                for i in range(rw * scale):
                    px[x0 + rx * scale + i, ry * scale + j] = (255, 255, 255, 255)
    return {"h": ROWS * scale, "base": (BASE + 1) * scale, "g": meta}, im


def b64(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return base64.b64encode(b.getvalue()).decode()


def build():
    out = {"meta": {}, "img": {}}
    for key, sc in (("sm", 1), ("lg", 2)):
        m, im = atlas(sc)
        out["meta"][key] = m
        out["img"][key] = b64(im)
    return out


if __name__ == "__main__":
    d = build()
    print(json.dumps(d["meta"], ensure_ascii=False, separators=(",", ":")))
    for k in ("sm", "lg"):
        print(k, len(d["img"][k]))

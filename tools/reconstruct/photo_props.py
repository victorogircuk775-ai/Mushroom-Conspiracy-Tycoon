#!/usr/bin/env python3
"""Знаходить у фото кожен предмет і підбирає до нього річ із паку.

Предмет — це все, що лишилось після підлоги, стіни, кислоти й порожнечі.
Збираємо такі пікселі у зв'язні плями, а тоді дивимось на розмір і
середній колір плями: золото жовте, глек помаранчевий, кістки білі,
ящик коричневий, вітраж рожевий. Пак інший, тож підбираємо не однакове,
а найближче за змістом.
"""
from collections import deque
import numpy as np

def blobs(a, classify, minpx=14):
    teal, void, bluish, dark = classify(a)
    other = ~(teal | void | bluish)
    H, W = other.shape
    seen = np.zeros_like(other)
    out = []
    for y0 in range(H):
        for x0 in range(W):
            if seen[y0, x0] or not other[y0, x0]: continue
            q = deque([(x0, y0)]); seen[y0, x0] = 1; pix = []
            while q:
                x, y = q.popleft(); pix.append((x, y))
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                    p, r = x+dx, y+dy
                    if 0 <= p < W and 0 <= r < H and not seen[r, p] and other[r, p]:
                        seen[r, p] = 1; q.append((p, r))
            if len(pix) < minpx: continue
            xs = [p[0] for p in pix]; ys = [p[1] for p in pix]
            col = a[[p[1] for p in pix], [p[0] for p in pix]].mean(axis=0)
            out.append({'x': min(xs), 'y': min(ys),
                        'w': max(xs)-min(xs)+1, 'h': max(ys)-min(ys)+1,
                        'n': len(pix), 'col': [int(v) for v in col]})
    return out

def pick(b, terrain=None):
    """Яку річ із паку покласти на місце цієї плями.

    terrain — клас клітинки під плямою. Він потрібен, бо колір сам по собі
    плутає смолоскип на стіні з монетами на підлозі: обоє жовті. Те, що
    світиться на цеглі — вогонь; те саме на підлозі — золото.
    """
    r, g, bl = b['col']; w, h, n = b['w'], b['h'], b['n']
    if w > 300 or h > 200: return None            # рамка кадру, не предмет
    on_wall = terrain == 'wall'

    # рожеве й бузкове — вітраж і кольорове світло від нього
    if r > 170 and bl > 90 and g < r - 60:
        return 'dgd_260_4' if h > 40 else 'dgd_324_4'
    # золоте: на стіні це вогонь, на підлозі — золото
    if r > 200 and g > 120 and bl < 100:
        if on_wall or (w < 12 and h < 14): return 'dg_273_244'
        return 'dg_35_181' if n > 150 else ('dg_0_181' if n > 90 else 'dg_65_192')
    # білі кістки
    if r > 190 and g > 190 and bl > 185:
        return 'dg_224_96' if h > 20 else 'dg_241_132'
    # темні вузькі штуки на стелі — канделябри
    if h > 18 and w < 10 and max(r, g, bl) < 90:
        return 'dg_258_224'
    # деревина й глина
    if 70 <= r <= 190 and 30 <= g <= 115 and bl < 105:
        if w > 55 and h > 40: return 'dg_129_43'      # ящики купою
        if w > 55:            return 'dg_176_42'      # дошки, широке
        if h > 30 and w < 30: return 'dgd_240_176'    # двері
        if 16 <= w <= 32 and 20 <= h <= 34: return 'dg_338_161'   # глек
        if n > 300:           return 'dg_48_236'      # бочка
        return 'dg_306_162'
    # сірий камінь
    if abs(r-g) < 14 and abs(g-bl) < 14 and 70 < r < 170:
        if w > 100 or h > 100: return 'FIELD'         # поле дрібноти, не одна річ
        if h > 34: return 'dg_209_144'                # статуя
        if n > 120: return 'dg_64_32'                 # уламки
        return 'dg_51_17'                             # камінь
    # дуже темне й дрібне — казан, гармата
    if n > 40 and max(r, g, bl) < 60: return 'dg_306_162'
    return None

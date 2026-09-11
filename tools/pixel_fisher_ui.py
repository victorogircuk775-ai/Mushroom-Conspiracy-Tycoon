# -*- coding: utf-8 -*-
"""Ріже з пака Cute Fantasy UI дев'ятишматки для вигляду редактора.

Вигляд pixel_fisher/editor.html зібрано з цього пака: рамки панелей і
кнопки — його спрайти, вставлені в CSS як border-image. Щоб перерізати
(інший колір кнопок, інша панель) — правити координати нижче й запустити:

    python3 tools/pixel_fisher_ui.py ~/тека-з-паком

Скрипт кладе PNG-и в ./ui9 і друкує їхні data-URL, які й ідуть у <style>
редактора. Аркушів пака в репозиторії немає: ліцензія забороняє роздавати
ассети окремо.
"""
# Дев'ятишматок — це маленька картинка, з якої браузер бере чотири кути,
# чотири краї й середину. Тому кути беремо з кутів панелі, краї — з
# середини її сторін, і складаємо все в один квадрат.
from PIL import Image
import base64, io, os

import sys
B = (sys.argv[1].rstrip('/') + '/Cute_Fantasy_UI/UI/') if len(sys.argv) > 1 else 'Cute_Fantasy_UI/UI/'
out = {}

def nine(im, box, k, fill=None):
    """box — рамка елемента на аркуші, k — товщина кута.
    fill — колір середини: у панелі посередині сидять комірки, тож
    брати її звідти не можна, інакше на всій панелі проступлять квадрати."""
    x, y, w, h = box
    dst = Image.new('RGBA', (k*3, k*3), (0,0,0,0))
    mx, my = x + (w - k)//2, y + (h - k)//2
    parts = [((x, y), (x, y)), ((k, 0), (mx, y)), ((k*2, 0), (x+w-k, y)),
             ((0, k), (x, my)), ((k, k), (mx, my)), ((k*2, k), (x+w-k, my)),
             ((0, k*2), (x, y+h-k)), ((k, k*2), (mx, y+h-k)), ((k*2, k*2), (x+w-k, y+h-k))]
    for (dx, dy), (sx, sy) in parts:
        dst.paste(im.crop((sx, sy, sx+k, sy+k)), (dx, dy))
    if fill:
        dst.paste(fill, (k, k, k*2, k*2))
    return dst

def pill(im, box, kx, ky):
    """Кнопка: кути ширші за висоту, тож і зріз різний по осях."""
    x, y, w, h = box
    dst = Image.new('RGBA', (kx*2+2, ky*2+2), (0,0,0,0))
    mx, my = x + (w-2)//2, y + (h-2)//2
    parts = [((0,0),(x,y)), ((kx,0),(mx,y)), ((kx+2,0),(x+w-kx,y)),
             ((0,ky),(x,my)), ((kx,ky),(mx,my)), ((kx+2,ky),(x+w-kx,my)),
             ((0,ky+2),(x,y+h-ky)), ((kx,ky+2),(mx,y+h-ky)), ((kx+2,ky+2),(x+w-kx,y+h-ky))]
    for (dx,dy),(sx,sy) in parts:
        bw = kx if dx != kx else 2
        bh = ky if dy != ky else 2
        dst.paste(im.crop((sx, sy, sx+bw, sy+bh)), (dx, dy))
    return dst

prem = Image.open(B+'UI_Premade.png').convert('RGBA')
btns = Image.open(B+'UI_Buttons.png').convert('RGBA')

TAN = prem.getpixel((111, 172))                       # рівний колір панелі
out['panel'] = nine(prem, (108, 154, 120, 28), 4, TAN)   # 4, а не 6: інакше край чіпляє комірки
out['slot']  = prem.crop((114, 158, 130, 174))        # темна комірка всередині панелі
print('колір панелі', TAN)
FAM = {'btn':16, 'green':112, 'gold':208, 'red':256}
for name, row in FAM.items():
    for state, col in (('', 0), ('_hi', 32), ('_dn', 64)):
        out[('btn' if name == 'btn' else 'btn_'+name) + state] = pill(btns, (col, row, 32, 16), 8, 6)

OUT = 'ui9'
os.makedirs(OUT, exist_ok=True)
b64 = {}
for k, v in out.items():
    v.save('%s/%s.png' % (OUT, k))
    buf = io.BytesIO(); v.save(buf, 'PNG', optimize=True)
    b64[k] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    print('%-12s %sx%s  %d байт' % (k, v.size[0], v.size[1], len(buf.getvalue())))
import json
open('%s/slices.json' % OUT,'w').write(json.dumps(b64))
# контактний аркуш, щоб глянути очима
sheet = Image.new('RGBA', (len(out)*90, 90), (45,47,70,255))
for i,(k,v) in enumerate(out.items()):
    z = v.resize((v.size[0]*4, v.size[1]*4), Image.NEAREST)
    sheet.alpha_composite(z, (i*90+10, 10))
sheet.save('%s/_all.png' % OUT)
print('готово: %s/' % OUT)

#!/usr/bin/env python3
"""Вставляє PNG-спрайтшити пета в chapter2_60.html (там вони лежать base64).

Гра ріже обидва аркуші на кадри по горизонталі, розмір кадру бере з PET_KINDS
(поля fw/fh), тож аркуш може бути будь-яким — аби ширина ділилась на к-сть
кадрів і обидва аркуші мали однаковий кадр.

  pet_cat      4 кадри   (0-1 висить на місці, 2-3 летить)
  pet_cat_pop  3 кадри   (говоріння, крутиться по колу 9 к/с)
  pet_cat_mad  4 кадри   (те саме, що pet_cat, але поки кіт б'ється)

Скрипт сам перерахує fw/fh у PET_KINDS під новий арт.

    python3 tools/swap_pet_sprite.py \
        --idle assets/pet/pet_cat.png --talk assets/pet/pet_cat_pop.png \\
        --mad  assets/pet/pet_cat_mad.png
"""
import argparse, base64, re, sys
from PIL import Image

KEYS = {"idle": ("pet_cat", 4), "talk": ("pet_cat_pop", 3),
        "mad": ("pet_cat_mad", 4)}


def frame_size(path, frames):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    if w % frames:
        sys.exit(f"{path}: ширина {w} не ділиться на {frames} кадрів")
    if im.getchannel("A").getextrema()[0] == 255:
        print(f"  ! {path}: жодного прозорого пікселя — фон буде видно")
    return w // frames, h


def sub1(s, pat, repl, what):
    out, n = re.subn(pat, repl, s, count=1)
    if n != 1:
        sys.exit(f"не знайшов {what} у HTML")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default="chapter2_60.html")
    ap.add_argument("--idle", help="аркуш на 4 кадри -> pet_cat")
    ap.add_argument("--talk", help="аркуш на 3 кадри -> pet_cat_pop")
    ap.add_argument("--mad",  help="аркуш на 4 кадри -> pet_cat_mad")
    a = ap.parse_args()
    if not (a.idle or a.talk or a.mad):
        sys.exit("дай хоча б --idle, --talk або --mad")

    html = open(a.html, encoding="utf-8").read()
    sizes = {}
    for key in ("idle", "talk", "mad"):
        path = getattr(a, key)
        if not path:
            continue
        name, frames = KEYS[key]
        sizes[key] = frame_size(path, frames)
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        html = sub1(html, r'(\b%s\s*:\s*")[^"]*(")' % name,
                    lambda m: m.group(1) + b64 + m.group(2), name)
        print(f"  {name} <- {path}  кадр {sizes[key][0]}x{sizes[key][1]} "
              f"x{frames}")

    uniq = set(sizes.values())
    if len(uniq) > 1:
        sys.exit(f"кадри різні: {sorted(uniq)} — гра малює всі аркуші "
                 "пета одним розміром")

    fw, fh = next(iter(sizes.values()))
    html = sub1(html, r'fw:\s*\d+\s*,\s*fh:\s*\d+', f"fw:{fw}, fh:{fh}",
                "fw/fh у PET_KINDS")
    print(f"  PET_KINDS: fw:{fw}, fh:{fh}")

    open(a.html, "w", encoding="utf-8").write(html)
    print(f"готово: {a.html}")


if __name__ == "__main__":
    main()

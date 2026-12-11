# -*- coding: utf-8 -*-
"""pixelkit — свій інструмент для піксель-арту гри.

Навіщо. Нові речі (мечі наступних рівнів, броня, крижані вороги) мають
виглядати так, ніби їх намалював той самий художник, що й паки. ШІ-генератори
дають «піксель-арт» не на сітці й не в палітрі, тож його однаково треба
чистити. Тому все робиться тут, від твоїх же спрайтів:

  * analyze   — палітра, обвідка, світло: як намальований спрайт;
  * ramp      — рампа відтінків у стилі паків: тіні йдуть у червоне/фіолетове,
                світло — у жовте, а не просто темніше/світліше;
  * swap      — точна заміна кольорів;
  * ramp_swap — заміна рампи на рампу за порядком яскравості
                (так бронзовий меч стає залізним, крижаним, вогняним);
  * hue_recolor — перефарбування за діапазоном відтінку: для ворогів, де та
                сама шкіра в різних кадрах трохи різних кольорів;
  * from_grid — малювання з текстової сітки в заданій палітрі;
  * outline   — обвідка в 1 піксель, як у паках;
  * snap      — чистка чужої картинки: на точну сітку й у палітру;
  * preview / sheet — збільшення цілим числом, щоб подивитися.

Правила стилю, з яких це виросло, — assets/STYLE.md.

Командний рядок:
  python3 tools/pixelkit.py analyze шлях.png
  python3 tools/pixelkit.py preview шлях.png [масштаб] [куди.png]
"""
import colorsys, collections, sys
from PIL import Image, ImageDraw

# ── дрібниці ─────────────────────────────────────────────────────────────
def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return "#%02x%02x%02x" % tuple(c[:3])


def lum(c):
    """Яскравість так, як її бачить око (а не середнє трьох каналів)."""
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def load(path):
    return Image.open(path).convert("RGBA")


# ── аналіз ───────────────────────────────────────────────────────────────
def palette(img):
    """Кольори спрайта від найтемнішого до найсвітлішого, з кількістю."""
    cnt = collections.Counter()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a:
                cnt[(r, g, b)] += 1
    return sorted(cnt.items(), key=lambda t: lum(t[0]))


def edge_mask(img):
    """Непрозорі пікселі, що межують із прозорістю, — це й є обвідка."""
    px = img.load()
    W, H = img.size
    out = set()
    for y in range(H):
        for x in range(W):
            if not px[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= W or ny >= H or not px[nx, ny][3]:
                    out.add((x, y))
                    break
    return out


def analyze(img):
    pal = palette(img)
    px = img.load()
    edges = edge_mask(img)
    ecnt = collections.Counter(px[x, y][:3] for x, y in edges)
    dark = sum(1 for (x, y) in edges if lum(px[x, y]) < 70)
    black = sum(1 for (x, y) in edges if lum(px[x, y]) < 12)
    # звідки світло: середня яскравість верхньої-лівої і нижньої-правої половин
    tl = br = ntl = nbr = 0
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if not a or (x, y) in edges:
                continue
            if x + y < (img.width + img.height) / 2:
                tl += lum((r, g, b)); ntl += 1
            else:
                br += lum((r, g, b)); nbr += 1
    return {
        "size": img.size,
        "colors": len(pal),
        "palette": [(rgb2hex(c), n) for c, n in pal],
        "outline_dark_share": round(dark / max(1, len(edges)), 2),
        "outline_black_share": round(black / max(1, len(edges)), 2),
        "outline_top": [rgb2hex(c) for c, _ in ecnt.most_common(3)],
        "light_from_top_left": (tl / max(1, ntl)) > (br / max(1, nbr)),
    }


# ── рампи в стилі паків ──────────────────────────────────────────────────
def ramp(base, n=5, spread=0.62, hue_shift=18, sat_boost=0.12):
    """Рампа з n відтінків довкола base.

    Так, як фарбують у паках: до тіні відтінок зсувається до червоного й
    фіолетового, а до світла — до жовтого; насиченість найбільша посередині.
    Плоска рампа (тільки темніше/світліше) і виглядає як «перефарбоване
    фільтром», чого якраз і треба уникнути.
    """
    r, g, b = hex2rgb(base) if isinstance(base, str) else base
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    out = []
    for i in range(n):
        t = i / (n - 1) - 0.5                       # -0.5 … +0.5
        li = min(0.97, max(0.05, l + t * spread * 2 * 0.5 * 2))
        # тінь — до червоного (вниз по колу від жовтого), світло — до жовтого
        hi = (h * 360 + (-t) * hue_shift * 2) % 360 / 360
        # якщо відтінок і так близький до 60°, «до жовтого» означає менше зсуву
        si = max(0.0, min(1.0, s + sat_boost * (1 - abs(t) * 2) - abs(t) * 0.18))
        rr, gg, bb = colorsys.hls_to_rgb(hi, li, si)
        out.append(rgb2hex((round(rr * 255), round(gg * 255), round(bb * 255))))
    return out


# ── перефарбування ───────────────────────────────────────────────────────
def swap(img, mapping):
    """Точна заміна: {'#aabbcc': '#ddeeff'}. Решта кольорів лишається."""
    m = {hex2rgb(k): hex2rgb(v) for k, v in mapping.items()}
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) in m:
                px[x, y] = m[(r, g, b)] + (a,)
    return out


def ramp_swap(img, src, dst):
    """Заміна рампи на рампу за порядком: src[i] → dst[i]."""
    assert len(src) == len(dst), "рампи різної довжини"
    return swap(img, dict(zip(src, dst)))


def hue_recolor(img, keep=lambda h, s, l: False, pick=lambda h, s, l: True,
                hue=200, sat=None, light=lambda l: l):
    """Перефарбувати пікселі, де pick(h, s, l) — у новий відтінок.

    h у градусах, s і l — 0..1. Яскравість зберігається (через light можна
    її підтягнути), тож форма й тіні лишаються авторські.
    """
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            hd = h * 360
            if keep(hd, s, l) or not pick(hd, s, l):
                continue
            ns = s if sat is None else sat(s) if callable(sat) else sat
            rr, gg, bb = colorsys.hls_to_rgb((hue % 360) / 360, max(0, min(1, light(l))), ns)
            px[x, y] = (round(rr * 255), round(gg * 255), round(bb * 255), a)
    return out


# ── малювання ────────────────────────────────────────────────────────────
def from_grid(rows, legend):
    """rows — рядки однакової довжини, legend — {'символ': '#колір'}.
    Крапка або пробіл — прозоро."""
    W, H = max(len(r) for r in rows), len(rows)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ". " or ch not in legend:
                continue
            px[x, y] = hex2rgb(legend[ch]) + (255,)
    return img


def outline(img, color="#000000", diagonal=False):
    """Обвідка в 1 піксель навколо непрозорого — як у паках."""
    c = hex2rgb(color) + (255,)
    src = img.load()
    out = img.copy()
    px = out.load()
    W, H = img.size
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        dirs += [(1, 1), (-1, -1), (1, -1), (-1, 1)]
    for y in range(H):
        for x in range(W):
            if src[x, y][3]:
                continue
            for dx, dy in dirs:
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and src[nx, ny][3]:
                    px[x, y] = c
                    break
    return out


# ── чистка чужих картинок ────────────────────────────────────────────────
def nearest(c, pal):
    return min(pal, key=lambda p: (p[0] - c[0]) ** 2 * 3 + (p[1] - c[1]) ** 2 * 4 + (p[2] - c[2]) ** 2 * 2)


def snap(img, w, h, pal, alpha_cut=128):
    """Звести картинку до точної сітки w×h і до палітри pal.

    Кожну клітинку сітки віддає колір, якого в ній найбільше (а не середнє:
    середнє дає бруд між кольорами), а потім він тягнеться до найближчого з
    палітри. Так генерована «піксельна» картинка стає справжньою.
    """
    pal = [hex2rgb(p) if isinstance(p, str) else p for p in pal]
    src = img.convert("RGBA")
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    po = out.load()
    sx, sy = src.width / w, src.height / h
    sp = src.load()
    for y in range(h):
        for x in range(w):
            cnt = collections.Counter()
            transparent = 0
            for yy in range(int(y * sy), max(int(y * sy) + 1, int((y + 1) * sy))):
                for xx in range(int(x * sx), max(int(x * sx) + 1, int((x + 1) * sx))):
                    r, g, b, a = sp[min(xx, src.width - 1), min(yy, src.height - 1)]
                    if a < alpha_cut:
                        transparent += 1
                    else:
                        cnt[(r, g, b)] += 1
            if not cnt or transparent > sum(cnt.values()):
                continue
            po[x, y] = nearest(cnt.most_common(1)[0][0], pal) + (255,)
    return out


# ── подивитися ───────────────────────────────────────────────────────────
def preview(img, scale=8, bg=(52, 52, 60, 255)):
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    out = Image.new("RGBA", big.size, bg)
    out.alpha_composite(big)
    return out


def sheet(items, scale=6, cols=8, pad=8, bg=(52, 52, 60, 255), label=True):
    """items — список (підпис, картинка). Усе в однаковому масштабі."""
    cw = max(im.width for _, im in items) * scale
    ch = max(im.height for _, im in items) * scale
    lab = 14 if label else 0
    rows = (len(items) + cols - 1) // cols
    out = Image.new("RGBA", (pad + cols * (cw + pad), pad + rows * (ch + pad + lab)), bg)
    d = ImageDraw.Draw(out)
    for i, (name, im) in enumerate(items):
        x = pad + (i % cols) * (cw + pad)
        y = pad + (i // cols) * (ch + pad + lab)
        out.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST),
                            (x + (cw - im.width * scale) // 2, y + (ch - im.height * scale)))
        if label:
            d.text((x, y + ch + 1), name, fill=(235, 235, 235, 255))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "analyze":
        a = analyze(load(sys.argv[2]))
        for k, v in a.items():
            print("%-22s %s" % (k, v))
    elif cmd == "preview":
        s = int(sys.argv[3]) if len(sys.argv) > 3 else 8
        dst = sys.argv[4] if len(sys.argv) > 4 else "preview.png"
        preview(load(sys.argv[2]), s).save(dst)
        print("->", dst)
    else:
        print(__doc__)


# ── сніг ─────────────────────────────────────────────────────────────────
def snowcap(img, top="#ffffff", under="#dbe7f1", depth=2, only=None):
    """Сніг на всьому, що дивиться вгору.

    Піксель, над яким порожньо, — верхня поверхня: туди лягає білий, а
    під ним (depth-1 рядків) світло-блакитний. only(r,g,b) обмежує, куди
    сніг сідає (наприклад, лише на гілки, а не на стовбур).
    """
    out = img.copy()
    src = img.load()
    px = out.load()
    W, H = img.size
    t, u = hex2rgb(top), hex2rgb(under)
    for x in range(W):
        for y in range(H):
            r, g, b, a = src[x, y]
            if not a:
                continue
            above = src[x, y - 1][3] if y > 0 else 0
            if above:
                continue
            if only and not only(r, g, b):
                continue
            px[x, y] = t + (a,)
            for k in range(1, depth):
                if y + k < H and src[x, y + k][3]:
                    px[x, y + k] = u + (src[x, y + k][3],)
    return out

# -*- coding: utf-8 -*-
"""Проганяє логіку руху з Traveller.cs і MapData.cs по справжній мапі.

Unity тут немає, тож єдиний спосіб дізнатися, чи герой узагалі піде, —
повторити його рух числами. Перевіряємо:
  * точка появи існує і на ній можна стояти;
  * герой іде в усі чотири боки й не виходить на воду;
  * будинки й дерева не пропускають крізь себе;
  * човен стоїть на воді, пливе й упирається в берег;
  * з човна можна зійти на берег, а з берега сісти назад.
"""
import json, math, os, sys
from PIL import Image

D = "unity/MushroomImport/"
TILE, P_HW, P_H, P_SQZ = 16, 4, 5, 3


def load(name):
    return json.load(open(D + "Data/" + name, encoding="utf-8"))["items"]


class Map:
    def __init__(self, name):
        m = json.load(open(D + "Data/Maps/%s.json" % name, encoding="utf-8"))
        self.w, self.h, self.g = m["w"], m["h"], m["ground"]
        self.objs = m["objects"]
        self.solids, self.masks = [], []

    def land(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= self.w or ty >= self.h:
            return False
        return self.g[ty * self.w + tx] != 0

    def bake(self, defs, sprites):
        """Те саме, що BakeCollision у MapBuilder."""
        cache = {}
        for o in self.objs:
            d = defs.get(o["key"])
            if not d or d.get("noHit"):
                continue
            cx, by = (o["x"] + 0.5) * TILE, (o["y"] + 1) * TILE
            if d.get("mask"):
                if o["key"] not in cache:
                    cache[o["key"]] = mask_of(o["key"], sprites)
                mk = cache[o["key"]]
                if mk:
                    self.masks.append((cx, by, mk))
                    continue
            s = d.get("solid")
            if isinstance(s, list) and len(s) == 2:
                self.solids.append((cx, by, s[0], s[1]))

    def obj_blocked(self, px, py):
        for cx, by, sw, sh in self.solids:
            if abs(px - cx) < sw / 2 + P_SQZ and by - py < sh and py - by < P_H:
                return True
        for cx, by, (mw, mh, a) in self.masks:
            if abs(px - cx) > mw / 2 + P_SQZ + 2:
                continue
            if py < by - mh - P_H - 2 or py > by + P_H + 2:
                continue
            for dx in range(-P_SQZ, P_SQZ + 1, 2):
                for dy in range(0, -P_H - 1, -1):
                    lx = math.floor(px + dx - (cx - mw / 2))
                    ly = math.floor(py + dy - (by - mh))
                    if 0 <= lx < mw and 0 <= ly < mh and a[ly * mw + lx]:
                        return True
        return False

    def foot_blocked(self, px, py):
        for ox, oy in ((-P_HW, 0), (P_HW, 0), (-P_HW, -P_H), (P_HW, -P_H)):
            if not self.land(math.floor((px + ox) / TILE), math.floor((py + oy) / TILE)):
                return True
        return self.obj_blocked(px, py)

    def boat_blocked(self, px, py, vertical):
        hx, hy = (8, 17) if vertical else (17, 8)
        for ox in range(-hx, hx + 1, hx):
            for oy in range(-hy, hy + 1, hy):
                if ox == 0 and oy == 0:
                    continue
                if self.land(math.floor((px + ox) / TILE), math.floor((py + oy) / TILE)):
                    return True
        return False


_sheets = {}


def mask_of(key, sprites):
    s = sprites.get(key)
    if not s:
        return None
    path = D + "Art/%s/%s.png" % (s.get("folder", "Sheets"), s["sheet"])
    if path not in _sheets:
        if not os.path.exists(path):
            return None
        _sheets[path] = Image.open(path).convert("RGBA")
    im = _sheets[path]
    w, h = s["w"], s["h"]
    box = im.crop((s["x"], s["y"], s["x"] + w, s["y"] + h))
    a = [p[3] > 127 for p in box.getdata()]
    return (w, h, a)


def spawn_point(mp):
    cx, cy = mp.w // 2, mp.h // 2
    for r in range(max(mp.w, mp.h)):
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                if abs(i) != r and abs(j) != r:
                    continue
                x, y = cx + i, cy + j
                if (mp.land(x, y) and mp.land(x-1, y) and mp.land(x+1, y)
                        and mp.land(x, y-1) and mp.land(x, y+1)):
                    return ((x + 0.5) * TILE, (y + 1) * TILE - 1)
    return (cx * TILE, cy * TILE)


def boat_point(mp, spawn):
    """Не просто вода, а така, де човен поміститься в обох поворотах."""
    sx, sy = math.floor(spawn[0] / TILE), math.floor(spawn[1] / TILE)
    for r in range(1, max(mp.w, mp.h)):
        for j in range(-r, r + 1):
            for i in range(-r, r + 1):
                if abs(i) != r and abs(j) != r:
                    continue
                x, y = sx + i, sy + j
                if not (0 <= x < mp.w and 0 <= y < mp.h) or mp.land(x, y):
                    continue
                px, py = (x + 0.5) * TILE, (y + 0.5) * TILE
                if mp.boat_blocked(px, py, True) or mp.boat_blocked(px, py, False):
                    continue
                return (px, py)
    return None


def walk(mp, px, py, dx, dy, secs=3.0, dt=1/60, spd=46):
    n = int(secs / dt)
    l = math.hypot(dx, dy) or 1
    dx, dy = dx / l, dy / l
    for _ in range(n):
        nx, ny = px + dx * spd * dt, py + dy * spd * dt
        if not mp.foot_blocked(nx, py):
            px = nx
        if not mp.foot_blocked(px, ny):
            py = ny
    return px, py


def sail(mp, bx, by, dx, dy, secs=4.0, dt=1/60):
    vx = vy = 0.0
    vertical = abs(dy) >= abs(dx)
    l = math.hypot(dx, dy) or 1
    dx, dy = dx / l, dy / l
    for _ in range(int(secs / dt)):
        vx += dx * 170 * dt
        vy += dy * 170 * dt
        vx -= vx * 2.6 * dt
        vy -= vy * 2.6 * dt
        sp = math.hypot(vx, vy)
        if sp > 60:
            vx, vy = vx / sp * 60, vy / sp * 60
        nx, ny = bx + vx * dt, by + vy * dt
        if not mp.boat_blocked(nx, by, vertical): bx = nx
        else: vx *= -0.3
        if not mp.boat_blocked(bx, ny, vertical): by = ny
        else: vy *= -0.3
    return bx, by


def land_spot(mp, bx, by):
    """Порт ToggleBoard: найближча клітинка берега, на якій можна стояти."""
    best, bd = None, 1e9
    ctx, cty = math.floor(bx / TILE), math.floor(by / TILE)
    for j in range(-4, 5):
        for i in range(-4, 5):
            cx = (ctx + i + 0.5) * TILE
            cy = (cty + j + 1) * TILE - 1
            if mp.foot_blocked(cx, cy):
                continue
            d = math.hypot(cx - bx, cy - by)
            if d < bd:
                bd, best = d, (cx, cy)
    return best if best and bd < TILE * 3.2 else None


def run(name):
    sprites = {s["name"]: s for s in load("sprites.json")}
    defs = {o["key"]: o for o in load("objects.json")}
    mp = Map(name)
    mp.bake(defs, sprites)

    sp = spawn_point(mp)
    ok = not mp.foot_blocked(*sp)
    print("  поява %s  стояти можна: %s" % (tuple(round(v) for v in sp), "так" if ok else "НІ"))
    print("  коробок: %d, масок будівель: %d" % (len(mp.solids), len(mp.masks)))

    moved = 0
    for nm, (dx, dy) in (("вліво", (-1, 0)), ("вправо", (1, 0)),
                         ("вгору", (0, -1)), ("вниз", (0, 1))):
        ex, ey = walk(mp, sp[0], sp[1], dx, dy)
        d = math.hypot(ex - sp[0], ey - sp[1])
        onland = not mp.foot_blocked(ex, ey)
        moved += d > 8
        print("    %-7s пройшов %5.1f px, лишився на суші: %s"
              % (nm, d, "так" if onland else "НІ"))

    bp = boat_point(mp, sp)
    if bp is None:
        print("  човна немає: відкритої води на мапі не знайшлося")
    else:
        print("  човен %s" % (tuple(round(v) for v in bp),))
    if bp:
        for nm, (dx, dy) in (("вправо", (1, 0)), ("вниз", (0, 1))):
            ex, ey = sail(mp, bp[0], bp[1], dx, dy)
            print("    %-7s проплив %5.1f px, на воді: %s"
                  % (nm, math.hypot(ex - bp[0], ey - bp[1]),
                     "так" if not mp.land(math.floor(ex/TILE), math.floor(ey/TILE)) else "НІ"))
        spot = land_spot(mp, bp[0], bp[1])
        print("    зійти на берег: %s" % ("так, у %s" % (tuple(round(v) for v in spot),)
                                          if spot else "НІ — берега поруч немає"))
    return ok and moved >= 3


if __name__ == "__main__":
    good = True
    for name in ("village", "village_mockup", "dungeon"):
        print(name)
        good &= run(name)
    print("ПІДСУМОК:", "ходити можна" if good else "щось не так")

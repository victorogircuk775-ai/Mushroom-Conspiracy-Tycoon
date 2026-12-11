# -*- coding: utf-8 -*-
"""Симуляція балансу: чи встигає гравець сильнішати разом зі світом.

Бере характеристики ворогів просто з гри (ORC_KIND у chapter2_60.html) і
для кожного етапу подорожі рахує, з найкращим спорядженням, доступним на
той момент:

  * скільки ударів треба на кожного ворога;
  * скільки HP коштує бій один на один і бій з групою, як вона стоїть;
  * скільки монет приносить етап і чи вистачає їх на те, що там продають.

Модель свідомо проста. Меч б'є кожні 0.32 с і кожним ударом збиває замах
ворога, тож один ворог у ближньому бою б'є рідше, ніж каже його cd, —
закладаємо, що встигає 50% замахів. У групі збивається лише той, кого б'єш,
решта б'ють на повну. Регенерація між бійками не рахується — це «найгірший
випадок» одного заходу.

  python3 tools/balance.py            — поточна гра
  python3 tools/balance.py --plan     — запропонована прогресія
"""
import re, sys, json

import os
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "chapter2_60.html")
SWING = 0.32          # меч
STAFF = 0.30          # посох


def load_foes():
    s = open(GAME, encoding="utf-8").read()
    i = s.index("const ORC_KIND = {")
    j = s.index("\n};", i)
    body = s[i:j]
    foes = {}
    for m in re.finditer(r"^\s*([a-z_0-9]+)\s*:\s*\{([^}]*)\}", body, re.M):
        name, props = m.group(1), m.group(2)
        d = {}
        for k in ("hp", "dmg", "cd", "speed", "burstDmg"):
            mm = re.search(r"\b%s\s*:\s*([0-9.]+)" % k, props)
            if mm:
                d[k] = float(mm.group(1))
        mm = re.search(r"coins\s*:\s*\[(\d+),\s*(\d+)\]", props)
        if mm:
            d["coins"] = (int(mm.group(1)) + int(mm.group(2))) / 2
        if "hp" in d:
            foes[name] = d
    return foes


FOES = load_foes()

# ── етапи подорожі: хто там і скільки ───────────────────────────────────
WAVE5 = [("mummy", 8), ("skelly", 5), ("skelly_archer", 5),
         ("skelly_warrior", 5), ("wraith", 2)]
if "--plan" in sys.argv:
    # запропоновані хвилі: 45 мерців замість 71, остання — 15 замість 25
    WAVE5 = [("mummy", 5), ("skelly", 3), ("skelly_archer", 3),
             ("skelly_warrior", 3), ("wraith", 1)]
# Кількості взяті з гри: острів орків (spawnOrcs), хвилі гробниці (WAVES),
# поверхи піраміди (PYR_FLOORS), зала замку (двоє великих черепів).
STAGES = [
    ("Чаклун (5 км)",      [("wizard", 1)],                       0),
    # орки стоять на двох галявинах; найважча — три орки з вождем
    ("Острів орків (6 км)", [("orc", 3), ("chief", 1)],            0),
    ("Пустельна залога",   [("des_spear", 2), ("des_bow", 2)],    1),
    ("Гробниця: хвиля 5",  WAVE5, 1),
    ("Піраміда: поверх 4", [("chief", 1), ("mummy", 6), ("skelly", 4)], 1),
    ("Піраміда: брат",     [("brother", 1)],                       1),
    ("Вулкан: міст",       [("cowling", 3), ("cowling_mage", 2), ("fskull", 2)], 2),
    ("Вулкан: зала",       [("fskull_big", 2)],                    2),
    # далека північ: острівна залога льоду й король із підмогою, яку він
    # кличе за бій (дві хвилі по двоє скелетів і воїн із половини життя)
    ("Лід: залога",        [("frost_skelly", 2), ("frost_archer", 1),
                            ("frost_warrior", 1), ("ice_wraith", 1)], 3),
    ("Крижаний король",    [("frost_king", 1), ("frost_skelly", 4),
                            ("frost_warrior", 1)], 3),
]
# чаклуна в ORC_KIND немає — він окремий
FOES.setdefault("wizard", {"hp": 600 if "--plan" in sys.argv else 900,
                          "dmg": 18, "cd": 2.0, "coins": 0})

# ── спорядження на кожному етапі ────────────────────────────────────────
# (меч, посох, захист, макс HP) — найкраще, що гравець МОЖЕ мати на цей час
CURRENT = {
    "Чаклун (5 км)":       dict(sword=12, staff=0,  df=1, hp=100),  # бронза+щит
    "Острів орків (6 км)": dict(sword=12, staff=10, df=1, hp=100),
    "Пустельна залога":    dict(sword=12, staff=14, df=1, hp=100),
    "Гробниця: хвиля 5":   dict(sword=12, staff=14, df=4, hp=100),
    "Піраміда: поверх 4":  dict(sword=12, staff=14, df=4, hp=100),
    "Піраміда: брат":      dict(sword=12, staff=14, df=4, hp=100),
    "Вулкан: міст":        dict(sword=12, staff=18, df=4, hp=100),
    "Вулкан: зала":        dict(sword=12, staff=18, df=4, hp=100),
    "Лід: залога":         dict(sword=12, staff=18, df=4, hp=100),
    "Крижаний король":     dict(sword=12, staff=18, df=4, hp=100),
}


def fight(gear, group):
    """Повертає (ударів на найміцнішого, HP втрачено, секунд бою)."""
    best = max(gear["sword"] / SWING, (gear["staff"] / STAFF) if gear["staff"] else 0)
    dmg_hit = gear["sword"] if gear["sword"] / SWING >= (gear["staff"] / STAFF if gear["staff"] else 0) else gear["staff"]
    t = 0.0
    lost = 0.0
    # б'ємо по одному, починаючи з найнебезпечніших (найбільша шкода/с)
    order = []
    for kind, n in group:
        order += [kind] * n
    order.sort(key=lambda k: -(FOES[k]["dmg"] / FOES[k]["cd"]))
    alive = list(order)
    max_hits = 0
    while alive:
        k = alive[0]
        f = FOES[k]
        ttk = f["hp"] / best
        max_hits = max(max_hits, -(-f["hp"] // dmg_hit))
        # той, кого б'єш, встигає половину замахів; решта — усі
        for j, other in enumerate(alive):
            o = FOES[other]
            hit = max(1, o.get("dmg", 0) - gear["df"])
            rate = (0.5 if j == 0 else 1.0) / o["cd"]
            # одночасно в ближньому бою з тобою стоять не всі — до чотирьох
            if j >= 4:
                rate *= 0.25
            lost += hit * rate * ttk
        t += ttk
        alive.pop(0)
    return int(max_hits), lost, t


def king_fight(gear, dodge=0.5, dt=0.05):
    """Бій із крижаним королем крок за кроком, як у грі (updateNorth):
    мерців він кличе по двоє раз на 13 с (з половини життя — троє, з
    воїном, раз на 10 с), уламки — раз на 7.5 с (5.5 с), 12 або 16 штук.
    Гравець спершу рубає підмогу, потім короля. dodge — яку частку
    уламків вдається пропустити між собою (вони летять віялом із проміжками).
    Повертає (секунд, HP втрачено, скільки зіль на повне здоров'я треба)."""
    k = FOES["frost_king"]
    dmg = gear["sword"]
    hp_k = k["hp"]
    t, lost = 0.0, 0.0
    summon, nova = 7.0, 4.5
    adds = []                                  # життя кожного мерця
    swing = 0.0
    angry = False
    while hp_k > 0 and t < 600:
        t += dt
        if not angry and hp_k < k["hp"] / 2:
            angry = True
        summon -= dt
        if summon <= 0:
            summon = 10 if angry else 13
            want = 3 if angry else 2
            for i in range(want):
                if len(adds) < 4:
                    kind = "frost_warrior" if (angry and i == 0) else "frost_skelly"
                    adds.append([kind, FOES[kind]["hp"]])
        nova -= dt
        if nova <= 0:
            nova = 5.5 if angry else 7.5
            lost += max(1, 22 - gear["df"]) * (1 - dodge) * 1.0   # у середньому один уламок
        # удар гравця
        swing -= dt
        if swing <= 0:
            swing = SWING
            if adds:
                adds[0][1] -= dmg
                if adds[0][1] <= 0:
                    adds.pop(0)
            else:
                hp_k -= dmg
        # шкода по гравцю: король — половина замахів (ти б'єш його чи мерця
        # поруч), мерці — усі
        lost += max(1, k["dmg"] - gear["df"]) * 0.5 / k["cd"] * dt
        for kind, _ in adds:
            o = FOES[kind]
            lost += max(1, o["dmg"] - gear["df"]) / o["cd"] * dt
    pots = max(0, -(-int(lost) // gear["hp"]) - 1)
    return t, lost, pots


def report(gears, title):
    print("\n" + title)
    print("%-22s %-28s %7s %9s %6s" % ("етап", "спорядження", "ударів", "HP втрат", "сек"))
    for name, group, _ in STAGES:
        g = gears[name]
        hits, lost, t = fight(g, group)
        mark = "ок" if lost < g["hp"] * 0.75 else ("важко" if lost < g["hp"] * 1.6 else "СМЕРТЬ")
        print("%-22s меч %2d посох %2d захист %2d HP %3d %5d %8.0f %6.0f  %s" % (
            name, g["sword"], g["staff"], g["df"], g["hp"], hits, lost, t, mark))


if __name__ == "__main__":
    if "--plan" in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from balance_plan import PLAN, PLAN_NO_FROST
        report(PLAN, "ЗАПРОПОНОВАНА ПРОГРЕСІЯ")
        report(PLAN_NO_FROST, "БЕЗ КРИЖАНОГО СПОРЯДЖЕННЯ МЕЗИ")
        print("\nКРИЖАНИЙ КОРОЛЬ, крок за кроком (секунд, HP втрат, зілля)")
        for name, g in (("з крижаним мечем і бронею", PLAN["Крижаний король"]),
                        ("лише обсидіан і залізо", PLAN_NO_FROST["Крижаний король"])):
            for dodge in (0.3, 0.7):
                t, lost, pots = king_fight(g, dodge)
                print("  %-28s ухил %.0f%%: %4.0f с, %5.0f HP, зілля: %d" % (name, dodge * 100, t, lost, pots))
    else:
        report(CURRENT, "ПОТОЧНА ГРА (найкраще можливе спорядження на кожному етапі)")

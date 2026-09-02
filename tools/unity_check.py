# Проганяє ту саму логіку, що MapBuilder.cs, і перевіряє, що всі спрайти,
# які він шукатиме, справді існують. Запасний варіант для верху стіни
# (де в наборі немає низу — кладемо суцільний C) тут теж врахований.
import json, collections
D = "unity/MushroomImport/Data/"
sprites = {s["name"] for s in json.load(open(D + "sprites.json"))["items"]}
paths = {p["index"]: p for p in json.load(open(D + "paths.json"))["items"]}
walls = {w["index"]: w for w in json.load(open(D + "walls.json"))["items"]}
lands = {g["index"]: g for g in json.load(open(D + "ground.json"))["items"]}

BY = [None,"TL","TR","T","BL","L","C","IN_NW","BR","C","R","IN_NE","B","IN_SW","IN_SE","C"]

def ground_key(g, x, y):
    n,s,w,e = not g(x,y-1), not g(x,y+1), not g(x-1,y), not g(x+1,y)
    if n and s: return "T"
    if w and e: return "L"
    if n and w: return "TL"
    if n and e: return "TR"
    if s and w: return "BL"
    if s and e: return "BR"
    if n: return "T"
    if s: return "B"
    if w: return "L"
    if e: return "R"
    nw,ne,sw,se = not g(x-1,y-1), not g(x+1,y-1), not g(x-1,y+1), not g(x+1,y+1)
    if se: return "IN_SE"
    if sw: return "IN_SW"
    if ne: return "IN_NE"
    if nw: return "IN_NW"
    return "C"

bad = 0
for name in ("village", "dungeon", "village_mockup"):
    m = json.load(open(D + "Maps/%s.json" % name))
    W, H = m["w"], m["h"]
    def cell(a, x, y):
        if not a or len(a) != W*H or x < 0 or y < 0 or x >= W or y >= H: return 0
        return a[y*W + x]
    G  = lambda x,y: cell(m["ground"], x, y)
    L  = lambda x,y: G(x,y) != 0
    P  = lambda x,y: cell(m["path"], x, y)
    WA = lambda x,y: cell(m.get("wall"), x, y)
    want, miss, stats = set(), collections.Counter(), collections.Counter()

    def need(n, tag, fallback=None):
        stats[tag] += 1
        if n in sprites: want.add(n); return
        if fallback and fallback in sprites: want.add(fallback); return
        miss[n] += 1

    for y in range(H):
        for x in range(W):
            k = G(x, y)
            if k and k in lands:
                need("%s_%s" % (lands[k]["sheet"], ground_key(L, x, y)), "земля")
            elif not k:
                sh = "water"
                for j in (-1,0,1):
                    for i in (-1,0,1):
                        g2 = lands.get(G(x+i, y+j))
                        if g2 and g2["water"] != "water": sh = g2["water"]
                need("%s_%d" % (sh, ((x*7 + y*13) & 3) * 4), "вода")
            p = P(x, y)
            if p and p in paths and paths[p]["solid"]:
                need("path%d_C" % p, "підлога")
            k = WA(x, y)
            if k and k in walls and WA(x, y+1) != k:
                for i in range(3): need("wall%d_f%d" % (k, i), "лице стін")

    for y in range(H+1):
        for x in range(W+1):
            cs = [P(x-1,y-1), P(x,y-1), P(x-1,y), P(x,y)]
            for mat in sorted({v for v in cs if v}):
                if mat not in paths or paths[mat]["solid"]: continue
                mask = (8 if cs[0]==mat else 0)|(4 if cs[1]==mat else 0)| \
                       (2 if cs[2]==mat else 0)|(1 if cs[3]==mat else 0)
                if BY[mask]: need("path%d_%s" % (mat, BY[mask]), "стежка")
            cs = [WA(x-1,y-1), WA(x,y-1), WA(x-1,y), WA(x,y)]
            for kind in sorted({v for v in cs if v}):
                if kind not in walls: continue
                mask = (8 if cs[0]==kind else 0)|(4 if cs[1]==kind else 0)| \
                       (2 if cs[2]==kind else 0)|(1 if cs[3]==kind else 0)
                if BY[mask]:
                    need("wall%d_%s" % (kind, BY[mask]), "верх стін",
                         "wall%d_C" % kind)

    objmiss = [o["key"] for o in m["objects"] if o["key"] not in sprites]
    bad += len(miss) + len(objmiss)
    print("%-15s %s" % (name, dict(stats)))
    print("   різних спрайтів %d, немає: %s | речей %d, без спрайта: %s"
          % (len(want), dict(miss) or "жодного", len(m["objects"]),
             objmiss[:4] if objmiss else "жодної"))
print("ПІДСУМОК:", "усе на місці" if bad == 0 else "дірок: %d" % bad)

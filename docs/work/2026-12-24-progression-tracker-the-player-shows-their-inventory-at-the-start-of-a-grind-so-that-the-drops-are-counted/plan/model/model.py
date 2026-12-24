"""Made-up grinds whose truth is known, against the rule of rule.py. Run: `python model.py 400 -` for 400 grinds a scene; in place of `-`,
the letters of the parts of the rule to leave out (J: joining two parts, E: names that are new, G: what a hand covers, N: names that are lost,
V: stacks new to one part of a larger tab); after that, words that choose scenes."""
import random, sys, os
from collections import Counter, defaultdict
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from rule import Bag
FULL = 100  # the most in one stack, an assumption
class World:
    """One tab of `size` places. Times in seconds; Start is at 0. Everything the rule sees goes through `picture` and `messages`."""
    def __init__(s, seed, **o):
        s.r, s.o = random.Random(seed), {**dict(use=False, size=30, rate=.12, miss=.3, late=1.3, twice=0, step=.5, moves=0, hand=0, cover=0, blank=0, learn=0, noise=0,
            misread=0, shop=0, pause=0, gone=0, always=False, looks=.01, start=1.0, end=1.0, before_shop=1.0, equip=False, eager=False), **o}
        r, s.t, s.bag = s.r, 0.0, [None] * s.o["size"]
        s.kinds = ["a", "b", "c", "n"]      # n is new to the bag
        s.blank = {f"u{i}" for i in range(s.o["blank"])}; s.learn = {}
        spots = r.sample(range(s.o["size"]), s.o["size"] - 6)
        for x in "abc":
            for _ in range(r.choice([1, 1, 2])): s.bag[spots.pop()] = [x, 1 if s.o["equip"] else r.randint(5, 99)]
        for u in sorted(s.blank): s.bag[spots.pop()] = [u, 1 if s.o["equip"] else r.randint(1, 90)]
        for i in range(8): s.bag[spots.pop()] = [f"z{i}", 1 if s.o["equip"] else r.randint(1, 90)]
        for u in sorted(s.blank)[:s.o["learn"]]: s.learn[u] = r.uniform(20, 550)
        s.gained, s.used, s.told, s.running = Counter(), Counter(), [], True
    def put(s, x):
        for p in s.bag:
            if p and p[0] == x and p[1] < (1 if s.o["equip"] else FULL): p[1] += 1; return True
        for i, p in enumerate(s.bag):
            if p is None: s.bag[i] = [x, 1]; return True
        return False
    def take(s, x):
        for i, p in enumerate(s.bag):
            if p and p[0] == x:
                p[1] -= 1
                if not p[1]: s.bag[i] = None
                return True
        return False
    def hunt(s, dt):
        r, o = s.r, s.o
        for x in s.kinds + sorted(s.blank)[:4]:
            if r.random() < o["rate"] * dt * (.3 if x == "n" else 1) and s.put(x):
                if s.running: s.gained[x] += 1
                if r.random() >= o["miss"]:
                    when = s.t + (r.random() ** 3) * o["late"]; s.told.append((when, x))
                    if r.random() < o["twice"]: s.told.append((when + r.uniform(.3, 2), x))
            if o["use"] and r.random() < o["rate"] * dt * 1.5 and s.take(x) and s.running: s.used[x] += 1
            if o["gone"] and r.random() < o["gone"] * dt and x in s.kinds:
                for i, p in enumerate(s.bag):
                    if p and p[0] == x: s.bag[i] = None; break
    def name(s, x):
        if x in s.blank and s.t < s.learn.get(x, 1e9) or s.r.random() < s.o["noise"]: return None
        return x
    def rows(s, part):
        if part == "whole": return list(range(30))
        return list(range(30)) if part == "top" else list(range(s.o["size"] - 30, s.o["size"]))
def run(args):
    seed, o, off = args
    w = World(seed, **o); r, o = w.r, w.o; bag = Bag(not o["use"], off)
    size, parts = o["size"], ["whole"] if o["size"] == 30 else ["top", "end"]
    # the timetable: when the tab is open, and at which part
    show = []        # (from, to, part)
    def tour(t):
        for p in parts if r.random() < .5 else parts[::-1]:
            n = r.uniform(1.2, 3.5); show.append((t, t + n, p)); t += n + .3
        return t
    end, shops, pauses = 600.0, [], []
    begin = 0
    if r.random() < o["start"]: begin = tour(r.uniform(2, 12))
    if o["eager"]: begin = 0      # otherwise nobody hunts before the bag was shown
    for _ in range(o["shop"]):
        t = r.uniform(80, 520)
        if r.random() < o["before_shop"]: t = tour(t) + r.uniform(.3, 6)
        shops.append((t, t + 12)); tour(t + 13) if r.random() < o["before_shop"] else None
    for _ in range(o["pause"]):
        t = r.uniform(80, 520)
        if r.random() < o["before_shop"]: t = tour(t) + r.uniform(.3, 6)
        pauses.append((t, t + 20)); tour(t + 21) if r.random() < o["before_shop"] else None
    t = 30.0
    while t < 570 and not o["always"]:
        t += r.expovariate(o["looks"]) if o["looks"] else 1e9; n = r.choice([1.5, 4, 15, 60])
        if t < 570: show.append((t, min(t + n, 590), r.choice(parts)))
        t += n
    if o["always"]: show.append((3, 600, parts[0]))
    if r.random() < o["end"]: end_show = tour(601)
    show.sort(); hand = None; cover = None; next_picture = 0; ended = False; highs = Counter(); looks = 0; was = "run"
    dt = .1
    while w.t < 615:
        w.t = round(w.t + dt, 2); t = w.t
        if t <= end:
            shop, pause = any(a <= t < b for a, b in shops), any(a <= t < b for a, b in pauses)
            now = "shop" if shop else "pause" if pause else "run"
            if now != was:
                if now == "shop":
                    w.sell = r.sample("abc", 1)
                    for x in w.sell: w.bag = [None if p and p[0] == x else p for p in w.bag]
                    if o["use"]: 
                        for _ in range(60): w.put("b")
                was = now
            w.running = now != "pause"
            if now != "shop" and t >= begin: w.hunt(dt)
        opened = [p for a, b, p in show if a <= t < b]; opened = opened[-1] if opened and was != "shop" else None
        if opened and o["moves"] and r.random() < o["moves"] * dt:       # a stack is moved, split or put onto another, with the hand over both
            rows = w.rows(opened); i, j = r.sample(rows, 2); a, b = w.bag[i], w.bag[j]
            if a:
                if b is None and a[1] > 5 and r.random() < .3: k = r.randint(1, a[1] - 1); w.bag[i], w.bag[j] = [a[0], a[1] - k], [a[0], k]
                elif b and a[0] == b[0] and not o["equip"]: k = min(a[1], FULL - b[1]); b[1] += k; a[1] -= k; w.bag[i] = a if a[1] else None
                else: w.bag[i], w.bag[j] = b, a
                hand = (t + r.uniform(.3, 6), {j})
        if o["hand"] and hand is None and r.random() < o["hand"] * dt: hand = (t + r.uniform(1, 40), set(r.sample(range(size), 2)))
        if hand and t > hand[0]: hand = None
        if o["cover"] and cover is None and r.random() < o["cover"] * dt: cover = (t + r.uniform(.5, 5), set(r.sample(range(size), 8)), r.random() < .5)
        if cover and t > cover[0]: cover = None
        if t < next_picture: continue
        next_picture = t + o["step"]
        events = [q for q in w.told if q[0] <= t]; w.told = [q for q in w.told if q[0] > t]
        first = r.random() < .5
        def tell():
            for _, x in events:
                if t <= end + 2 and (was != "pause"): bag.told(t, x, 1)
        if first: tell()
        if was != "run" and t <= end: bag.forget()
        elif opened is None: bag.closed()
        else:
            cells = []
            for i in w.rows(opened):
                p = w.bag[i]
                if hand and i in hand[1] or cover and i in cover[1]: cells.append(None)
                elif p is None: cells.append("")
                elif (x := w.name(p[0])) is None: cells.append("?")
                else: cells.append((x, r.randint(1, 99) if o["misread"] and r.random() < o["misread"] else p[1]))
            bag.look(t, None if cover and cover[2] else opened, cells); looks += 1
        if not first: tell()
        for x in w.kinds:
            highs[x] = max(highs[x], bag.count(x)[0] - w.gained[x])
    out = []
    for x in w.kinds + sorted(w.learn):
        g, u = bag.count(x); out.append((x, g, u, bag.checked(x), w.gained[x], w.used[x], bag.total[x], highs[x]))
    return seed, out
def score(o, n=400, off=(), pool=None):
    c = Counter(); worst = []
    for seed, rows in pool.imap_unordered(run, [(s, o, off) for s in range(5000, 5000 + n)], 20):
        for x, g, u, ok, G, U, M, high in rows:
            c["rows"] += 1; c["right" if g == G else "high" if g > G else "low"] += 1; c["shown"] += g; c["true"] += G; c["messages"] += M
            c["marked"] += ok; c["marked right"] += ok and g == G; c["marked high"] += ok and g > G; c["used high"] += u > U; c["used"] += u; c["true used"] += U; c["over by"] = max(c["over by"], g - G); c["ever high"] += high > 0; c["ever high by over 3"] += high > 3; c["ever most"] = max(c["ever most"], high)
            c["messages right"] += M == G
            if g > G or ok and g != G: worst.append((seed, x, g, G, M, ok, u, U))
    return c, sorted(worst)
def line(name, c):
    n = c["rows"]; p = lambda k, of=n: f"{100 * c[k] / max(1, of):5.1f}%"
    return f"{name:44} right {p('right')} high {p('high')} (most {c['over by']:2}) low {p('low')} | {100 * c['shown'] / c['true']:5.1f}% of the truth, messages {100 * c['messages'] / c['true']:5.1f}% (right {p('messages right')}) | marked {p('marked')}, right {p('marked right', c['marked'])} | used {100 * c['used'] / max(1, c['true used']):4.0f}% high {p('used high')} | ever high {p('ever high')}, by over 3 {p('ever high by over 3')} (most {c['ever most']})"
BASE = {}
SCENES = {
 "plain, 30 places": {}, "40 places": dict(size=40), "equipment": dict(equip=True, rate=.02),
 "moves": dict(moves=.1), "40, moves": dict(size=40, moves=.1), "hand and covers": dict(hand=.03, cover=.05), "40, hand, covers, moves": dict(size=40, hand=.03, cover=.05, moves=.1),
 "5 blank, 3 learned": dict(blank=5, learn=3), "blank, learned, moves": dict(blank=5, learn=3, moves=.1), "names come and go (3%)": dict(noise=.03, blank=3), "names come and go, 40": dict(noise=.03, blank=3, size=40),
 "counts misread (0.2%)": dict(misread=.002), "messages twice (3%)": dict(twice=.03), "party: 60% missed": dict(miss=.6), "one picture a second": dict(step=1.0), "four a second": dict(step=.25),
 "a shop": dict(shop=1), "2 shops, bag not shown there": dict(shop=2, before_shop=0), "a pause": dict(pause=1), "a pause, bag not shown there": dict(pause=1, before_shop=0), "2 shops": dict(shop=2), "open all the time": dict(always=True), "open, moves, hand": dict(always=True, moves=.03, hand=.03),
 "hunting while it is shown": dict(eager=True), "never shown at Start": dict(start=0), "handed in or thrown away": dict(gone=.002),
 "everything": dict(moves=.05, hand=.02, cover=.03, blank=4, learn=2, noise=.005, twice=.01, shop=1, pause=1), "everything, 40": dict(size=40, moves=.05, hand=.02, cover=.03, blank=4, learn=2, noise=.005, twice=.01, shop=1, pause=1)}
if __name__ == "__main__":
    n = int(sys.argv[1]); off = sys.argv[2].strip("-"); want = sys.argv[3:]
    with Pool(4) as pool:
        for use in (False, True):
            print("==", "use tab" if use else "only collected")
            for name, o in SCENES.items():
                if use and "equip" in o or want and not any(w in name for w in want): continue
                c, worst = score({**o, "use": use}, n, off, pool); print(line(name, c))
                if want: print(worst[:8])

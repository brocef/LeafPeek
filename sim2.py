"""The reviewer's own play: a tab of 30 or 40 places, a player who opens it now and then and does things on purpose, one feature at a time."""
import random, sys
W = str(__import__("pathlib").Path(__file__).resolve().parent)  # the top folder of the worktree that it lies in
sys.path[:0] = [W]; sys.dont_write_bytecode = True
from collections import Counter
from leafpeek.plugins.progression_tracker.bag import *
FULL, KINDS = 100, "abcd"

def play(seed, size=40, tab="etc", every=.5, late=1.0, missed=.3, bundle=False, do=(), jump=0.0, blind=False, length=420, acts=99, log=None):
    r = random.Random(seed); bag = Bag(tab); eq = tab == "equip"
    pl = [None] * size; spots = r.sample(range(size), size - 8)
    for k in KINDS[:3]:
        for _ in range(r.choice((1, 2, 2))): pl[spots.pop()] = [k, 1 if eq else r.randint(3, 95)]
    for i in range(10): pl[spots.pop()] = [f"x{i}", 1 if eq else r.randint(1, 99)]
    nameless = {id(p) for p in pl if p and p[0] in KINDS and r.random() < .3} if blind else set()
    truth, used, msgs, ground = Counter(), Counter(), [], []
    # visits: (start, end); each scrolls between both ends
    rows = (size - 30) // 5
    visits, t = [(3, 9)], 25
    while t < length - 40:
        d = r.choice((5, 10, 25)); visits.append((t, t + d)); t += d + r.uniform(10, 60)
    visits += [(length + 2, length + 14)]
    first, scroll_at, row = 9, 0, r.choice((0, rows))
    shop = (r.uniform(150, 250),) if "shop" in do else ()
    hand, hand_until, worst, off = set(), 0, Counter(), 0.0
    busy = 0  # a drag in progress ends at this time
    now, step, nextpic, closed_high = 0.0, .1, 0.0, 0
    drag = None
    def put(k, n):
        while n:
            i = next((i for i, p in enumerate(pl) if p and p[0] == k and p[1] < (1 if eq else FULL)), None)
            if i is None:
                i = next((i for i, p in enumerate(pl) if p is None), None)
                if i is None: return n
                pl[i] = [k, 0]
            m = min(n, (1 if eq else FULL) - pl[i][1]); pl[i][1] += m; n -= m
    while now < length + 16:
        now = round(now + step, 1)
        view = next((v for v in visits if v[0] <= now < v[1]), None)
        selling = any(s <= now < s + 10 for s in shop); shoplike = any(s <= now < s + 15 for s in shop)
        if selling: view = None
        hunting = first < now < length and not selling
        for k in KINDS:
            if hunting and r.random() < (.004 if eq else .02 if bundle else .1) * step:
                n = r.randint(5, 20) if bundle and not eq else 1; n -= put(k, n) or 0; truth[k] += n
                if n and r.random() >= missed: msgs.append((now + r.random() ** 2 * late, k, n))
        if selling and r.random() < .05:
            k = r.choice(KINDS)
            for i, p in enumerate(pl):
                if p and p[0] == k: pl[i] = None
        if "quest" in do and hunting and r.random() < .004 * step:
            k = r.choice(KINDS); at = [i for i, p in enumerate(pl) if p and p[0] == k]
            if at: pl[at[0]] = None
        for g in [g for g in ground if g[0] <= now]:
            ground.remove(g); left = put(g[1], g[2]) or 0; msgs.append((now + r.random() ** 2 * late, g[1], g[2]))
        if view:
            if now > scroll_at and rows:
                row = rows - row if row in (0, rows) else 0; scroll_at = now + r.uniform(1.2, 4)
            lo = row * 5; seen = range(lo, lo + 30); mine = [i for i in seen if pl[i] and pl[i][0] in KINDS]
            if hunting and acts and now > hand_until and mine and r.random() < .15 * step * 2:
                what = r.choice(do or ("",)); i = r.choice(mine); acts -= 1
                if what == "merge":
                    js = [j for j in mine if j != i and pl[j][0] == pl[i][0] and not eq]
                    if js:
                        j = r.choice(js); m = min(pl[i][1], FULL - pl[j][1])
                        if m:
                            pl[j][1] += m; pl[i][1] -= m
                            if not pl[i][1]: pl[i] = None
                            hand, hand_until = {j - lo}, now + r.uniform(.3, 3)
                elif what == "move":
                    j = r.choice(seen); pl[i], pl[j] = pl[j], pl[i]; hand, hand_until = {j - lo}, now + r.uniform(.3, 3)
                elif what == "split" and pl[i][1] > 5:
                    js = [j for j in seen if pl[j] is None]
                    if js:
                        m = r.randint(1, pl[i][1] - 1); j = r.choice(js); pl[j] = [pl[i][0], m]; pl[i][1] -= m; hand, hand_until = {j - lo}, now + r.uniform(.3, 3)
                elif what in ("throw", "throw late"):
                    log is None or log.append((now, 'throw', *pl[i])); ground.append((now + (r.uniform(31, 60) if what == "throw late" else r.uniform(1, 25)), *pl[i])); pl[i] = None
                elif what == "undress":
                    js = [j for j in seen if pl[j] is None]
                    if js: pl[js[0]] = [r.choice("wv"), 1]
                elif what == "swap":
                    pl[i] = [r.choice("wv"), 1]
        if now < nextpic: continue
        nextpic = now + every
        if jump and r.random() < .01: off += r.choice((-jump, jump))
        T = now + off
        due = [m for m in msgs if m[0] <= now]; msgs = [m for m in msgs if m[0] > now]; before = r.random() < .5
        if now > length: due = []
        bag.ending = now > length
        if before:
            for m in due: bag.told(T, m[1], m[2])
        if shoplike: bag.forget()
        elif view is None: bag.closed()
        else:
            lo = row * 5; h = hand if now < hand_until else ()
            def see(i):
                p = pl[i]
                return EMPTY if p is None else UNNAMED if id(p) in nameless and i % 5 == 0 else Thing(*p)
            bag.look(T, WHOLE if not rows else round(TOP + (END - TOP) * row / rows), [None if i - lo in h else see(i) for i in range(lo, lo + 30)])
        if not before:
            for m in due: bag.told(T, m[1], m[2])
        for k in KINDS + "wv":
            d = bag.count(k)[0] - truth[k]; worst[k] = max(worst[k], d)
    return [(k, bag.count(k)[0] - truth[k], bag.checked(k), worst[k]) for k in KINDS + "wv"]

def score(label, n=200, **how):
    res = [x for s in range(n) for x in play(s, **how) if x[0] in KINDS or "undress" in how.get("do", ()) or "swap" in how.get("do", ())]
    hi = [d for _, d, _, _ in res if d > 0]
    marks = [(d, c) for _, d, c, _ in res if c]
    print(f"{label:44} high {len(hi):4} of {len(res)} (worst {max(hi, default=0):3}); low {sum(d < 0 for _, d, _, _ in res) / len(res):4.0%}; marked {len(marks):4}, wrong {sum(d != 0 for d, _ in marks):3} (high {sum(d > 0 for d, _ in marks)}); over 3 too high at some time {sum(w > 3 for *_, w in res)}", flush=True)

if __name__ == "__main__":
    from multiprocessing import Pool
    jobs = []
    for size in (30, 40):
        jobs.append((f"{size}: nothing done", dict(size=size)))
        for d in ("merge", "move", "split", "quest", "shop"): jobs.append((f"{size}: {d}", dict(size=size, do=(d,))))
        for d in ("throw", "throw late"): jobs.append((f"{size}: one stack: {d}", dict(size=size, do=(d,), acts=1)))
        jobs.append((f"{size}: one merge", dict(size=size, do=("merge",), acts=1)))
        jobs.append((f"{size}: bundles", dict(size=size, bundle=True)))
        jobs.append((f"{size}: messages up to 4 s late", dict(size=size, late=4.0)))
        jobs.append((f"{size}: a slot column without names, moves", dict(size=size, blind=True, do=("move",))))
        jobs.append((f"{size}: 1 picture/s, moves+merges", dict(size=size, every=1.0, do=("move", "merge"))))
        jobs.append((f"{size}: 10 pictures/s, moves+merges", dict(size=size, every=.1, do=("move", "merge"), n=60)))
        jobs.append((f"{size}: use tab, moves, merges, splits", dict(size=size, tab="use", do=("move", "merge", "split"))))
    for d in ("undress", "swap", "throw"): jobs.append((f"equip: one {d}", dict(size=30, tab="equip", do=(d,), acts=1)))
    with Pool(4) as pool:
        for one in [pool.apply_async(score, (a,), {"n": 200} | b) for a, b in jobs]: one.get()

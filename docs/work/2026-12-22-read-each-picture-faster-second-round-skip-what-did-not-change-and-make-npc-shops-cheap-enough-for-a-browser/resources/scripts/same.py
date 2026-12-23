"""The rewritten pieces against the old code's, over random and near-limit pixels: colours, letters and counts."""
from __future__ import annotations
import importlib.util, sys, types, numpy as np
sys.path.insert(0, sys.argv[1])  # the new code
from leafpeek import extend
from leafpeek.engine import colours as new, glyphs
from leafpeek.builtin import slots, descriptions as d, player_shop as p, minimap as m, shop
def old(path, name):
    spec = importlib.util.spec_from_file_location(name, f"{sys.argv[2]}/leafpeek/{path}"); x = importlib.util.module_from_spec(spec); sys.modules[name] = x; spec.loader.exec_module(x); return x
oc, og, os_ = old("engine/colours.py", "oc"), old("engine/glyphs.py", "og"), old("builtin/slots.py", "os_")
r = np.random.default_rng(3); inks = [v for mod in (d, m) for v in vars(mod).values() if isinstance(v, new.Ink)]; n = 0
def around(colour, shape, wide): return np.clip(np.array(colour) + r.integers(-wide, wide + 1, (*shape, 3)), 0, 255).astype(np.uint8)
for turn in range(1500):
    shape = tuple(r.integers(1, 40, 2)); some = [inks[i] for i in r.integers(0, len(inks), r.integers(1, 5))]
    a = np.where(r.random((*shape, 1)) < .5, around(some[0].colour, shape, int(r.choice([3, 8, 60, 170]))), around(some[-1].colour, shape, 6)).astype(np.uint8)
    for sender in (None, *new.SENDERS): assert (new.in_inks(a, some, sender) == oc.in_inks(a, [oc.Ink(*i) for i in some], sender)).all(); n += 1
    its = [(i.colour, int(r.integers(3, 60))) for i in some]; light = float(r.choice([3, 4, 6, 1.5]))
    assert (new.restored(a, its, light) == oc.restored(a, its, light)).all() and (new.near(a, [i.colour for i in some], 12) == oc.near(a, [i.colour for i in some], 12)).all()
print("colours", n)
for name in ("names", "bold12", "bold14", "changes"):
    try: f, g = glyphs.Font.load(name), og.Font.load(name)
    except Exception as e: print(name, e); continue
    letters = [c for c in f.glyphs if c != " "]; hits = 0
    for _ in range(1500):
        text = "".join(r.choice(letters, int(r.integers(1, 9)))); ink = f.draw(text)
        if r.random() < .4: ink = ink.copy(); ink[r.integers(ink.shape[0]), r.integers(ink.shape[1])] ^= True
        for limit in (None, 1, 2, 40): x = f.texts(ink, limit=limit); assert x == g.texts(ink, limit=limit); hits += bool(x)
    print(name, "texts found", hits)
reads = 0
for browser in (True, False):
    with extend._reading_as(browser, "crossover"):
        for _ in range(6000):
            s = np.where(r.random((36, 32, 1)) < .5, slots.FRAME, r.integers(0, 256, (36, 32, 3))).astype(np.uint8) if r.random() < .5 else np.full((36, 32, 3), slots.FRAME, np.uint8)
            pen = int(r.integers(0, 3))
            for c in str(r.integers(1, 10 ** int(r.integers(1, 6)))):
                inside, outline = slots._digits()[c]; w = min(inside.shape[1], 32 - pen)
                if w <= 0: break
                part = s[20:31, pen:pen + w]; part[outline[:, :w]] = 0; fill = np.pad(slots.FILL, ((1, 1), (0, 0)))[:, None] * np.ones((1, w, 1), np.uint8); part[inside[:, :w]] = fill[inside[:, :w]]; pen += inside.shape[1]
            if r.random() < .5: y, x = r.integers(15, 30), r.integers(0, 28); s[y:y + 6, x:x + 6] = slots.HAND[r.integers(0, len(slots.HAND), s[y:y + 6, x:x + 6].shape[:2])]
            if browser: s = np.clip(s.astype(int) + r.integers(-6, 7, s.shape), 0, 255).astype(np.uint8)
            cool, hand = bool(r.random() < .2), None
            for left in (0, 1, 2): x = slots.count(s, left, cool, hand); assert x == os_.count(s, left, cool, hand); reads += x is not None
print("counts read", reads)

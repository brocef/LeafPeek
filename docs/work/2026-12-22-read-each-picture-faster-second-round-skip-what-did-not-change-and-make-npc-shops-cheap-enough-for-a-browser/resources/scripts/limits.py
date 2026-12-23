"""python limits.py CODE OLDCODE: every colour whose brightness is exactly at a limit, for every ink and every use of `restored`: the old rule's answer in
areas of several shapes and at several places, and the new code's for the pixel alone, one of two, and in a full area."""
from __future__ import annotations
import importlib.util, itertools, sys
import numpy as np
sys.dont_write_bytecode = True
NEW, OLD = sys.argv[1:3]; sys.path.insert(0, NEW)
from leafpeek.engine import colours as new
from leafpeek.builtin import descriptions as d, minimap as m, player_shop as p
spec = importlib.util.spec_from_file_location("oc", OLD + "/leafpeek/engine/colours.py"); old = importlib.util.module_from_spec(spec); sys.modules["oc"] = old; spec.loader.exec_module(old)
W64 = {id(new.LIGHT): (.114, .587, .299), id(new.LIGHT_MAC): (.0722, .7152, .2126)}
def cube(colour, limit): return np.stack(np.meshgrid(*[np.arange(max(0, v - limit), min(255, v + limit) + 1) for v in colour], indexing="ij"), -1).reshape(-1, 3)
def ties(colour, limit, light, weights): g = cube(colour, limit); return g[np.abs(np.abs((g - np.array(colour)) @ np.array(weights)) - light) < 1e-3].astype(np.uint8)
SHAPES = [(1, 1), (1, 2), (2, 1), (1, 3), (1, 7), (1, 163), (11, 40), (11, 161), (40, 1)]
def places(shape): return sorted({(y, x) for y in {0, shape[0] // 2, shape[0] - 1} for x in {0, shape[1] // 2, shape[1] - 1}})
def filled(t, shape, fill, at): a = np.empty((*shape, 3), np.uint8); a[:] = fill; a[at] = t; return a
def far(colour): return (0, 255, 0) if colour != (0, 255, 0) else (255, 0, 0)
def run(rule_old, rule_new, colour, tie, light_args=()):
    """for each tie: the old answer in the full area, whether the old one changes with shape or place, and whether the new one is it everywhere"""
    global total, old_varies, new_differs, new_varies, old_alone
    for t in tie:
        full = rule_old(filled(t, (11, 40), far(colour), (5, 17)))[5, 17].tolist()
        o = {(s, at, f): rule_old(filled(t, s, fill, at))[at].tolist() for s in SHAPES for at in places(s) for f, fill in (("far", far(colour)), ("same", t))}
        n = {k: rule_new(filled(t, k[0], far(colour) if k[2] == "far" else t, k[1]))[k[1]].tolist() for k in o}
        total += 1; old_varies += any(v != full for k, v in o.items() if k[0][1] > 1); old_alone += o[(1, 1), (0, 0), "far"] != full
        new_differs += n[(11, 40), (5, 20), "far"] != full; new_varies += len(set(map(tuple, n.values()))) > 1
        if o[(1, 1), (0, 0), "far"] != full: alone.setdefault(tuple(colour), 0); alone[tuple(colour)] += 1
for what in ("in_inks", "restored"):
    total = old_varies = new_differs = new_varies = old_alone = 0; alone = {}
    if what == "in_inks":
        inks = {i for mod in (d, m) for v in vars(mod).values() for i in (v if isinstance(v, tuple) and v and all(isinstance(x, new.Ink) for x in v) else [v]) if isinstance(i, new.Ink)}
        for ink in sorted(inks):
            for w in new.SENDERS:
                ow = old.SENDERS[[id(x) for x in new.SENDERS].index(id(w))]
                run(lambda a: old.in_inks(a, (old.Ink(*ink),), ow), lambda a: new.in_inks(a, (ink,), w), ink.colour, ties(ink.colour, ink.channel, ink.light, W64[id(w)]))
    else:
        its = [(*x, p.NEAR_LIGHT) for s in (True, False) for x in p._row_colours(s)] + [((0, 0, 0), p.NEAR_INK, p.NEAR_LIGHT), ((255,) * 3, p.NEAR_GROUND, p.NEAR_LIGHT), ((255,) * 3, p.NEAR_SELLER, p.NEAR_SELLER_LIGHT)]
        for c, limit, light in its: run(lambda a: old.restored(a, [(c, limit)], light), lambda a: new.restored(a, [(c, limit)], light), c, ties(c, limit, light, (.114, .587, .299)))
    print(what, dict(at_a_limit=total, old_alone_differs_from_full=old_alone, old_varies_by_shape_from_two_wide=old_varies, new_differs_from_old_full=new_differs, new_varies=new_varies), alone)
rows = np.array(p.SELLER_BLUE)[:, None]; total = bad = varies = 0
for n, c in enumerate(rows[:, 0].tolist()):
    for t in ties(tuple(c), p.NEAR_SELLER_BLUE, p.NEAR_SELLER_BLUE_LIGHT, (.114, .587, .299)):
        ans = []
        for wide in (1, 2, 161):
            a = np.zeros((len(rows), wide, 3), np.uint8); a[:] = (0, 255, 0); a[n, wide // 2] = t
            ans.append([x.restored(a, [(rows, p.NEAR_SELLER_BLUE)], p.NEAR_SELLER_BLUE_LIGHT)[n, wide // 2].tolist() for x in (old, new)])
        total += 1; bad += ans[2][0] != ans[2][1]; varies += len({tuple(b) for _, b in ans}) > 1
print("restored, a colour for each row", dict(at_a_limit=total, new_differs_from_old_full=bad, new_varies=varies))

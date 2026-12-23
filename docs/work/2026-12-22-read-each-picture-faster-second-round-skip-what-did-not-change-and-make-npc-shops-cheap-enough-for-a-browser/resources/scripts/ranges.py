"""python ranges.py OLD-FIND.PY NEW-FIND.PY: ms for one 1280 x 720 picture in which so many ranges are asked in turn: round 1's look-up, this one, and cv2.inRange. For runpy.mjs, set PATHS before it."""
from __future__ import annotations
import importlib.util, sys, time, numpy as np, cv2
PATHS = globals().get("PATHS") or sys.argv[1:3]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
OLD, NEW = load("f1", PATHS[0]), load("f2", PATHS[1])
rng = np.random.default_rng(0); base = rng.integers(0, 256, (720, 1280, 3), np.uint8)
def pictures(n):
    out = [base.copy() for _ in range(n)]
    for p in out: p.flags.writeable = False
    return out
for many in (1, 2, 4, 8, 9, 10, 12, 13, 16):
    r = [((n, 0, 0), (n + 60, 90, 90)) for n in range(many)]; t = {k: [] for k in ("round 1", "now", "inRange")}
    for m in (OLD, NEW): m._looked_for, m._fits = (), None
    for m in (OLD, NEW):
        for p in pictures(2): [m.fitting(p, c) for c in r]
    for turn in range(12):
        for k, f in (("round 1", OLD.fitting), ("now", NEW.fitting), ("inRange", lambda p, c: cv2.inRange(p, *c))):
            p, = pictures(1); s = time.perf_counter(); [f(p, c) for c in r]; t[k].append((time.perf_counter() - s) * 1e3)
    print(f"{many:2} ranges  " + "  ".join(f"{k} {np.median(v):5.2f}" for k, v in t.items()))

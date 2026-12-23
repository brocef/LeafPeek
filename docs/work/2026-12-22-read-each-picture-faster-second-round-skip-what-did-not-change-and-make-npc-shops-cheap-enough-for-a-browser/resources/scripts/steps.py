"""bench.Session.picture's times, with the time of each panel's search and each reader beside them."""
from __future__ import annotations
import bench
from leafpeek.engine import analysis
c = bench.time.perf_counter; by = {}
def timed(name, real, label):
    def f(*a, **k):
        t = c()
        try: return real(*a, **k)
        finally: n = label(a); by[n] = by.get(n, 0) + (c() - t) * 1e3
    setattr(analysis, name, f)
timed("_locate", analysis._locate, lambda a: "find " + a[0].name); timed("_read", analysis._read, lambda a: "read " + a[0].name); timed("decided_start", analysis.decided_start, lambda a: "size")
def picture(session, png):
    by.clear(); r = session.picture(png, False); r["steps"] = dict(by); s = session.engine; s = getattr(s, "_steps", None); r["kept"] = getattr(s, "size", 0); return r

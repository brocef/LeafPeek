"""The same measuring code on the desktop and in Pyodide. Only checksums, reasons and times leave it: never a value, a name or a picture."""
from __future__ import annotations
import collections, dataclasses, hashlib, json, sys, time, tempfile
from collections.abc import Mapping, Set
import numpy as np, cv2
import leafpeek.engine.loop as loop
import leafpeek.engine.analysis as analysis
from leafpeek.engine.inputs import PushInput
from leafpeek.frames.parts import Parts
from leafpeek.helpers import BUILT_IN

def canon(v):
    if isinstance(v, np.ndarray): return ["array", list(v.shape), str(v.dtype), hashlib.sha1(np.ascontiguousarray(v).tobytes()).hexdigest()]
    if isinstance(v, np.generic): return canon(v.item())
    if dataclasses.is_dataclass(v) and not isinstance(v, type): return [type(v).__name__, *[[f.name, canon(getattr(v, f.name))] for f in dataclasses.fields(v)]]
    if isinstance(v, Mapping): return ["map", sorted(([repr(k), canon(x)] for k, x in v.items()), key=str)]
    if isinstance(v, Set): return ["set", sorted((canon(x) for x in v), key=str)]
    if isinstance(v, (list, tuple)): return [type(v).__name__, *[canon(x) for x in v]]
    return repr(v)
def digest(v): return hashlib.sha1(json.dumps(canon(v)).encode()).hexdigest()[:12]

seen_by = {}
real = loop.analyse
def spy(*a, **k):
    r = real(*a, **k); seen_by["last"] = dict(r), dict(a[2]) if a[2] is not None else {}; return r
loop.analyse = spy

class Session:
    def __init__(self, browser, computer, learn=False, halved=False):
        self.now, self.halved, self.start = 100.0, halved, None
        self.frames = PushInput(clock=lambda: self.now, pictures_from=computer)
        self.engine = loop.Engine(self.frames, helpers=BUILT_IN, browser=browser, learn=tempfile.mkdtemp() if learn else None)
        self.stop = self.engine._stopped
        self.panel = self.engine._panel_of
    def picture(self, png, full=True):
        """Unpacks, reads; returns times in ms, the kind of screen, and checksums."""
        self.now += .5
        c = time.perf_counter; t0 = c()
        pixels = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
        t1 = c()
        self.frames.submit(pixels); seen = self.frames.next(self.stop)
        t2 = c()
        events = self.engine.process(seen)
        t3 = c()
        R, A = seen_by["last"]
        panels = sorted({self.panel[r] for r in A})
        out = {"unpack": (t1 - t0) * 1e3, "read": (t3 - t2) * 1e3, "size": [pixels.shape[1], pixels.shape[0]], "panels": panels}
        if self.halved:   # the same picture, halved before (as the page would do it), so that the engine need not search for the size
            a = next(iter(A.values()), None)
            if a is not None and a.scale == 2:
                p = Parts((a.down, a.across), a.exact, None); t4 = c(); analysis.analyse(seen.pixels, self.engine._extensions, {}, self.engine._browser, self.engine._letters, p); out["read_halved"] = (c() - t4) * 1e3
        if full:
            out["values"] = {n: [r.value is not None, str(r.reason), digest(r)] for n, r in R.items()}
            out["areas"] = digest(A); out["events"] = [[e.kind, digest(e)] for e in events]
            out["accepted"] = {n: digest(v) for n, v in self.engine.state.snapshot().items()}
        return out
def versions(): return {"python": sys.version.split()[0], "numpy": np.__version__, "cv2": cv2.__version__, "threads": cv2.getNumThreads(), "optimized": cv2.useOptimized()}

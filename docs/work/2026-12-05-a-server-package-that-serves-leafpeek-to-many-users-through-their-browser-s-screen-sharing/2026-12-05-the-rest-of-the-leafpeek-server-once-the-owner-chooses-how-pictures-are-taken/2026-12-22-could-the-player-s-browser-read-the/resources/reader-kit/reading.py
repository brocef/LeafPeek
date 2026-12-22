"""Reads pictures with LeafPeek's engine, the same way on the desktop and in the browser. Only checksums, counts and times leave it."""
import dataclasses, hashlib, json, sys, time
from collections.abc import Mapping, Set
import cv2
import numpy as np
from leafpeek.engine import loop
from leafpeek.engine.inputs import PushInput
from leafpeek.helpers import BUILT_IN


def plain(v):
    if isinstance(v, np.ndarray):
        return [list(v.shape), str(v.dtype), hashlib.sha1(np.ascontiguousarray(v).tobytes()).hexdigest()]
    if isinstance(v, np.generic):
        return plain(v.item())
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        return [type(v).__name__, *[plain(getattr(v, f.name)) for f in dataclasses.fields(v)]]
    if isinstance(v, Mapping):
        return sorted(([repr(k), plain(x)] for k, x in v.items()), key=str)
    if isinstance(v, Set):
        return sorted((plain(x) for x in v), key=str)
    return [plain(x) for x in v] if isinstance(v, (list, tuple)) else repr(v)


def checksum(v):
    return hashlib.sha1(json.dumps(plain(v)).encode()).hexdigest()[:12]


_analyse, _last = loop.analyse, {}


def _seen(pixels, extensions, areas, *rest):
    _last["readings"] = found = _analyse(pixels, extensions, areas, *rest)
    _last["areas"] = areas
    return found


loop.analyse = _seen


class Session:
    def __init__(self, computer):
        self.now = 100.0
        self.frames = PushInput(clock=lambda: self.now, pictures_from=computer)
        self.engine = loop.Engine(self.frames, helpers=BUILT_IN, browser=True)

    def read(self, pixels):
        """Milliseconds for one picture."""
        self.now += .5
        self.frames.submit(pixels)
        seen, start = self.frames.next(self.engine._stopped), time.perf_counter()
        self.engine.process(seen)
        return (time.perf_counter() - start) * 1e3

    def picture(self, png):
        ms = self.read(unpacked(png))
        open_ = {self.engine._panel_of[name] for name in _last["areas"]}
        kind = ("nothing found" if "status_bar" not in open_ else "description" if "descriptions" in open_ else "player shop" if "player_shop" in open_
                else "NPC shop" if "shop" in open_ else "inventory" if "inventory" in open_ else "status bar only")
        values = {n: [r.value is not None, str(r.reason), checksum(r.value)] for n, r in _last["readings"].items()}
        return {"ms": ms, "kind": kind, "values": values}


def unpacked(png):
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def versions():
    return {"python": sys.version.split()[0], "numpy": np.__version__, "opencv": cv2.__version__}

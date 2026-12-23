"""What one engine's memory takes for real: Python's own count (tracemalloc) of what is freed when it is emptied, over the session and the player shops."""
from __future__ import annotations
import bench, cv2, gc, json, tracemalloc
from leafpeek.engine import kept
jobs = {j["name"]: j for j in json.load(open("seqs.json"))}
for name, computer in (("made, Mac: session", "mac"), ("real, Windows: player shops, 400", "windows")):
    s = bench.Session(True, computer); most = 0; tracemalloc.start()
    for n, f in enumerate(jobs[name]["files"][:500]):
        s.picture(open(f, "rb").read(), False); most = max(most, s.engine._steps.size)
    m = s.engine._steps; size, count = m.size, len(m); gc.collect(); before = tracemalloc.get_traced_memory()[0]
    m._answers.clear(); gc.collect(); freed = before - tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    print(name, "answers", count, "its own count", size, "really freed", freed, "most at any time", most, flush=True)

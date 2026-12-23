"""python proof.py SETS OUT [check]: reads the sets of SETS (json: name, browser, computer, learn, pictures: [file, changes or null, chrome or null]) with the code
PYTHONPATH names, each set by one engine, in its order. Writes checksums and reasons only. `check`: with the checking memory."""
from __future__ import annotations
import functools, json, os, sys, time
import bench, numpy as np, cv2
sys.path.insert(0, os.environ["TESTS"])
@functools.lru_cache(maxsize=12)
def pixels(file): return cv2.imread(file)
def picture(session, px):
    session.now += .5; session.frames.submit(px); seen = session.frames.next(session.stop); events = session.engine.process(seen)
    R, A = bench.seen_by["last"]
    return dict(size=[px.shape[1], px.shape[0]], panels=sorted({session.panel[r] for r in A}), values={n: [r.value is not None, str(r.reason), bench.digest(r)] for n, r in R.items()},
                areas=bench.digest(A), events=[[e.kind, bench.digest(e)] for e in events], accepted={n: bench.digest(v) for n, v in session.engine.state.snapshot().items()})
if __name__ == "__main__":
    sets, check, out, t = json.load(open(sys.argv[1])), "check" in sys.argv[3:], [], time.time()
    import leafpeek; print(os.path.dirname(leafpeek.__file__), os.getloadavg(), flush=True)
    for j in sets:
        s = bench.Session(j["browser"], j["computer"], j["learn"]); rows = []
        if check:
            from checking import Checking
            s.engine._steps = Checking()
        for file, change in j["pictures"]:
            px = pixels(file)
            if change:
                px = px.copy()
                y, x, by = change; px[y, x] = px[y, x] ^ np.uint8(by)
            rows.append(picture(s, px))
        out.append(dict(name=j["name"], rows=rows)); m = s.engine._steps if check else None
        print(j["name"], len(rows), *([dict(kept=m.from_memory, worked=m.worked, WRONG=m.wrong, most_bytes=m.most_size)] if check else []), flush=True)
    json.dump(out, open(sys.argv[2], "w")); print("seconds", round(time.time() - t), os.getloadavg())

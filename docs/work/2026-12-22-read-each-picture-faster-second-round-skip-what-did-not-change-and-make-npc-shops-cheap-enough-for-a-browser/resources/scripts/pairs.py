"""PYTHONPATH=code python pairs.py OUT: the desktop's times. It starts itself once for each code (OLD, NEW: folders) and gives the two turns, as pairs.mjs."""
from __future__ import annotations
import json, os, subprocess, sys, time
jobs, few = json.load(open(os.environ.get("JOBS", "seqs.json"))), 5
if len(sys.argv) > 2:  # the one asked: reads lines [set, [files]] and answers with times
    import bench, steps
    for line in sys.stdin:
        m = json.loads(line)
        if "set" in m: j = jobs[m["set"]]; s = bench.Session(j["browser"], j["computer"]); answer = 1
        else: answer = [steps.picture(s, open(f, "rb").read()) for f in m["files"]]
        print(json.dumps(answer), flush=True)
    sys.exit()
def start(code): return subprocess.Popen([sys.executable, __file__, "x", "asked"], env={**os.environ, "PYTHONPATH": code}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
both = {"old": start(os.environ["OLD"]), "new": start(os.environ["NEW"])}
def ask(k, m): both[k].stdin.write(json.dumps(m) + "\n"); both[k].stdin.flush(); return json.loads(both[k].stdout.readline())
out = []
for n, j in enumerate(jobs):
    r = dict(name=j["name"], old=[], new=[], loads=[])
    for k in both: ask(k, {"set": n})
    for i in range(0, len(j["files"]), few):
        for k in (("new", "old") if i // few % 2 else ("old", "new")): r[k] += ask(k, {"files": j["files"][i:i + few]})
        r["loads"].append(os.getloadavg()[0])
    out.append(r); json.dump(out, open(sys.argv[1], "w")); print(j["name"], len(j["files"]), os.getloadavg(), flush=True)
for p in both.values(): p.stdin.close(); p.wait()

"""python table.py RESULT [steps]: median and 95th percentile, old and new, by sequence and kind of screen, a player shop also with and without the inventory beside it (the first picture of a set, which fills caches, left out)."""
from __future__ import annotations
import json, sys, statistics as st, collections
def kind(p):
    p = set(p)
    if "status_bar" not in p: return "nothing found"
    return next((name for panel, name in (("descriptions", "description"), ("player_shop", "player shop"), ("shop", "NPC shop"), ("inventory", "inventory")) if panel in p), "status bar only")
def q(v): v = sorted(v); return st.median(v), v[min(len(v) - 1, int(.95 * len(v)))]
G, L = collections.defaultdict(lambda: ([], [])), collections.defaultdict(list)
for r in json.load(open(sys.argv[1])):
    for n, (a, b) in enumerate(zip(r["old"], r["new"])):
        assert a["panels"] == b["panels"]
        if n:
            its = kind(a["panels"]); part = [("ALL", its + (" + inventory" if "inventory" in a["panels"] else " alone"))] if its == "player shop" else []
            for k in ((r["name"], its), ("ALL", its), *part): G[k][0].append(a); G[k][1].append(b); L[k].append(r["loads"][n // 5])
for k in sorted(G):
    (m0, p0), (m1, p1) = (q([x["read"] for x in side]) for side in G[k])
    print(f"{k[0]:36}{k[1]:24} n={len(G[k][0]):4}  median {m0:4.0f} -> {m1:4.0f} ({m1/m0-1:+.0%})   p95 {p0:4.0f} -> {p1:4.0f} ({p1/p0-1:+.0%})  load {min(L[k]):.0f}-{max(L[k]):.0f}  kept at most {max(x['kept'] for x in G[k][1])/1e6:.1f} MB")
    if len(sys.argv) > 2 and k[0] != "ALL":
        for name in sorted({s for x in G[k][0] + G[k][1] for s in x["steps"]}, key=lambda s: -sum(x["steps"].get(s, 0) for x in G[k][1]))[:12]:
            a, b = (q([x["steps"].get(name, 0) for x in side]) for side in G[k]); print(f"      {name:24} median {a[0]:5.1f} -> {b[0]:5.1f}   p95 {a[1]:5.1f} -> {b[1]:5.1f}")

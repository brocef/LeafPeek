"""For each part of step 9: how much longer the code without it took, picture by picture (the median and the mean of the differences), by kind of screen."""
from __future__ import annotations
import json, statistics as st, sys, collections
sys.path.insert(0, "."); sys.argv = ["x"] + sys.argv[1:]
def kind(p): return "description" if "descriptions" in p else "player shop + inventory" if {"player_shop", "inventory"} <= set(p) else "player shop alone" if "player_shop" in p else "NPC shop" if "shop" in p else "other"
for f in sys.argv[1:]:
    G = collections.defaultdict(list); final = collections.defaultdict(list)
    for r in json.load(open(f)):
        for a, b in list(zip(r["old"], r["new"]))[1:]: G[kind(b["panels"])].append(a["read"] - b["read"]); final[kind(b["panels"])].append(b["read"])
    print(f.split("/")[-1], {k: f"n={len(v)} median {st.median(v):+.1f} mean {st.mean(v):+.1f} (final {st.median(final[k]):.0f})" for k, v in sorted(G.items())})

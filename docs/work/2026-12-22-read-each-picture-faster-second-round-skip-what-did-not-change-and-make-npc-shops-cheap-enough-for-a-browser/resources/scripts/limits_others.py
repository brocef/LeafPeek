"""python limits_others.py CODE: as limits.py, for the limits that are not an ink's own: the sender's, what is round the dot, the minimap's one pixel, and the seller's line by its width."""
from __future__ import annotations
import sys; sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np
from leafpeek.engine import colours as c
from leafpeek.builtin import player_shop as p, descriptions as d, minimap as m
f = np.float32; W = {0: (.114, .587, .299), 1: (.0722, .7152, .2126)}
def ch(a, w): a = a.astype(f); return a[..., 0] * w[0] + a[..., 1] * w[1] + a[..., 2] * w[2]
g = np.stack(np.meshgrid(*[np.arange(256)] * 3, indexing="ij"), -1).reshape(-1, 3)
def look(name, colour, light, channel=255):
    near = g[np.abs(g - np.array(colour)).max(1) <= channel]
    for n, w in enumerate(c.SENDERS):
        off = near - np.array(colour); t = off[np.abs(np.abs(off @ np.array(W[n])) - light) < 1e-3].astype(f)
        wide = [np.array([np.abs(np.broadcast_to(x, (4, k, 3)).copy() @ w)[2, k // 2] <= light for x in t]) for k in (2, 3, 5, 5, 40, 163)]
        alone = np.array([np.abs(x[None] @ w)[0] <= light for x in t]); mine = np.abs(ch(t, w)) <= light
        at_least = np.array([np.abs(np.broadcast_to(x, (5, 5, 3)).copy() @ w)[2, 2] >= light for x in t]) != (np.abs(ch(t, w)) >= light)
        print(f"{name:26} weights {n}: at the limit {len(t):6}, old varies from two wide {sum((v != wide[0]).sum() for v in wide)}, channels differ from old wide {(mine != wide[4]).sum()} (as at least: {at_least.sum()}), old alone differs from old wide {(alone != wide[4]).sum()}, channels differ from old alone {(mine != alone).sum()}", flush=True)
look("sender, CAN 2.5", d.CAN, d.SENDER_LIGHT, d.N_CAN.channel)
look("dot, 4", d.DOT, d.N_DOT.light, d.N_DOT.channel)
look("round the dot, 12", d.DOT, d.AROUND_DOT)
look("minimap blue", m.N_BLUE.colour, m.N_BLUE.light, m.N_BLUE.channel); look("minimap grey", m.N_GREY.colour, m.N_GREY.light, m.N_GREY.channel)
rows = np.array(p.SELLER_BLUE)[:, None]; L = c.LIGHT; k = rows.astype(f) @ L; n = v = 0
for y, colour in enumerate(rows[:, 0].tolist()):
    t = g[(np.abs(g - np.array(colour)).max(1) <= p.NEAR_SELLER_BLUE)]; t = t[np.abs(np.abs((t - np.array(colour)) @ np.array(W[0])) - p.NEAR_SELLER_BLUE_LIGHT) < 1e-3]
    for x in t:
        a = [bool(np.abs((np.broadcast_to(x, (11, wide, 3)).astype(f) @ L)[y, at] - k[y, 0]) <= 3) for wide in (2, 3, 7, 100, 161, 162) for at in (0, wide // 2, wide - 1)]; n += 1; v += len(set(a)) > 1
print("seller's line: at the limit", n, "old varies from two wide", v, "| SELLER", p.SELLER, "LINE", p.LINE)

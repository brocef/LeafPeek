from __future__ import annotations
import sys,time,importlib,json,cv2,numpy as np
import leafpeek; from leafpeek.engine import find,analysis
from leafpeek.builtin import inventory,shop,player_shop,minimap
jobs=json.load(open('/private/tmp/claude-501/s/859389100882/scratchpad/wasm/scripts/jobs-all.json'))
fs=[f for j in jobs if j['browser'] for f in j['files']][::25]
px=[]
for f in fs:
    p=cv2.imread(f); d=analysis.decided_start(p,None).pixels; px.append(cv2.resize(p,(p.shape[1]//2,p.shape[0]//2),interpolation=cv2.INTER_AREA))
def run():
    r=[]
    for m,l in ((inventory._title(),inventory.NEAR_TITLE),(shop._coin(),shop.NEAR_COIN)):
        for p in px: r.append(m.near(p,l))
    return r
out=run(); t=[]
for _ in range(15):
    a=time.perf_counter(); run(); t.append(time.perf_counter()-a)
print(leafpeek.__file__.split('/')[-3],len(px),'ms per search',round(min(t)/len(out)*1e3,3),hash(str(out))if 0 else json.dumps(out)[-60:])

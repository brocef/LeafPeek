from __future__ import annotations
import cv2,time,numpy as np
from leafpeek.builtin import descriptions as D
from leafpeek import extend
rng=np.random.default_rng(0)
def best(f,n=15):
    b=9
    for _ in range(n):
        t=time.perf_counter(); f(); b=min(b,time.perf_counter()-t)
    return round(b*1e3,1)
for share in (0,.005,.01,.02,.04):   # blocks of the dot's blue over a scene
    p=np.full((720,1280,3),(90,45,45),np.uint8)
    for _ in range(int(share*921600/225)): y,x=rng.integers(0,700),rng.integers(0,1260); p[y:y+15,x:x+15]=(250,200,90)
    r=[]
    for m in (10**9,0):
        D.MOST_COLOURED=m; r.append(best(lambda:D._may_have_dots(p)))
    s=p[::3,::3].copy(); k=len(D._listed(cv2.bitwise_and(D._may_be_dot(s),D._bluer(s)))[0])
    print(share,'lattice',k,'gather ms',r[0],'whole ms',r[1])

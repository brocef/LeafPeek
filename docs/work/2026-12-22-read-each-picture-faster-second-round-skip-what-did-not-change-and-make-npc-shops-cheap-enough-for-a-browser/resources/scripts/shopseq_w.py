from __future__ import annotations
from js import XMLHttpRequest
x=XMLHttpRequest.new(); x.open('GET','/seq',False); x.responseType='arraybuffer'; x.send(); open('/seq.pkl','wb').write(x.response.to_bytes()); SEQ='/seq.pkl'; import sys; sys.argv=['x']
# the shop reader over a real sequence, by block size, with an engine's memory
import cv2,time,pickle,sys,os
from leafpeek.builtin import pointer as P, shop
from leafpeek.engine.kept import Kept,remembering
from leafpeek import extend
cv2.setNumThreads(1)
S=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else SEQ,'rb'))
def best(k,mem):
    b=9
    for _ in range(4):
        m=Kept() if mem else None
        with extend._reading_as(True,'crossover'),remembering(m):
            for a in S[:2]: shop.ShopReader().read(a)
            t=time.perf_counter()
            for a in S[2:]: k(a)
            b=min(b,(time.perf_counter()-t)/(len(S)-2))
    return round(b*1e3,1)
for n in (96,128,144,160,192,240,288):
    P.BLOCK=n; P._transformed.cache_clear()
    print(n,'search kept',best(P.search,1),'search cold',best(P.search,0),'read kept',best(shop.ShopReader().read,1))

from __future__ import annotations
import cv2,time,glob,os,numpy as np,leafpeek
from leafpeek.engine import analysis,loop
from leafpeek.builtin import descriptions as D
from leafpeek import extend
cv2.setNumThreads(1); r=os.path.expanduser('~/LeafPeekData/browser-check/')
fs=sorted(glob.glob(r+'20261205-21*/*.png'))+sorted(glob.glob(r+'20261206-*/*.png'))+sorted(glob.glob(r+'player-shops-20261219-123426/*.png'))[::12]
P=[]
for f in fs:
    A={}; p=cv2.imread(f); analysis.analyse(p,loop.BUILT_IN_EXTENSIONS,A,True); 
    if A: P.append(np.ascontiguousarray(analysis.interface(p,next(iter(A.values())))))
panel=D.DescriptionPanel(); new=hasattr(D,'MOST_COLOURED')
with extend._reading_as(True,'windows'):

    b=[]
    for _ in range(7):
        t=time.perf_counter(); R=[panel.locate(p) for p in P]; b.append((time.perf_counter()-t)/len(P)*1e3)
    print(leafpeek.__file__.split('/')[-3],len(P),round(min(b),2),'ms',hash(str(R)))
    for p in P[::9]:
        parts=[]
        for g in ((lambda:D._near_dots(p)),(lambda:D._near_line_boxes(p))) if new else ((lambda:D._light(p)),(lambda:D._near_dots(p,L)),(lambda:D._near_line_boxes(p,L))):
            if not new: L=D._light(p)
            t=time.perf_counter(); g(); parts.append(round((time.perf_counter()-t)*1e3,2))
        print(parts,end=' ')
print()

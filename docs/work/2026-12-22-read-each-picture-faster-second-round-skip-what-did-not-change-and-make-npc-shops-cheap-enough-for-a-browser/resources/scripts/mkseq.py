from __future__ import annotations
import cv2,glob,os,pickle,numpy as np
from leafpeek.engine import analysis,loop
S=[]
for f in sorted(glob.glob(os.path.expanduser('~/LeafPeekData/browser-check/20261205-211038/*.png'))):
    p=cv2.imread(f); A={}; analysis.analyse(p,loop.BUILT_IN_EXTENSIONS,A,True); px=analysis.interface(p,A['shop']); x,y=analysis.corner(A['shop']); S.append(np.ascontiguousarray(px[y:y+376,x:x+461]))
pickle.dump(S,open('/private/tmp/claude-501/s/859389100882/scratchpad/faster/shopseq.pkl','wb'),protocol=4)

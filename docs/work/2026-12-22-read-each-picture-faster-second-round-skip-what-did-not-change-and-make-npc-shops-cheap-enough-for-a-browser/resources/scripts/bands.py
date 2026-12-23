from __future__ import annotations
import cv2,glob,os,numpy as np,collections,pathlib
from leafpeek.engine import analysis,loop
from leafpeek.frames import recording
D=os.path.expanduser('~/LeafPeekData/')
def rec(n): p=pathlib.Path(D+'recordings/'+n); return [str(p/e['file']) for e in recording.read_entries(p) if e['type']=='frame' and 'file' in e][:120]
for nm,fs,b in (('chrome mac',sorted(glob.glob(D+'browser-check/20261205-211038/*.png')),True),('sweatbottom',rec('sweatbottom-shop'),False),('session',rec('auto-session-20261204-105026'),False),('chrome win',sorted(glob.glob(D+'browser-check/player-shops-20261219-123426/*.png'))[:120],True)):
  for panel,h,w in (('shop',376,461),('player_shop',400,512),('inventory',276,174)):
    last=None; C=collections.Counter(); n=0; tiles=0;same=0
    for f in fs:
        p=cv2.imread(f); A={}; analysis.analyse(p,loop.BUILT_IN_EXTENSIONS,A,b,'windows' if 'win' in nm else 'crossover')
        if panel not in A: last=None; continue
        px=analysis.interface(p,A[panel]); x,y=analysis.corner(A[panel]); s=px[y:y+h,x:x+w]
        if last is not None and last.shape==s.shape:
            n+=1; d=(s!=last).any(-1)
            for r in range(0,h,20): C[r]+=int(d[r:r+20].any())
            for t in range(0,h,64):
                for u in range(0,w,64): tiles+=1; same+=not d[max(0,t-31):t+64+31,max(0,u-31):u+64+31].any()
        last=s.copy()
    if n: print(nm,panel,'pairs',n,'pairs with a change per 20 rows',[C[r] for r in range(0,h,20)],'tiles same',round(same/tiles,2))

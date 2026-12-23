"""How often do areas repeat exactly between consecutive pictures? numbers only"""
from __future__ import annotations
import json,sys,collections,cv2,numpy as np
from leafpeek.engine import analysis,loop
from leafpeek import extend
from leafpeek.builtin import inventory,shop,player_shop,slots
sys.path.insert(0,'/private/tmp/claude-501/s/859389100882/scratchpad/wasm/scripts')
import glob,os,pathlib
from leafpeek.frames import recording
D=os.path.expanduser('~/LeafPeekData/')
sets=[('browser 88',True,'windows',sorted(glob.glob(D+'browser-check/player-shops-20261219-123316/*.png'))),
('browser 400',True,'windows',sorted(glob.glob(D+'browser-check/player-shops-20261219-123426/*.png'))),
('browser mac 9',True,'crossover',sorted(glob.glob(D+'browser-check/20261205-211038/*.png')))]
for n in ('sweatbottom-shop','auto-session-20261204-105026','own-shop-open','gameplay-2026-12-03'):
    p=pathlib.Path(D+'recordings/'+n); es=[e for e in recording.read_entries(p) if e['type']=='frame' and 'file' in e][:400]
    sets.append((n,False,'crossover',[str(p/e['file']) for e in es]))
for n,b,fs,files in sets:
    last={}; C=collections.Counter(); lastp=None
    for f in files:
        p=cv2.imread(f); A={}; 
        r=analysis.analyse(p,loop.BUILT_IN_EXTENSIONS,A,b,fs)
        a=next(iter(A.values()),None); full=lastp is not None and lastp.shape==p.shape and np.array_equal(lastp,p); C['pics']+=1; C['whole same']+=full; lastp=p
        cur={}
        if a is None: last=cur; continue
        px=analysis.interface(p,a)
        for k,v in A.items():
            x,y=analysis.corner(v); cut=px[y:y+v.height//v.scale,x:x+v.width//v.scale]; cur[k]=cut
            if k in last: C[k+' n']+=1; C[k+' same']+=bool(last[k].shape==cut.shape and np.array_equal(last[k],cut)); 
            if k in last and last[k].shape==cut.shape: C[k+' changed permille']+=int(1000*(last[k]!=cut).any(-1).mean())
        for k,rects in (('inventory',[(inventory.FIRST[0]+c*36,inventory.FIRST[1]+r*34,32,32) for r in range(6) for c in range(5)]),('shop',[(x-42,126+i*40,199,36) for x in (46,276) for i in range(6)]),('player_shop',[(0,126+i*40,300,36) for i in range(6)])):
            if k in cur and k in last and cur[k].shape==last[k].shape:
                for x,y,w,h in rects: C[k+' parts']+=1; C[k+' parts same']+=np.array_equal(cur[k][y:y+h,x:x+w],last[k][y:y+h,x:x+w])
        last=cur
    print(n,dict(C),flush=True)

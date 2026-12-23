from __future__ import annotations
import cv2,time,glob,os,numpy as np,leafpeek,pickle
from leafpeek.engine import analysis,loop
from leafpeek.builtin import pointer as P, player_shop
from leafpeek import extend
cv2.setNumThreads(1)
c='/private/tmp/claude-501/s/859389100882/scratchpad/faster/areas.pkl'
if not os.path.exists(c):
    D=os.path.expanduser('~/LeafPeekData/browser-check/'); out={}
    s0=P.search
    for f in sorted(glob.glob(D+'20261205-21*/*.png'))+sorted(glob.glob(D+'20261206-10*/*.png'))+sorted(glob.glob(D+'player-shops-20261219-123426/*.png'))[::12]:
        got=[]; P.search=lambda a:(got.append(np.array(a)),s0(a))[1]
        analysis.analyse(cv2.imread(f),loop.BUILT_IN_EXTENSIONS,{},True,'windows' if 'player-shops' in f else 'crossover')
        for a in got: out.setdefault(a.shape[:2],[]).append(a)
    P.search=s0; pickle.dump(out,open(c,'wb'))
out=pickle.load(open(c,'rb'))
with extend._reading_as(True):
    for k,v in out.items():
        for hand in (False,True):
            w=[a for a in v if bool(P.search(a))==hand]
            if not w: continue
            b=[]
            for _ in range(5):
                t=time.perf_counter()
                for a in w: P.search(a)
                b.append((time.perf_counter()-t)/len(w)*1e3)
            print(leafpeek.__file__.split('/')[-3],k,'hand' if hand else 'none',len(w),round(min(b),2),'ms',hash(str([P.search(a) for a in w])))
    import cProfile,pstats
    a=out[(376,461)][3]; pr=cProfile.Profile(); pr.enable(); [P.search(a) for _ in range(10)]; pr.disable(); pstats.Stats(pr).sort_stats('tottime').print_stats(9)

from __future__ import annotations
import cProfile, pstats, collections
def prof(session, pngs, times=3):
    from leafpeek.engine import analysis
    np, cv2 = bench.np, bench.cv2
    px=[cv2.imdecode(np.frombuffer(b,np.uint8),1) for b in pngs]
    for p in px: session.now+=.5; session.frames.submit(p); session.engine.process(session.frames.next(session.stop))
    # by panel search and by reader, timed around each call
    c=bench.time.perf_counter; by=collections.Counter()
    oL,oR,oD,oA=analysis._locate,analysis._read,analysis.decided_start,bench.real
    def L(panel,p): t=c(); r=oL(panel,p); by['find '+panel.name]+=c()-t; return r
    def Rd(reader,*a): t=c(); r=oR(reader,*a); by['read '+reader.name]+=c()-t; return r
    def D(*a): t=c(); r=oD(*a); by['interface size (with its status bar searches)']+=c()-t; return r
    analysis._locate,analysis._read,analysis.decided_start=L,Rd,D
    tot=0
    for _ in range(times):
        for p in px: session.now+=.5; session.frames.submit(p); s=session.frames.next(session.stop); t=c(); session.engine.process(s); tot+=c()-t
    analysis._locate,analysis._read,analysis.decided_start=oL,oR,oD
    n=times*len(px); out=[f"total {tot/n*1e3:.0f} ms"]+[f"  {v/n*1e3:6.1f} {k}" for k,v in by.most_common(9)]
    pr=cProfile.Profile(); pr.enable()
    for p in px: session.now+=.5; session.frames.submit(p); session.engine.process(session.frames.next(session.stop))
    pr.disable(); st=pstats.Stats(pr)
    rows=sorted(((v[2],v[0],k) for k,v in st.stats.items()),reverse=True)[:9]
    out+=["  by function (own time):"]+[f"  {a/len(px)*1e3:6.1f} x{b//len(px)} {k[0].split('/')[-1]}:{k[2]}" for a,b,k in rows]
    return "\n".join(out)

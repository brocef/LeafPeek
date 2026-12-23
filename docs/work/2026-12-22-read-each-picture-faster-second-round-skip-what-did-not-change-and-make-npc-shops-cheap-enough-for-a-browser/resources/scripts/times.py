from __future__ import annotations
import json,sys,collections
import statistics as st
def kind(p):
    p=set(p)
    if 'status_bar' not in p: return 'nothing found'
    if 'descriptions' in p: return 'description (over a shop or inventory)'
    if 'player_shop' in p: return 'player shop'
    if 'shop' in p: return 'NPC shop'
    if 'inventory' in p: return 'inventory'
    return 'status bar only'
def q(v): v=sorted(v); return f"{st.median(v):6.0f} {v[min(len(v)-1,int(.95*len(v)))]:6.0f}"
fs=sys.argv[1:]; R=[json.load(open(f)) for f in fs]
G=collections.defaultdict(lambda:[[] for _ in fs]); H=collections.defaultdict(lambda:[[] for _ in fs]); U=collections.defaultdict(lambda:[[] for _ in fs])
for i,r in enumerate(R):
    for j in r:
        src=j['name'].split('/')[0]
        for n,x in enumerate(j['rows']):
            if n==0: continue   # the first of a session fills caches
            s=x['size']; s='1366' if s[0]==1366 else '2560' if s==[2560,1440] else None
            if s is None: continue
            k=(src,s,kind(x['panels'])); G[k][i].append(x['read']); U[(src,s,'')][i].append(x['unpack'])
            if 'read_halved' in x: H[k][i].append(x['read_halved'])
print('median p95 per file:',fs)
for k in sorted(G): print(f"{str(k):70} n={len(G[k][0]):4}", ' | '.join(q(v) for v in G[k] if v), ' halved before:' if H.get(k) and H[k][0] else '', ' | '.join(q(v) for v in H.get(k,[]) if v))
for k in sorted(U): print('unpack',k,' | '.join(q(v) for v in U[k]))

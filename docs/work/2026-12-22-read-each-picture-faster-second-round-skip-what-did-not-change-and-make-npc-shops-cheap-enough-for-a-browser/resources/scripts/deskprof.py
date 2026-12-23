from __future__ import annotations
import json,sys
import bench
exec(open('prof.py').read())
bench.cv2.setNumThreads(1)
jobs=json.load(open('jobs.json')); r=json.load(open('desk1.json')); files=[f for j in jobs for f in j['files']]
kind=lambda p:"description" if "descriptions" in p else "player shop" if "player_shop" in p else "NPC shop" if "shop" in p else "inventory" if "inventory" in p else "status bar" if p else None
sets={}; at=0
for j in r:
    for i,x in enumerate(j['rows']):
        k=kind(x['panels'])
        if k and j['name'].startswith('browser/') and x['size'][0]==2560: sets.setdefault(k,[]).append((at+i,'windows' if 'player-shops' in j['name'] else 'mac'))
    at+=len(j['rows'])
for k,v in sets.items():
    os_=v[len(v)//2][1]; w=[x for x in v if x[1]==os_]; ids=[w[int(f*len(w))][0] for f in (0,.2,.4,.6,.8)]
    print('==',k,len(v),os_); print(prof(bench.Session(True,os_),[open(files[i],'rb').read() for i in ids]))

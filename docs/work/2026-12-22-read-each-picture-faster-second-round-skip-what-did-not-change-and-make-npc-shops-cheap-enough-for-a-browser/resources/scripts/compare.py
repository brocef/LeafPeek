from __future__ import annotations
import json,sys,collections,re
a,b=[json.load(open(p)) for p in sys.argv[1:3]]
T=collections.Counter(); diffs=collections.Counter()
for ja,jb in zip(a,b):
    assert ja['name']==jb['name']; C=collections.Counter()
    if len(ja['rows'])!=len(jb['rows']): C['LENGTH']+=1
    for i,(x,y) in enumerate(zip(ja['rows'],jb['rows'])):
        assert x['size']==y['size']; C['pictures']+=1
        C['areas '+('same' if x['areas']==y['areas'] else 'DIFF')]+=1
        C['events '+('same' if x['events']==y['events'] else 'DIFF')]+=1; C['events n']+=len(x['events'])
        for n in x['accepted'].keys()|y['accepted'].keys(): C['accepted '+('same' if x['accepted'].get(n)==y['accepted'].get(n) else 'DIFF')]+=1
        for n in x['values'].keys()|y['values'].keys():
            p,q=x['values'].get(n),y['values'].get(n); same=p==q; C['values '+('same' if same else 'DIFF')]+=1
            if p[0]: C['given '+('same' if same else 'DIFF')]+=1
            if not same: diffs[(ja['name'],n,p[1] if not p[0] else 'value',q[1] if not q[0] else 'value')]+=1
    T.update(C); print(ja['name'],{k:v for k,v in C.items() if 'DIFF' in k or k=='pictures' or k=='LENGTH'})
print(dict(sorted(T.items())))
for k,v in diffs.most_common(40): print(v,k)

from __future__ import annotations
import glob,json,os,pathlib
from leafpeek.frames import recording
from leafpeek.engine.inputs import system_of
D=os.path.expanduser('~/LeafPeekData/'); jobs=[]
B=D+'browser-check/'
for d in sorted(glob.glob(B+'2026*'))+sorted(glob.glob(B+'player-shops-*')):
    f=sorted(glob.glob(d+'/*.png'))
    about=json.loads(open(d+'/pictures.jsonl').readline())['about'] if os.path.exists(d+'/pictures.jsonl') else json.load(open(f[0][:-3]+'json'))
    jobs.append(dict(name='browser/'+os.path.basename(d),browser=True,computer=system_of(about['browser']),learn=False,files=f))
# recordings: the game's own pixels
for n,step in {'sweatbottom-shop':1,'own-shop-open':1,'gameplay-2026-12-03':8,'map-change-1':1,'gains-bright':6,'auto-new-level-digit-20261211-113610':2,'auto-session-20261204-105026':12,'gains-2560':2,'auto-level-up-20261207-101840':2,'sizes-lg-2026-12-03':6}.items():
    p=pathlib.Path(D+'recordings/'+n); es=[e for e in recording.read_entries(p) if e['type']=='frame' and 'file' in e][::step]
    if es: jobs.append(dict(name='native/'+n,browser=False,computer='mac',learn=True,files=[str(p/e['file']) for e in es]))
caps=[]
for p in sorted(glob.glob(D+'recordings/capture-*')+glob.glob(D+'recordings/report-item-*')):
    p=pathlib.Path(p); caps+=[str(p/e['file']) for e in recording.read_entries(p) if e['type']=='frame' and 'file' in e]
jobs.append(dict(name='native/captures',browser=False,computer='mac',learn=True,files=caps))
json.dump(jobs,open('jobs.json','w')); print([(j['name'],j['computer'],len(j['files'])) for j in jobs], sum(len(j['files']) for j in jobs))

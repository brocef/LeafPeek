from __future__ import annotations
import json,os,sys,time
import bench
jobs=json.load(open(os.environ.get("JOBS","jobs.json"))); out=[]; t=time.time(); print(bench.versions(),os.getloadavg(),flush=True)
if len(sys.argv)>2: bench.cv2.setNumThreads(int(sys.argv[2]))
for j in jobs:
    s=bench.Session(j['browser'],j['computer'],j['learn'],halved=True); rows=[]
    for f in j['files']: rows.append(s.picture(open(f,'rb').read()))
    out.append(dict(name=j['name'],rows=rows))
json.dump(out,open(sys.argv[1],'w')); print('seconds',round(time.time()-t),os.getloadavg())

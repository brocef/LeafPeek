from __future__ import annotations
import zipfile,os,sys
W=os.environ.get('SRC') or '/Users/brian/Projects/LeafPeek/.claude/worktrees/browser-reader/'
def pack(out,skip):
    n=0
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for d,ds,fs in os.walk(W+'leafpeek'):
            ds[:]=[x for x in ds if x!='__pycache__']
            for f in fs:
                p=os.path.join(d,f); r=os.path.relpath(p,W)
                if any(r.startswith(s) for s in skip): continue
                z.write(p,r); n+=1
    print(out,n,os.path.getsize(out))
pack('../whole.zip',())
pack(os.environ.get('OUT','../leafpeek.zip'),('leafpeek/host/web/','leafpeek/tools/','leafpeek/devtools/','leafpeek/platform/win/','leafpeek/platform/mac/'))

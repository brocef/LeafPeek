"""The measurement of 2026-12-27 as it was run: how the time splits between compiled libraries and Python. It ran from a folder outside the repository, beside copies of tools/browser_reading/page.html and worker.js."""

from __future__ import annotations

import sys, json, tempfile, statistics
from pathlib import Path
R=Path(sys.argv[1])  # the root of LeafPeek
S=Path(__file__).parent
sys.path[:0]=[str(R),str(R/"tools")]
import build_reader, compare_reader, cv2
from browser_reading import chromium
from leafpeek.frames import data  # noqa: E402
import importlib.util
spec=importlib.util.spec_from_file_location("mine",S/"reading.py"); mine=importlib.util.module_from_spec(spec); spec.loader.exec_module(mine)
cv2.setNumThreads(1)
chromium.HERE=S
version,files=build_reader.make(build_reader.TREE,build_reader.tracked(build_reader.TREE),build_reader.the_list(),build_reader.downloads_folder())
sets=compare_reader.kept_pictures(data.leafpeek_folder())
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, chromium.Browser(chromium.program(),version,files,Path(d)/"p") as b:
    for kept in sets[:2]:
        pics=kept.pictures; k=max(1,len(pics)//5//12); chunk=[]
        for start in range(0,len(pics),max(12,len(pics)//5)): chunk+=pics[start:start+12]   # runs of 12 that follow each other
        chunk=chunk[:60]; rows={"desktop":[],"browser":[]}; folder=None
        for path,computer in chunk:
            how=json.dumps({"new":path.parent!=folder,"browser":kept.browser,"computer":computer}); folder=path.parent; png=path.read_bytes()
            rows["desktop"].append(json.loads(mine.answer(png,how)))
            b._pictures.put((png,how)); rows["browser"].append(json.loads(b._answer()))
        print(kept.name,len(chunk),"pictures")
        for who,r in rows.items():
            m=[1000*sum(c)/len(r) for c in zip(*r)]
            print(f"  {who}: {m[0]:.0f} ms a picture (median {1000*statistics.median(x[0] for x in r):.0f}); profiled: OpenCV {m[1]:.0f}, NumPy {m[2]:.0f}, other built-ins {m[3]:.0f}, Python's own lines {m[4]:.0f}")
        b._pictures.put((png,json.dumps({"top":1}))); print("  browser, all ms by step so far:",json.loads(b._answer())); print("  desktop:",json.loads(mine.answer(png,json.dumps({"top":1}))))

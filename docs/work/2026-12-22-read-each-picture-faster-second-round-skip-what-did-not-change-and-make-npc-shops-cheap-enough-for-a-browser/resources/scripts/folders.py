"""python folders.py FOLDER...: writes seqs.json, one sequence for each folder of kept browser pictures (`leafpeek browser-check`), in their order."""
from __future__ import annotations
import json, pathlib, sys
from leafpeek.engine.inputs import system_of
seqs = []
for folder in map(pathlib.Path, sys.argv[1:]):
    about = json.loads(open(folder / "pictures.jsonl", encoding="utf-8").readline())["about"]
    seqs.append(dict(name=folder.name, browser=True, computer=system_of(about["browser"]), learn=False, files=[str(f) for f in sorted(folder.glob("*.png"))]))
json.dump(seqs, open("seqs.json", "w")); print([(s["name"], s["computer"], len(s["files"])) for s in seqs])

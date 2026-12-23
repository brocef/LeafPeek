"""Makes pictures as a Mac's Chrome sends them from recordings' own (tests/chrome_like.py), into ../made/ (whole frames: never commit), and writes
seqs.json: the sequences the times are taken over."""
from __future__ import annotations
import json, os, pathlib, sys
import cv2
sys.path.insert(0, os.environ["TESTS"])
from chrome_like import chrome_like
from leafpeek.frames import recording
D = pathlib.Path(os.path.expanduser("~/LeafPeekData/recordings")); M = pathlib.Path(__file__).resolve().parent.parent / "made"
jobs = {j["name"]: j for j in json.load(open("jobs-all.json"))}
def made(name, start, stop):
    files = [e["file"] for e in recording.read_entries(D / name) if e["type"] == "frame" and "file" in e][start:stop]; out = []
    (M / name).mkdir(parents=True, exist_ok=True)
    for f in files:
        to = M / name / pathlib.Path(f).name; out.append(str(to))
        if not to.exists(): cv2.imwrite(str(to), chrome_like(cv2.imread(str(D / name / f))), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return out
seqs = [dict(name="real, Windows: player shops, 400", browser=True, computer="windows", learn=False, files=jobs["browser/player-shops-20261219-123426"]["files"]),
        dict(name="real, Windows: player shops, 88", browser=True, computer="windows", learn=False, files=jobs["browser/player-shops-20261219-123316"]["files"]),
        dict(name="real, Mac: NPC shop, 9", browser=True, computer="mac", learn=False, files=jobs["browser/20261205-211038"]["files"]),
        dict(name="real, Mac: NPC shop, 7", browser=True, computer="mac", learn=False, files=jobs["browser/20261206-101629"]["files"]),
        dict(name="made, Mac: session", browser=True, computer="mac", learn=False, files=made("auto-session-20261204-105026", *map(int, sys.argv[1:3]))),
        dict(name="made, Mac: gains", browser=True, computer="mac", learn=False, files=made("gains-2560", 0, 60))]
json.dump(seqs, open("seqs.json", "w")); print([(s["name"], len(s["files"])) for s in seqs])

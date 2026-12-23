"""Writes the proof's sets (run with the OLD code): set1 the kept pictures, also by the browser's rules; set2 whole recordings; set3 jumps, twice, reversed, shuffled; set4 single pixels changed."""
from __future__ import annotations
import json, os, pathlib, random
import cv2, leafpeek
from leafpeek.engine import analysis, loop
from leafpeek.frames import recording
jobs = json.load(open("jobs-all.json")); D = pathlib.Path(os.path.expanduser("~/LeafPeekData/recordings")); R = random.Random(20261222)
def one(name, browser, computer, learn, files): return dict(name=name, browser=browser, computer=computer, learn=learn, pictures=[f if isinstance(f, list) else [f, None] for f in files])
set1 = [one(j["name"], j["browser"], j["computer"], j["learn"], j["files"]) for j in jobs]
set1 += [one(j["name"] + " by the browser's rules", True, "mac", False, j["files"]) for j in jobs if not j["browser"]]
set2 = []
for n in ("sweatbottom-shop", "auto-session-20261204-105026", "gameplay-2026-12-03"):
    files = [str(D / n / e["file"]) for e in recording.read_entries(D / n) if e["type"] == "frame" and "file" in e]
    set2.append(one(n, False, "mac", True, files))
    if n != "gameplay-2026-12-03": set2.append(one(n + " by the browser's rules", True, "mac", False, files))
set2 += [one(j["name"], True, "windows", False, j["files"]) for j in jobs if j["name"].endswith("123426")]
set3 = []
for browser, computer in ((True, "windows"), (True, "mac"), (False, "mac")):
    files = [f for j in jobs if j["browser"] == browser and (not browser or j["computer"] == computer) for f in j["files"]]
    if computer == "mac": files = files[::1 if browser else 4] + ([f for j in jobs if not j["browser"] for f in j["files"]][::12] if browser else [])
    else: files = files[::3]
    mixed = files + files; R.shuffle(mixed); who = f"{computer}, {'browser' if browser else 'exact'}: "
    set3 += [one(who + "each twice", browser, computer, False, [f for f in files for _ in (0, 1)]), one(who + "reversed", browser, computer, False, files[::-1]), one(who + "shuffled", browser, computer, False, mixed)]
set4 = []
def changed(name, browser, computer, files, times):
    out = []
    for f in files:
        px = cv2.imread(f); A = {}; analysis.analyse(px, loop.BUILT_IN_EXTENSIONS, A, browser, "windows" if computer == "windows" else "crossover")
        out.append([f, None])
        for k in ("inventory", "shop", "player_shop"):
            a = A.get(k)
            if a is None: continue
            for n in range(times):
                y, x = a.y + R.randrange(a.height), a.x + R.randrange(a.width)
                if 0 <= y < px.shape[0] and 0 <= x < px.shape[1]:
                    out.append([f, [y, x, R.choice((1, 4, 16, 64, 255))]])
                    if n % 4 == 3: out.append([f, None])
    set4.append(one(name, browser, computer, False, out))
def take(name, step): return [f for j in jobs if j["name"] == name for f in j["files"]][::step]
changed("windows browser, player shops", True, "windows", take("browser/player-shops-20261219-123426", 40), 60)
changed("mac browser, NPC shop", True, "mac", take("browser/20261205-211038", 2), 100)
changed("mac browser, inventory", True, "mac", take("browser/20261206-105303", 1) + take("browser/20261206-105314", 1), 80)
changed("exact, NPC shop and more", False, "mac", take("native/sweatbottom-shop", 10), 60)
changed("exact, inventory and more", False, "mac", take("native/auto-session-20261204-105026", 8), 60)
changed("exact, captures (player shop, inventory)", False, "mac", take("native/captures", 1)[35:], 40)
for n, s in enumerate((set1, set2, set3, set4), 1):
    json.dump(s, open(f"set{n}.json", "w")); print(n, [(j["name"], len(j["pictures"])) for j in s], sum(len(j["pictures"]) for j in s))

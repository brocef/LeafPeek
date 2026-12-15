"""Measurement for this work item: read every recorded frame's NPC shop in ~/LeafPeekData/recordings (read only; nothing is written
there) and write each read row (recording, frame, side, row, tab, name as read, ID, the slot's fingerprint at the inventory's cut)
to the JSON file named as the first argument. Run with the repository on PYTHONPATH, before and after the change, and compare."""
from __future__ import annotations
import json, sys
from collections import Counter
from pathlib import Path
import cv2
from leafpeek.builtin import shop, slots
from leafpeek.engine.analysis import analyse, interface, corner
from leafpeek.tables import items

ROOT = Path.home() / "LeafPeekData" / "recordings"
out = []
frames_with_shop = Counter()
for rec in sorted(ROOT.iterdir()):
    for f in sorted((rec / "frames").glob("*.png")):
        pixels = cv2.imread(str(f))
        if pixels is None:
            continue
        areas = {}
        reading = analyse(pixels, [shop.EXTENSION], areas)["shop"]
        value = reading.value
        if value is None:
            continue
        frames_with_shop[rec.name] += 1
        area = areas["shop"]
        pic = interface(pixels, area)
        x0, y0 = corner(area)
        window = pic[y0:y0 + 376, x0:x0 + 461]
        for side, rows in (("stock", value.stock), ("own", value.own)):
            among = items.in_tab(value.own_tab) if side == "own" else None
            for row, item in enumerate(rows):
                if item is None:
                    continue
                l, t = item.place[0] + 2, item.place[1] + 2
                fp = slots.fingerprint(window[t:t + 32, l:l + 32])
                out.append({"rec": rec.name, "frame": f.name, "side": side, "row": row, "tab": value.own_tab, "buy_back": value.buy_back,
                            "name": item.name, "id": item.id, "fp": fp,
                            "named": bool(items.named(item.name, among))})
print(json.dumps(dict(frames_with_shop)), file=sys.stderr)
Path(sys.argv[1]).write_text(json.dumps(out))

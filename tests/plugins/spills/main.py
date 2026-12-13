"""Draws made-up text from the game in a part that cannot be drawn. Which part depends on the folder it is copied to (`spills_<part>`)."""

from __future__ import annotations

import json
import os
import sys

SELLER = os.environ.get("LEAFPEEK_TEST_SENTINEL", "Zqx Sentinel Seller")
wrong = {
    "colour": {"shapes": [{"shape": "box", "x": 0, "y": 0, "width": 1, "height": 1, "colour": SELLER}], "panel": []},
    "shape": {"shapes": [{"shape": SELLER, "x": 0}], "panel": []},
    "text": {"shapes": [], "panel": [{"colour": "#ffffff", "parts": [{"text": [SELLER]}]}]},
    "key": {"shapes": [{"shape": "text", "x": 0, "y": 0, "text": "x", SELLER: 1}], "panel": []},
    "row": {"shapes": [], "panel": [{"colour": SELLER, "parts": []}]},
}[os.path.basename(os.getcwd()).split("_", 1)[1]]
for line in sys.stdin:
    if json.loads(line)["type"] == "state":
        print(json.dumps({"type": "draw", **wrong}), flush=True)

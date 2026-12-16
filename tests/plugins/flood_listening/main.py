"""On each message from the host it writes 5,000 tiny drawings (far more than the host reads between two steps, and than a
pipe holds, so it waits on a full pipe), then reads the next. On `goodbye` it writes a `goodbye` file in its data folder,
standing for a plugin's own saving, and stops with exit code 0."""

from __future__ import annotations

import json
import pathlib
import sys

TINY = '{"type": "draw", "shapes": [], "panel": []}\n'
folder = None
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "hello":
        folder = pathlib.Path(message["data_folder"])
    if message["type"] == "goodbye":
        (folder / "goodbye").write_text("saved", encoding="utf-8")
        break
    for _ in range(5_000):
        sys.stdout.write(TINY)
    sys.stdout.flush()
sys.exit(0)

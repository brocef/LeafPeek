"""Writes a drawing when the `mode` file in its data folder changes: `burst` gives 500 stale drawings and then the newest, in one
write; any other mode gives one drawing that says it. Otherwise it writes nothing, so it does not answer every step."""

from __future__ import annotations

import json
import pathlib
import sys


def drawing(text: str) -> str:
    return json.dumps({"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": text}]})


folder, last = None, None
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "goodbye":
        break
    if message["type"] == "hello":
        folder = pathlib.Path(message["data_folder"])
    mode_file = folder / "mode"
    mode = mode_file.read_text(encoding="utf-8") if mode_file.exists() else "quiet"
    if mode == last:
        continue
    last = mode
    if mode == "burst":
        sys.stdout.write("".join(drawing(f"stale {n}") + "\n" for n in range(1, 501)) + drawing("newest") + "\n")
    else:
        sys.stdout.write(drawing(mode) + "\n")
    sys.stdout.flush()

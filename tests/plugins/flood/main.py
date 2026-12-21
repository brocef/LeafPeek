"""Writes drawings without end. It ends when the host says goodbye or closes its standard input, so that a test that is not about
a plugin that will not end does not wait out PATIENCE."""

from __future__ import annotations

import json
import os
import sys
import threading


def ends() -> None:
    for line in sys.stdin:
        if json.loads(line).get("type") == "goodbye":
            break
    os._exit(0)


threading.Thread(target=ends, daemon=True).start()
while True:
    print('{"type": "draw", "shapes": [], "panel": []}', flush=True)

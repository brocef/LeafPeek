"""Asks the host to collect for the task `t` once, without the plugin kit, and writes down what it is told."""

from __future__ import annotations

import json
import sys
from pathlib import Path

hello = json.loads(sys.stdin.readline())
folder = Path(hello["data_folder"])
(folder / "hello.json").write_text(json.dumps(hello), encoding="utf-8")
asked = False
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "state" and not asked:
        asked = True
        print(json.dumps({"type": "collect", "task": "t", "kind": "capture", "amount": 1}), flush=True)
        print(json.dumps({"type": "collect", "task": "t", "kind": "capture", "amount": 1}), flush=True)
    elif message["type"] == "collected":
        with open(folder / "collected.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps(message) + "\n")
    elif message["type"] == "goodbye":
        break

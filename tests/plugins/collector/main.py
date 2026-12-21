"""Asks the host to collect for the task `t` once, without the plugin kit, and writes down what it is told. After its two
requests it sends a line of a type the host ignores, and on the first state after them it makes the file `after_asking`: the
tests' markers that the host has read both requests, and that any answer to them would have arrived."""

from __future__ import annotations

import json
import sys
from pathlib import Path

hello = json.loads(sys.stdin.readline())
folder = Path(hello["data_folder"])
(folder / "hello.json.new").write_text(json.dumps(hello), encoding="utf-8")
(folder / "hello.json.new").replace(folder / "hello.json")  # so that a test that sees the file never reads half of it
asked = marked = False
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "state" and asked and not marked:
        marked = True
        (folder / "after_asking").write_text("", encoding="utf-8")
    if message["type"] == "state" and not asked:
        asked = True
        print(json.dumps({"type": "collect", "task": "t", "kind": "capture", "amount": 1}), flush=True)
        print(json.dumps({"type": "collect", "task": "t", "kind": "capture", "amount": 1}), flush=True)
        print(json.dumps({"type": "marker"}), flush=True)
    elif message["type"] == "collected":
        with open(folder / "collected.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps(message) + "\n")
    elif message["type"] == "goodbye":
        break

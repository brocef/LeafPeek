"""Writes, before importing anything else, the OpenBLAS thread setting it was started with and whether NumPy is already
loaded, to `seen.json` in its own folder; then waits for its input to end."""

from __future__ import annotations

import os
import sys

seen = [os.environ.get("OPENBLAS_NUM_THREADS"), "numpy" in sys.modules]

import json  # noqa: E402

with open("seen.json.new", "w", encoding="utf-8") as file:
    json.dump(seen, file)
os.replace("seen.json.new", "seen.json")
for _ in sys.stdin:
    pass

from __future__ import annotations

import sys

print("about to fail", file=sys.stderr, flush=True)
raise RuntimeError("it fails on purpose")

from __future__ import annotations

import sys
for line in sys.stdin:
    print("{\"type\": \"draw\", \"shapes\": [{\"shape\": \"box\", \"x\": \"far\"}], \"panel\": []}\nnot json\n[]", flush=True)

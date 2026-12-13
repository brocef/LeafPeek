from __future__ import annotations

import subprocess
import sys

# A program of its own that keeps this one's standard error open for a while after this one has crashed.
subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)"])
print("about to fail", file=sys.stderr, flush=True)
raise SystemExit(4)

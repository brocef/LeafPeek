"""Like `orphans`, but its program starts in a session of its own, so it is not in this plugin's process group and the host never
signals it. That program writes "child still here" on the plugin's standard error every 0.1 seconds and ends by itself after 5
seconds. The plugin crashes with exit code 4 on the click `crash` and ends politely on `goodbye`;
it ends by itself after 30 seconds."""

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

watchdog = threading.Timer(30, os._exit, (0,))  # ends by itself, even if the host never closes its standard input
watchdog.daemon = True  # so that it does not hold up an earlier end
watchdog.start()

CHILD = """
import os, sys, time
from pathlib import Path
end = time.monotonic() + 5
folder = Path(sys.argv[1])
(folder / "pids.tmp").write_text(str(os.getpid()))
(folder / "pids.tmp").replace(folder / "pids")
while time.monotonic() < end:
    print("child still here", file=sys.stderr, flush=True)
    time.sleep(0.1)
"""

hello = json.loads(sys.stdin.readline())
folder = Path(hello["data_folder"])
subprocess.Popen([sys.executable, "-c", CHILD, str(folder)], start_new_session=True)
end = time.monotonic() + 5
while not (folder / "pids").exists() and time.monotonic() < end:
    time.sleep(0.01)
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "goodbye":
        raise SystemExit(0)
    if message["type"] == "click" and message.get("id") == "crash":
        print("about to fail", file=sys.stderr, flush=True)
        raise SystemExit(4)

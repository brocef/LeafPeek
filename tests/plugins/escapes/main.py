"""Like `orphans`, but its program leaves this plugin's group on purpose (a session of its own on POSIX; on Windows, out of the
job with CREATE_BREAKAWAY_FROM_JOB, and with a hidden console of its own, CREATE_NO_WINDOW, as docs/plugins.md tells), so the host never ends it.
Its streams are given as docs/plugins.md tells: no input, and its output and errors on the plugin's standard error. That program
writes "child still here" on the plugin's standard error every 0.1 seconds, counts the lines in the file `written` in the plugin's
data folder, and ends by itself after 30 seconds, or once the test makes the file `stop` there. The plugin crashes with exit code 4
on the click `crash` and ends politely on `goodbye`;
it ends by itself after 30 seconds."""

from __future__ import annotations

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
end = time.monotonic() + 30
folder = Path(sys.argv[1])
(folder / "pids.tmp").write_text(str(os.getpid()))
(folder / "pids.tmp").replace(folder / "pids")
written = 0
while time.monotonic() < end and not (folder / "stop").exists():
    print("child still here", file=sys.stderr, flush=True)
    written += 1
    try:
        (folder / "written.tmp").write_text(str(written))
        (folder / "written.tmp").replace(folder / "written")
    except OSError:  # on Windows, while the test reads the file; the next line counts again
        pass
    time.sleep(0.1)
"""

hello = json.loads(sys.stdin.readline())
folder = Path(hello["data_folder"])
leave = {"creationflags": subprocess.CREATE_BREAKAWAY_FROM_JOB | subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
subprocess.Popen([sys.executable, "-c", CHILD, str(folder)], stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr, **leave)
end = time.monotonic() + 30
while not (folder / "pids").exists() and time.monotonic() < end:
    time.sleep(0.01)
for line in sys.stdin:
    message = json.loads(line)
    if message["type"] == "goodbye":
        raise SystemExit(0)
    if message["type"] == "click" and message.get("id") == "crash":
        print("about to fail", file=sys.stderr, flush=True)
        raise SystemExit(4)

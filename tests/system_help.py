"""Helpers the tests need that differ by system (spec decisions 3 and 5 of "LeafPeek's tests pass on Windows").

`alive` exists only for programs the tests themselves started, known by the number they wrote in a file: LeafPeek's own
`Child.running()` answers for programs LeafPeek started. It is not in leafpeek/, because a framework function that asks about any
process by number is what the rules of design section 2 keep out. This is the one file under tests/ that may use `os.kill`.
"""

from __future__ import annotations

import os
import subprocess


def alive(pid: int) -> bool:
    """Whether the process with this number still runs. On POSIX it is only asked, never signalled (signal 0). On Windows signal 0
    would be Ctrl+C to the whole console, so `tasklist` is asked instead; every program the tests start this way is Python, so a
    number Windows has since given to another program reads as not running."""
    if os.name == "nt":
        listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq python.exe", "/FO", "CSV", "/NH"],
                                capture_output=True, timeout=30).stdout.decode("utf-8", "replace")
        return f'"{pid}"' in listed
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # it runs, as another user
        return True
    return True

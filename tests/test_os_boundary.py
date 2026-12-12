"""Operating-system-specific code lives in leafpeek/platform/ (the owner's rule, 2026-12-12; design section 5).

Everything outside leafpeek/platform/ reaches the operating system through the interfaces there, so that each system has
one implementation of each and no branches spread through the code. This test fails when code outside leafpeek/platform/
asks which system it runs on or uses a system-specific call, and also when an allowed site below goes away, so that the
list is kept exact.

ALLOWED holds the sites that existed when the rule was made. The parts of the Windows milestone that move them behind
platform interfaces empty it: leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows
(child processes, graceful stop, recording.py using platform.here()) and .../2026-12-12-overlay-and-leafpeek-run-on-windows
(opening a file, describing the system). Do not add to it: add an interface in leafpeek/platform/ instead.
"""

import re
from collections import Counter
from pathlib import Path

LEAFPEEK = Path(__file__).resolve().parent.parent / "leafpeek"

PATTERNS = {
    "sys.platform": re.compile(r"\bsys\.platform\b"),
    "platform.system()": re.compile(r"(?<![A-Za-z0-9_])_*platform\.system\("),  # also `_platform.system(`
    "os.killpg": re.compile(r"\bos\.killpg\b"),
    "signal.SIG*": re.compile(r"\bsignal\.(SIG[A-Z_]*|pthread_kill)\b"),  # POSIX signals; Windows has only a few, delivered differently
    "start_new_session": re.compile(r"\bstart_new_session\b"),  # a POSIX process group
    "ctypes": re.compile(r"^\s*(import ctypes|from ctypes\b)|\bctypes\.\w"),
}

# (file under leafpeek/, what it uses): how many lines use it.
ALLOWED = {
    ("desktop.py", "sys.platform"): 1,  # opening a file or folder: part 3
    ("frames/recording.py", "platform.system()"): 1,  # the header's platform, to become platform.here(): part 2
    ("host/logs.py", "sys.platform"): 1,  # describing the system in the log: part 3
    ("host/plugins.py", "os.killpg"): 1,  # ending a plugin and what it started: part 2 (a job object on Windows)
    ("host/plugins.py", "signal.SIG*"): 1,
    ("host/plugins.py", "start_new_session"): 1,
    ("host/process.py", "signal.SIG*"): 4,  # stopping cleanly: part 2
    ("tools/browser_app.py", "signal.SIG*"): 3,
    ("tools/browser_share.py", "signal.SIG*"): 1,
}


def sites(root=LEAFPEEK):
    found = Counter()
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if relative.startswith("platform/"):
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            for name, pattern in PATTERNS.items():
                if pattern.search(line):
                    found[(relative, name)] += 1
    return found


def test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list():
    found = sites()
    new = {site: count for site, count in found.items() if count > ALLOWED.get(site, 0)}
    assert not new, f"system-specific code outside leafpeek/platform/ (add an interface there instead): {new}"


def test_the_list_holds_only_sites_that_still_exist():
    found = sites()
    gone = {site: count for site, count in ALLOWED.items() if found.get(site, 0) < count}
    assert not gone, f"these sites were moved or removed; lower or remove them in ALLOWED: {gone}"


def test_a_new_site_is_found(tmp_path):
    (tmp_path / "host").mkdir()
    (tmp_path / "host" / "new.py").write_text("import sys\nif sys.platform == 'win32':\n    import ctypes\n", encoding="utf-8")
    (tmp_path / "platform").mkdir()
    (tmp_path / "platform" / "ok.py").write_text("import ctypes\nimport sys\nsys.platform\n", encoding="utf-8")
    assert sites(tmp_path) == Counter({("host/new.py", "sys.platform"): 1, ("host/new.py", "ctypes"): 1})

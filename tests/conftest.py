"""Shared test helpers, and what keeps the tests away from the owner's files and the internet.

Three guards are in place for the whole session, whichever test or thread acts:
- `keeping._change`, the one function the limits delete and rename through, refuses any path outside pytest's base temporary
  folder (`_guard`);
- any write, new folder, rename or deletion that the test process itself makes, through Python or `cv2.imwrite`, is refused in
  the owner's LeafPeek and data folders, and anywhere in the home folder outside the repository (`pytest_configure`);
- any connection to an address that is not this computer's own, and any lookup of another computer's name (`_check_network`).
  Programs the tests start are not watched, but what they download over http and https goes to a closed port on this computer
  (`_without_internet`). Not refused: `send` on a UDP socket after its `connect`, which Python does not report; and in those
  programs, whatever does not read the proxy settings of the environment, such as a socket of their own or a name's lookup.
A refusal raises `OwnerDataTouched` or `InternetTouched` before anything changes or is sent. Removing or renaming a symbolic link is checked where the link is,
not where it points. Not checked: writes through a folder handle (os.open with dir_fd) and changes through a file already open
(fchmod, fchown, futimes). Every thread a test starts is joined when it ends, and every thread left is joined after the last test,
so that a refusal, or a thread that does not end, fails that test or the whole run; threads that Python's threading module did not
start cannot be joined and are passed over.
"""

from __future__ import annotations

import contextlib
import ipaddress
import ntpath
import os
import shutil
import socket
import socketserver
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.frames import data, keeping
from leafpeek.platform.base import Frame, GameWindow, Rect, Size


# How often, in seconds, a server a test starts in its own process looks whether it was asked to stop. Python's own default is
# 0.5, so each `shutdown()` took up to half a second, and about 130 tests make one. This changes only how soon a stop is noticed:
# a connection ends the wait at once, whatever the number, so requests are answered as before. Only the default changes, so a
# `poll_interval` that a caller gives is used as given. Programs the tests start are not affected.
STOP_LOOK = 0.02
socketserver.BaseServer.serve_forever.__defaults__ = (STOP_LOOK,)


def make_window(width=32, height=24, id=7):
    return GameWindow(id=id, owner="wine", title="MapleStory", screen=Rect(100, 50, width, height), drawing=Size(width, height))


def make_frame(seed=0, width=32, height=24, at=None, window=None):
    """A frame of random pixels; `at` is a monotonic clock reading, as real frames carry (default: now)."""
    rng = np.random.default_rng(seed)
    pixels = rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    return Frame(pixels=pixels, time=time.monotonic() if at is None else at, window=window or make_window(width, height))


@pytest.fixture
def data_folder(tmp_path, monkeypatch):
    """The temporary data folder every test without the `owner_data` marker already has (see `_temporary_data_folder`)."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    return tmp_path / "data"


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    """A home folder of the test's own, made: `HOME` for POSIX and `USERPROFILE` for Windows (`Path.home()` reads the one its
    system uses and ignores the other), so that "~" never means the real home folder."""
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    return home


@pytest.fixture(autouse=True)
def _temporary_data_folder(request, tmp_path, monkeypatch):
    """Every test reads and writes a temporary data folder, unless it is marked `owner_data` (it reads the owner's recordings).
    This is for reading only: what keeps the owner's files safe is the guard below, since a test can undo this."""
    if request.node.get_closest_marker("owner_data") is None:
        monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))


@pytest.fixture(autouse=True)
def _without_development_mode(monkeypatch):
    """No test runs in development mode because the shell that started pytest exports LEAFPEEK_DEVELOPMENT; a test that wants
    it sets it itself. Its name sorts after `_nothing_refused`, which pytest's order of these fixtures follows: like
    `_temporary_data_folder`, it must set up `monkeypatch` after that check, so that what a test replaces is put back before it."""
    monkeypatch.delenv("LEAFPEEK_DEVELOPMENT", raising=False)


@pytest.fixture(autouse=True)
def _openblas_put_back():
    """Many tests call `leafpeek.cli.main` in pytest's own process, and `main` sets OPENBLAS_NUM_THREADS there (cli.py,
    `limit_threads`). Pytest's own NumPy was loaded long before, so it changes nothing here; but without this, a 1 left by one
    test would reach every later test and every program a test starts. Put back as found: its old value, or no variable. A
    plain fixture rather than `monkeypatch`, which records nothing when it removes a variable that is not set, so it would not
    remove a 1 that `main` set later."""
    found = os.environ.get("OPENBLAS_NUM_THREADS")
    yield
    if found is None:
        os.environ.pop("OPENBLAS_NUM_THREADS", None)
    else:
        os.environ["OPENBLAS_NUM_THREADS"] = found


class OwnerDataTouched(BaseException):
    """A change refused by the guard. Not an Exception, so that none of the code's own `except Exception` or `except OSError`
    handlers can swallow it."""


class InternetTouched(BaseException):
    """A connection or lookup refused by the guard. Not an Exception, for the same reason."""


REFUSED: list[str] = []  # everything the guards refused in this session, for the checks after each test and at the end
_reported = [0]  # how many of them a test has already failed for


class WaitMissed(BaseException):
    """A wait through `tests/waiting.py`'s `held` that reached its limit. Not an Exception, so that product code's own
    `except Exception` cannot swallow it on the thread it ran on."""


MISSED: list[str] = []  # every wait through `held` that reached its limit, for the same checks as REFUSED
_missed = [0]  # how many of them a test has already failed for


def _inside(path: str, base: str, paths=os.path) -> bool:
    r"""Whether `path` is `base` or inside it. Letter case is compared as the system does (on Windows `C:\Users` and
    `c:\users` are one folder). On Windows a path may be written `\\?\C:\...` (or `\\?\UNC\server\...` for `\\server\...`):
    that prefix is taken off first, so the guard is not passed by spelling a path that way. Paths on different drives
    cannot share a folder and are not inside one another. `paths` is `os.path`; a test gives `ntpath`."""
    path, base = paths.normcase(_plain(path, paths)), paths.normcase(_plain(base, paths))
    try:
        return paths.commonpath([path, base]) == base
    except ValueError:  # different drives
        return False


def _plain(path: str, paths=os.path) -> str:
    r"""A Windows path without its `\\?\` or `\\.\` prefix: `\\?\C:\x` is `C:\x`, and `\\?\UNC\server\x` (or `\\.\UNC\...`) is
    `\\server\x`. Other paths are returned as they are."""
    if paths.sep != "\\":  # not Windows paths
        return path
    text = path.replace("/", "\\")
    if text[:8].upper() in ("\\\\?\\UNC\\", "\\\\.\\UNC\\"):
        return "\\\\" + text[8:]
    if text.startswith("\\\\?\\") or text.startswith("\\\\.\\"):
        return text[4:]
    return path


# What the write guard protects, as real paths (symbolic links resolved), worked out once in pytest_configure.
OWNER: list[str] = []  # the owner's LeafPeek folder, ~/LeafPeekData, and the data folder the owner's core settings name
EXTRA: list[str] = []  # folders a test protects for its own check; treated like OWNER
HOME = ""  # the home folder: protected except for ALLOWED and __pycache__ folders
ALLOWED: list[str] = []  # the repository and pytest's base temporary folder


def owner_data_folder(leafpeek: Path) -> Path:
    """The data folder that the core's settings in `leafpeek` name, by the rules of `data.chosen_data_folder`, but without making
    it, and without fixing the answer for the whole process as `data.data_folder()` does."""
    from leafpeek.host.settings import read_values

    value = read_values(leafpeek / "settings" / "core.yaml").get("data_folder", "")
    if isinstance(value, str) and value and (value.startswith("~") or Path(value).expanduser().is_absolute()):
        return Path(value).expanduser()
    return leafpeek


def _protected(real: str) -> bool:
    if any(_inside(real, folder) for folder in OWNER + EXTRA):
        return True
    return bool(HOME) and _inside(real, HOME) and not any(_inside(real, folder) for folder in ALLOWED) and "__pycache__" not in Path(real).parts


def _real(path: str, itself: bool) -> str:
    """`path` with its symbolic links resolved. With `itself`, the last part is left as it is, for a change made to the name
    itself (removing or renaming a symbolic link changes the folder the link is in, not the file it points to)."""
    if itself:
        folder, name = os.path.split(path.rstrip(os.sep) or path)
        if name not in ("", ".", ".."):
            return os.path.join(os.path.realpath(folder), name)
    return os.path.realpath(path)


def refused(path, itself: bool = False) -> bool:
    """Whether the write guard refuses to let the tests change `path` (with `itself`, the name itself, not what it points to)."""
    return _protected(_real(os.fsdecode(os.fspath(path)), itself))


def _refuse(what: str, real: str) -> None:
    REFUSED.append(f"{what} {real}")
    raise OwnerDataTouched(f"the tests may not change {real} ({what})")


# How each path is checked: "through" a symbolic link at its end (the change reaches the file the link points to), the name
# "itself" (the change is to the folder entry: a link is removed, renamed or replaced, not followed), or "both", for the events
# whose arguments do not say whether the link is followed (os.chmod, os.chown and os.utime serve lchmod, lchown and
# follow_symlinks=False as well).
_THROUGH, _ITSELF, _BOTH = (False,), (True,), (True, False)

# The audit events that change the disk, with the place in their arguments of each path and of its folder handle (dir_fd), and
# how the path is checked. "open" and "sqlite3.connect" are read by hand, and checked through links, as cv2.imwrite is.
_CHANGES = {
    "os.mkdir": [(0, 2, _THROUGH)], "os.rename": [(0, 2, _ITSELF), (1, 3, _ITSELF)], "os.remove": [(0, 1, _ITSELF)],
    "os.rmdir": [(0, 1, _ITSELF)], "os.truncate": [(0, None, _THROUGH)], "os.symlink": [(1, 2, _ITSELF)],
    "os.link": [(0, 2, _THROUGH), (1, 3, _ITSELF)], "os.chmod": [(0, 2, _BOTH)], "os.chown": [(0, 3, _BOTH)],
    "os.chflags": [(0, None, _THROUGH)], "os.lchflags": [(0, None, _ITSELF)], "os.utime": [(0, 3, _BOTH)],
    "shutil.rmtree": [(0, 1, _BOTH)],
}
_WRITING = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


def _check(event: str, path, folder_handle=None, how=_THROUGH) -> None:
    if path is None or isinstance(path, int):  # an open file, not a path
        return
    path = os.fsdecode(os.fspath(path))
    if isinstance(folder_handle, int) and folder_handle >= 0 and not os.path.isabs(path):
        return  # a name inside a folder opened earlier (shutil.rmtree works so; its own event carried the whole path)
    for itself in how:
        real = _real(path, itself)
        if _protected(real):
            _refuse(event, real)


_LOOKUPS = {"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"}  # a name or an address first in their arguments
_SENDS = {"socket.connect", "socket.sendto", "socket.sendmsg", "socket.getnameinfo"}  # an address last in their arguments


def _own_address(host) -> bool:
    """Whether `host` is this computer: no name at all, `localhost`, its own name, or an address of its own. An address is its own
    when a socket can be bound to it, which asks nobody; a name is never looked up to find out."""
    if host is None:
        return True
    host = os.fsdecode(host) if isinstance(host, (bytes, bytearray)) else str(host)
    if host.lower() in ("", "localhost", socket.gethostname().lower()):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:  # another computer's name
        return False
    if address.is_loopback or address.is_unspecified:
        return True
    if address.is_multicast or host == "255.255.255.255":  # these can be bound to on some systems, and reach others
        return False
    try:
        with socket.socket(socket.AF_INET if address.version == 4 else socket.AF_INET6, socket.SOCK_DGRAM) as probe:
            probe.bind((host, 0))
    except OSError:
        return False
    return True


def _is_address(host) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def _check_network(event: str, args: tuple) -> None:
    """Refuses to reach another computer. A UDP socket's `connect` to an address sends nothing, so it stays allowed
    (`quiet_server.network_address` finds this computer's own address with it)."""
    if event in _LOOKUPS:
        host = args[0]
    else:
        address = args[-1]
        if not isinstance(address, tuple):  # none (an answer on a connection already made), or a local socket's file
            return
        host = address[0]
        if event == "socket.connect" and args[0].type == socket.SOCK_DGRAM and _is_address(host):
            return
    if not _own_address(host):
        REFUSED.append(f"{event} {host}")
        raise InternetTouched(f"the tests may not reach {host} ({event}): use a small server on this computer")


def _without_internet(environment) -> None:
    """Sends the http and https requests of every program the tests start to a closed port on this computer, where they fail at once,
    but for those to this computer itself. A person's own exceptions, which could let a request past, are replaced."""
    for name in ("http_proxy", "https_proxy"):
        environment[name] = environment[name.upper()] = CLOSED_PORT
    environment["no_proxy"] = environment["NO_PROXY"] = "localhost,127.0.0.1,::1"


CLOSED_PORT = "http://127.0.0.1:9"


def _audit(event: str, args: tuple) -> None:
    if event in _LOOKUPS or event in _SENDS:
        _check_network(event, args)
    elif event == "open":
        path, mode, flags = args
        if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & _WRITING):
            _check(event, path)
    elif event == "sqlite3.connect":
        name = args[0]
        if isinstance(name, (str, bytes)) or hasattr(name, "__fspath__"):
            name = os.fsdecode(os.fspath(name))
            if name not in ("", ":memory:"):
                _check(event, name[len("file:"):].split("?")[0] if name.startswith("file:") else name)
    elif event in _CHANGES:
        for at, handle, how in _CHANGES[event]:
            _check(event, args[at], None if handle is None else args[handle], how)


_installed = [False]
WINDOWS_TEMPORARY = ("Temp", "leafpeek-tests")  # under the system drive: where the tests write on Windows by default
OLD_RUN = 6 * 3600  # seconds after which what a run left in that folder is deleted: no run lasts nearly so long
OWN_RUN: list[str] = []  # the folder that this very process made there for its run, if it did; a worker uses the controller's
_session: list[pytest.Session] = []  # this process's, once its last test is over: its exit status can still change after that


def _temporary_folder(home: str, temporary: str, system_drive: str, nt: bool, paths=os.path) -> str | None:
    r"""The temporary folder the tests use: Python's own when it is outside the home folder (the person's setting, or the
    system's default); on Windows, where the default (`%LOCALAPPDATA%\Temp`) is always inside the home folder,
    `<system drive>\Temp\leafpeek-tests`; elsewhere None: a temporary folder inside the home folder is the person's own
    setting there, and is refused. `paths` is `os.path`; a test gives `ntpath` or `posixpath`."""
    if not _inside(temporary, home, paths):
        return temporary
    if nt:
        return ntpath.join(system_drive.rstrip("\\") + "\\", *WINDOWS_TEMPORARY)
    return None


def _delete_read_only(delete, path, error) -> None:
    """Windows refuses to delete a read-only file or folder, such as the objects of a Git repository a test made: the mark is taken away and it
    is tried once more. What still cannot be deleted is left. A link keeps its mark, since the change would reach what it names."""
    if isinstance(error, PermissionError) and delete in (os.unlink, os.remove, os.rmdir) and not os.path.islink(path):
        with contextlib.suppress(OSError):
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            delete(path)


def _leave_what_is_held(delete, path, error) -> None:
    """As `_delete_read_only`; what still cannot be deleted does not keep the rest."""
    with contextlib.suppress(OSError):
        _delete_read_only(delete, path, error)


def _clear_old_runs(folder: str, now: float, older_than: float = OLD_RUN) -> None:
    """Deletes what runs left in the temporary folder conftest chose itself, when it was last changed more than `older_than`
    seconds before `now`, so that files left by programs the tests started do not pile up. Each run writes in a folder of its
    own inside it (`run-*`), so a run going on at the same time, whose folder is new, is never touched. Called only for that
    folder, never for one the person set."""
    for entry in os.scandir(folder):
        try:
            if now - entry.stat(follow_symlinks=False).st_mtime <= older_than:
                continue
            if entry.is_dir(follow_symlinks=False):
                shutil.rmtree(entry.path, onexc=_delete_read_only)
            else:
                try:
                    os.remove(entry.path)
                except PermissionError as error:
                    _delete_read_only(os.remove, entry.path, error)
        except OSError:  # gone already, or still open in another program: left for a later run
            pass


@pytest.hookimpl(trylast=True)  # after pytest's own plugins, so that its base temporary folder is known
def pytest_configure(config):
    """Sets up the write and network guards, once, before any test is collected: an audit hook (Python's own report of each file
    opened for writing, folder made, rename, deletion, connection and lookup) and a `cv2.imwrite` that checks its path first, since it writes in C++ without
    an audit event. Neither is ever taken down."""
    global HOME
    if _installed[0]:
        return
    home = os.path.realpath(Path.home())
    temporary = os.path.realpath(tempfile.gettempdir())
    chosen = _temporary_folder(home, temporary, os.environ.get("SystemDrive", "C:"), os.name == "nt")
    if chosen is not None and chosen != temporary:
        try:
            os.makedirs(chosen, exist_ok=True)
            _clear_old_runs(chosen, time.time())
            chosen = tempfile.mkdtemp(prefix="run-", dir=chosen)  # this run's own: two runs at once never share files
            OWN_RUN.append(chosen)
        except OSError:
            chosen = None
        else:
            # Before pytest first asks for its base temporary folder, so that it and every program the tests start use it.
            tempfile.tempdir = chosen
            for name in ("TMPDIR", "TEMP", "TMP"):
                os.environ[name] = chosen
    if chosen is None:
        pytest.exit(f"Python's temporary folder {temporary} is inside the home folder {home}, where the tests may not write; "
                    "set TMPDIR to a folder outside it", returncode=pytest.ExitCode.USAGE_ERROR)
    leafpeek = data.leafpeek_folder()  # LEAFPEEK_DATA as it is before any test changes it
    for folder in (leafpeek, Path.home() / "LeafPeekData", owner_data_folder(leafpeek)):
        if os.path.realpath(folder) not in OWNER:
            OWNER.append(os.path.realpath(folder))
    HOME = home
    ALLOWED[:] = [os.path.realpath(Path(__file__).resolve().parent.parent), os.path.realpath(config._tmp_path_factory.getbasetemp())]
    _without_internet(os.environ)
    sys.addaudithook(_audit)
    real_imwrite = cv2.imwrite

    def imwrite(filename, *args, **kwargs):
        _check("cv2.imwrite", filename)
        return real_imwrite(filename, *args, **kwargs)

    imwrite.guard = True
    cv2.imwrite = imwrite
    _installed[0] = True


@pytest.fixture(scope="session", autouse=True)
def _guard(tmp_path_factory):
    """For the whole session, `keeping._change`, the one function the limit's code changes the disk through, refuses any path
    outside pytest's base temporary folder, whichever test or thread asks, and whatever LEAFPEEK_DATA says. (The write guard,
    for every other way of writing, is set up earlier, in pytest_configure.)"""
    base = os.path.realpath(tmp_path_factory.getbasetemp())
    real = keeping._change

    def guarded(action, folder, name, new_name=None):
        paths = [os.path.realpath(os.path.join(folder, name))] + ([os.path.realpath(os.path.join(folder, new_name))] if new_name is not None else [])
        outside = [p for p in paths if not _inside(p, base)]
        if outside:
            REFUSED.append(f"{action} {' to '.join(outside)}")
            raise OwnerDataTouched(f"the tests may not {action} outside their temporary folders: {', '.join(outside)}")
        return real(action, folder, name, new_name)

    guarded.guard = True
    keeping._change = guarded
    # Never put back: session fixtures end before pytest_sessionfinish, and a thread that outlived its test would then get the
    # real function there, unguarded.
    return guarded


def _dummy(thread: threading.Thread) -> bool:
    """Whether `thread` is a stand-in that threading made for a thread it did not start, when that thread asked for
    threading.current_thread() (a thread started by _thread.start_new_thread, or by C code, such as a callback of the system's
    screen capture). It cannot be joined, so the checks pass over it."""
    return isinstance(thread, threading._DummyThread)


TEST_THREAD_WAIT = 5  # seconds the threads a test started, together, may take to end after it


@pytest.fixture(autouse=True)
def _nothing_refused(_guard):
    """After each test (and its own fixtures), joins every thread it started, daemon or not, for TEST_THREAD_WAIT seconds in all,
    so that what they do is counted against this test and not a later one. Then fails the test, once, naming everything wrong:
    a thread still running, a change the guard refused (a thread of its own included), a wait through `held` that reached its
    limit (on any thread), or `_change` left replaced."""
    before = set(threading.enumerate())
    yield
    deadline = time.monotonic() + TEST_THREAD_WAIT
    started = [t for t in threading.enumerate() if t not in before and t is not threading.current_thread() and not _dummy(t)]
    for thread in started:
        thread.join(max(0.0, deadline - time.monotonic()))
    problems = [f"the thread {t.name} was still running {TEST_THREAD_WAIT} seconds after its test ended" for t in started if t.is_alive()]
    new, _reported[0] = REFUSED[_reported[0]:], len(REFUSED)
    if new:
        problems.append("the guard refused changes outside the tests' temporary folders, or the network: " + "; ".join(new))
    missed, _missed[0] = MISSED[_missed[0]:], len(MISSED)
    if missed:
        problems.append("a wait reached its limit: " + "; ".join(missed))
    if keeping._change is not _guard:
        problems.append("keeping._change was replaced and not put back")
    if problems:
        pytest.fail("; ".join(problems), pytrace=False)


SESSION_THREAD_WAIT = 10  # seconds the threads still running after the last test, together, may take to end


def _worker(config) -> bool:
    """Whether this process is a pytest-xdist worker. Decided by what xdist gives the worker's configuration, never by the
    PYTEST_XDIST_WORKER variable, which also reaches every program a test starts, inner pytest runs included."""
    return hasattr(config, "workerinput")


# How many workers a run gets (`-n auto`, from pyproject.toml's addopts; any `-n` on the command line overrides it).

# The smallest count within 10% of the fastest, measured on the owner's Mac on 2026-12-18 (spec D1): the parallel pass took 118 s
# with 7 workers, the most the bound below allows there, and 134 s with 6. None would leave the bound alone.
CHOSEN: int | None = 7
PER_FILE = 4  # the most workers for each test file a command names, when it names only files or tests in files


def worker_count(processors: int | None, arguments: list[str], live: bool) -> int:
    """The number of workers for a run, from the number of logical processors, the command's path arguments and whether live
    tests are asked for (spec D1). 0 means one process, as `-n 0`.

    - At most half of the logical processors less 4, so that two runs at once leave 4 free; none when that is 1 or less.
    - Never more than CHOSEN.
    - None with live tests (LEAFPEEK_LIVE, or a path in tests/platform_contract): they share the game's window and the screen.
    - None for one or two single tests (`file::test`) and nothing else.
    - At most PER_FILE for each file, when only files or tests in files are named; a folder anywhere means no limit per file.
    A path is a file when the part before any `::` ends in `.py`; anything else is a folder."""
    if processors is None:
        return 0
    bound = (processors - 4) // 2
    if bound <= 1 or live:
        return 0
    paths = [argument.split("::", 1)[0] for argument in arguments]
    if any("platform_contract" in Path(path).parts for path in paths):
        return 0
    count = bound if CHOSEN is None else min(CHOSEN, bound)
    if not paths or any(not path.endswith(".py") for path in paths):
        return count  # no path (only -k or -m), or a folder: no limit per file
    if all("::" in argument for argument in arguments) and len(arguments) <= 2:
        return 0
    return min(count, PER_FILE * len({os.path.normcase(os.path.abspath(path)) for path in paths}))


@pytest.hookimpl(optionalhook=True)  # pytest-xdist's hook for `-n auto`
def pytest_xdist_auto_num_workers(config):
    return worker_count(os.cpu_count(), [str(argument) for argument in config.args], bool(os.environ.get("LEAFPEEK_LIVE")))

# Timing tests (the `timing` marker): in a run with workers they are left out, so that the other workers' load does not decide
# them; `tools/test.py` runs them afterwards in one process (`-m timing -n 0`). A run without workers runs them with the others.

TIMING_COMMAND = "python -m pytest -m timing -n 0"  # what the summary line names; tools/test.py runs it after the parallel pass
_left_out = [0]  # in a worker: how many timing tests it left out; in the controller: the most any worker left out


def _named(item, config) -> bool:
    """Whether the command line names `item` itself (`file::test`, with or without its parameters), not only its file or a
    folder: a test named on the command line is never left out."""
    for argument in config.args:
        path, colons, rest = str(argument).partition("::")
        if not colons:
            continue
        where = os.path.join(config.invocation_params.dir, path)  # relative to where pytest was started, in a worker too
        try:
            same = os.path.exists(where) and os.path.samefile(where, item.path)
        except OSError:
            same = False
        if same and (item.nodeid.split("::", 1)[1] == rest or item.nodeid.split("::", 1)[1].startswith(rest + "[")
                     or item.nodeid.split("::", 1)[1].startswith(rest + "::")):
            return True
    return False


def pytest_collection_modifyitems(config, items):
    """In a worker, leaves out the timing tests the command line does not name, and counts them for the summary."""
    if not _worker(config):
        return
    left = [item for item in items if item.get_closest_marker("timing") is not None and not _named(item, config)]
    if left:
        items[:] = [item for item in items if item not in left]
        config.hook.pytest_deselected(items=left)
    _left_out[0] = len(left)


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """In the controller, one line saying how many timing tests were left out and how to run them."""
    if not _worker(config) and _left_out[0]:
        terminalreporter.write_line(f"{_left_out[0]} timing tests were left out of this run with workers; run them in one process "
                                    f"with: {TIMING_COMMAND} (tools/test.py runs both)")

FROM_WORKERS: list[str] = []  # in the controller: what the workers found after their last test, as lines to print


@pytest.hookimpl(optionalhook=True)  # a hook of pytest-xdist's: unknown, and never called, without it
def pytest_testnodedown(node, error):
    """In the controller, as each worker ends: takes what the worker found after its last test (`pytest_sessionfinish` puts it
    in `workeroutput`, which xdist sends after that hook). A worker that crashed may send nothing; it is noted, so that the run
    fails even when no test was running in it."""
    found = getattr(node, "workeroutput", None) or {}
    FROM_WORKERS.extend(found.get("leafpeek_guard", []))
    _left_out[0] = max(_left_out[0], found.get("leafpeek_timing_left_out", 0))  # every worker collects, and leaves out, the same
    if error is not None:
        FROM_WORKERS.append(f"the worker {getattr(node, 'gateway', node).id} ended without finishing: {error}")


@pytest.hookimpl(trylast=True)  # after pytest-xdist has ended its workers, which write there, and after every other plugin's last word
def pytest_unconfigure(config):
    """A run in which nothing failed clears the folder that it made for itself on Windows (`OWN_RUN`): a full run leaves over 500 MB. Any other
    run keeps it, for looking into, until a later one clears it (`_clear_old_runs`)."""
    if OWN_RUN and _session and _session[0].exitstatus in (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED):
        with contextlib.suppress(OSError):  # still open in another program: left for a later run too
            shutil.rmtree(OWN_RUN[0], onexc=_leave_what_is_held)


def pytest_sessionfinish(session, exitstatus):
    """After the last test, joins every thread still running, daemon or not, for SESSION_THREAD_WAIT seconds in all. A thread
    still running then, or a refusal or missed wait no test has failed for yet (a thread's, after its test ended), fails the
    whole run. In a worker, what it finds goes to the controller (`pytest_testnodedown`), which prints it and fails the run: a
    worker's own output and exit status reach nobody."""
    _session[:] = [session]
    deadline = time.monotonic() + SESSION_THREAD_WAIT
    running = [t for t in threading.enumerate() if t is not threading.current_thread() and not _dummy(t)]
    for thread in running:
        thread.join(max(0.0, deadline - time.monotonic()))
    still = [t.name for t in running if t.is_alive()]
    late, _reported[0] = REFUSED[_reported[0]:], len(REFUSED)
    missed, _missed[0] = MISSED[_missed[0]:], len(MISSED)
    found = []
    if still:
        found.append(f"the threads {', '.join(still)} were still running {SESSION_THREAD_WAIT} seconds after the last test")
    if late:
        found.append("the guard refused changes outside the tests' temporary folders, or the network, after their tests ended: " + "; ".join(late))
    if missed:
        found.append("a wait reached its limit after its test ended: " + "; ".join(missed))
    if _worker(session.config):
        session.config.workeroutput["leafpeek_guard"] = found
        session.config.workeroutput["leafpeek_timing_left_out"] = _left_out[0]
        return
    found = FROM_WORKERS + found
    for line in found:
        print("\n" + line)
    # Any other status already says the run failed, or why it stopped. "No tests collected" (5) does not: tools/test.py takes it
    # as passing when its other pass ran something.
    if found and session.exitstatus in (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED):
        session.exitstatus = 1

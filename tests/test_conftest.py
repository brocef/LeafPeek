"""The tests' own safety: every test without the `owner_data` marker gets a temporary data folder; the guards in conftest.py
refuse any change the limit's code would make outside the tests' temporary folders, any write in the owner's folders or in
the home folder outside the repository, and any connection to another computer; and a thread that is refused, or does not end, fails its test or the whole run."""

from __future__ import annotations

import errno
import ntpath
import os
import posixpath
import shutil
import socket
import socketserver
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np
import pytest

import conftest
import waiting
from leafpeek.frames import data, keeping


def test_an_unmarked_test_has_a_temporary_data_folder(tmp_path, data_folder):
    assert data.data_folder() == data_folder == tmp_path / "data"
    assert Path(os.environ["LEAFPEEK_DATA"]).is_relative_to(tmp_path)


def test_the_guard_refuses_a_change_outside_the_temporary_folders(tmp_path_factory):
    outside = Path(tempfile.mkdtemp())  # not under pytest's base temporary folder
    assert not outside.resolve().is_relative_to(tmp_path_factory.getbasetemp().resolve())
    try:
        recordings = outside / "recordings"
        dot = recordings / f".capture-{20261201:08}-{1:06}.deleting"
        (dot / "frames").mkdir(parents=True)
        before = len(conftest.REFUSED)
        caught_by_exception = False
        with pytest.raises(conftest.OwnerDataTouched):
            try:
                keeping._change("delete folder", recordings, dot.name)
            except Exception:  # what the code's own handlers catch; the refusal must get past them
                caught_by_exception = True
        assert not caught_by_exception
        assert dot.is_dir()  # nothing was deleted
        assert len(conftest.REFUSED) == before + 1 and str(dot) in conftest.REFUSED[-1]
        del conftest.REFUSED[before:]  # this refusal was asked for; the check after the test must not fail it
    finally:
        shutil.rmtree(outside)


def test_the_guard_passes_a_change_inside_the_temporary_folders_on(tmp_path):
    recordings = tmp_path / "recordings"
    dot = recordings / f".capture-{20261201:08}-{1:06}.deleting"
    (dot / "frames").mkdir(parents=True)
    keeping._change("delete folder", recordings, dot.name)
    assert not dot.exists()


def test_the_guard_is_in_place():
    assert getattr(keeping._change, "guard", False)
    assert getattr(cv2.imwrite, "guard", False)


@pytest.fixture
def protected():
    """A folder outside the temporary folders, holding a.txt, sub/ and `link`, that the write guard protects during the test.
    `link` is a symbolic link to a file in a second folder, which nothing protects: removing or renaming the link changes the
    protected folder, though the file it points to is elsewhere. The refusals the test asks for are taken back from REFUSED
    afterwards, and both folders are removed once the first is no longer protected."""
    folder = Path(os.path.realpath(tempfile.mkdtemp()))
    elsewhere = Path(os.path.realpath(tempfile.mkdtemp()))
    (folder / "a.txt").write_bytes(b"a")
    (folder / "sub").mkdir()
    (elsewhere / "target.txt").write_bytes(b"t")
    (folder / "link").symlink_to(elsewhere / "target.txt")
    before = len(conftest.REFUSED)
    conftest.EXTRA.append(str(folder))
    try:
        yield folder
    finally:
        conftest.EXTRA.remove(str(folder))
        del conftest.REFUSED[before:]
        shutil.rmtree(folder)
        shutil.rmtree(elsewhere)


def _state(folder):
    link = folder / "link"
    return (sorted(str(p.relative_to(folder)) for p in folder.rglob("*")), (folder / "a.txt").read_bytes(),
            link.is_symlink() and os.readlink(link), link.read_bytes())


def test_the_guard_s_protected_places(tmp_path_factory):
    home = Path.home()
    assert conftest.refused(home / "LeafPeekData" / "debug" / "x.png")
    assert conftest.refused(home / "Documents" / "x.txt")
    assert conftest.refused(Path(conftest.OWNER[0]) / "x.txt")
    assert not conftest.refused(Path(conftest.__file__))  # the repository
    assert not conftest.refused(tmp_path_factory.getbasetemp() / "x.txt")
    assert not conftest.refused(home / "x" / "__pycache__" / "y.pyc")


WRITES = {
    "open for writing": lambda f: open(f / "new.txt", "w", encoding="utf-8"),
    "Path.write_text": lambda f: (f / "a.txt").write_text("x", encoding="utf-8"),
    "Path.mkdir": lambda f: (f / "new").mkdir(),
    "os.open": lambda f: os.open(f / "new.bin", os.O_CREAT | os.O_WRONLY),
    "cv2.imwrite": lambda f: cv2.imwrite(str(f / "new.png"), np.zeros((2, 2, 3), np.uint8)),
    "os.remove": lambda f: os.remove(f / "a.txt"),
    "os.rename": lambda f: os.rename(f / "a.txt", f / "b.txt"),
    "shutil.rmtree": lambda f: shutil.rmtree(f / "sub"),
    "sqlite3.connect": lambda f: sqlite3.connect(f / "new.sqlite3"),
    "os.remove of a link to elsewhere": lambda f: os.remove(f / "link"),
    "os.rename of a link to elsewhere": lambda f: os.rename(f / "link", Path(os.readlink(f / "link")).parent / "moved"),  # moved out
    "os.lchmod of a link to elsewhere": lambda f: os.chmod(f / "link", 0o600, follow_symlinks=False),
}


@pytest.mark.parametrize("write", WRITES.values(), ids=WRITES.keys())
def test_the_guard_refuses_writing_in_a_protected_folder(protected, write):
    before, refusals = _state(protected), len(conftest.REFUSED)
    caught_by_exception = False
    with pytest.raises(conftest.OwnerDataTouched):
        try:
            write(protected)
        except Exception:  # what the code's own handlers catch; the refusal must get past them
            caught_by_exception = True
    assert not caught_by_exception
    assert _state(protected) == before
    assert len(conftest.REFUSED) == refusals + 1 and str(protected) in conftest.REFUSED[-1]


def test_the_guard_lets_tests_read_a_protected_folder(protected):
    refusals = len(conftest.REFUSED)
    with open(protected / "a.txt", encoding="utf-8") as file:
        assert file.read() == "a"
    assert sorted(os.listdir(protected)) == ["a.txt", "link", "sub"]
    assert (protected / "a.txt").exists()
    assert cv2.imread(str(protected / "a.txt")) is None  # not a picture, but read without a refusal
    assert len(conftest.REFUSED) == refusals


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")  # the thread ends with its refusal, as asked
def test_a_debug_picture_saved_on_a_thread_into_a_protected_folder_is_refused(protected, monkeypatch):
    from conftest import make_frame
    from leafpeek.engine.inputs import Observation
    from leafpeek.host import diagnostics

    monkeypatch.setenv("LEAFPEEK_DATA", str(protected))
    frame = make_frame()
    refusals = len(conftest.REFUSED)
    waiting.held(diagnostics.save_picture(Observation(frame.time, frame.window, frame.pixels, None), {"exp_text": "covered"}), 10,
                 "the picture's thread ended")
    assert not (protected / "debug").exists()
    assert any(str(protected) in refusal for refusal in conftest.REFUSED[refusals:])


# The network. No test here could reach another computer even without the guard: 192.0.2.1 is an address set aside for documents,
# which nobody has, and the lookups are of numbers or allow numbers only, so no name is ever asked for.

ELSEWHERE = "192.0.2.1"


def _socket_of(kind, act):
    def run():
        with socket.socket(socket.AF_INET, kind) as made:
            made.settimeout(0.05)
            act(made)
    return run


REACHES = {
    "connect": _socket_of(socket.SOCK_STREAM, lambda s: s.connect((ELSEWHERE, 443))),
    "connect_ex": _socket_of(socket.SOCK_STREAM, lambda s: s.connect_ex((ELSEWHERE, 443))),
    "create_connection": lambda: socket.create_connection((ELSEWHERE, 443), timeout=0.05),
    "a UDP message": _socket_of(socket.SOCK_DGRAM, lambda s: s.sendto(b"x", (ELSEWHERE, 9))),
    "looking up an address": lambda: socket.getaddrinfo(ELSEWHERE, 443),
    "looking up a name": lambda: socket.getaddrinfo("osmsdataexplorer.com", 443, flags=socket.AI_NUMERICHOST),
    "gethostbyname": lambda: socket.gethostbyname(ELSEWHERE),
}


@pytest.mark.parametrize("reach", REACHES.values(), ids=REACHES.keys())
def test_the_guard_refuses_to_reach_another_computer(reach):
    before = len(conftest.REFUSED)
    caught_by_exception = False
    try:
        with pytest.raises(conftest.InternetTouched):
            try:
                reach()
            except Exception:  # what the code's own handlers catch; the refusal must get past them
                caught_by_exception = True
        assert not caught_by_exception
        assert len(conftest.REFUSED) == before + 1
    finally:
        del conftest.REFUSED[before:]


def test_the_guard_lets_tests_reach_this_computer():
    refusals = len(conftest.REFUSED)
    with socket.create_server(("127.0.0.1", 0)) as server:
        for name in ("127.0.0.1", "localhost"):
            socket.create_connection((name, server.getsockname()[1]), timeout=10).close()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as made:
        try:
            made.connect((ELSEWHERE, 9))  # sends nothing: it only asks the system which of its addresses it would use
        except OSError:  # this computer has no network
            pass
    assert len(conftest.REFUSED) == refusals


@pytest.mark.parametrize("scheme", ["https", "http"])
def test_a_program_a_test_starts_cannot_download(scheme):
    program = ("import urllib.request, urllib.error\n"
               f"try: urllib.request.urlopen('{scheme}://{ELSEWHERE}/', timeout=5)\n"
               "except urllib.error.URLError as error: print(type(error.reason).__name__)")
    done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.stdout.strip() == "ConnectionRefusedError", done.stderr  # by the closed port, not by the time running out


def test_a_program_a_test_starts_can_ask_a_server_on_this_computer():
    from icon_server import icon_server

    with icon_server() as server:
        addresses = [server.address.format(1).replace("127.0.0.1", name) for name in ("127.0.0.1", "localhost")]
        program = f"import urllib.request\nfor a in {addresses!r}: print(urllib.request.urlopen(a, timeout=10).status)"
        done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.stdout.split() == ["200", "200"], done.stderr


# The checks after each test and at the end of the session are shown in pytest runs of their own ("inner runs"), each in a
# subprocess with a copy of conftest.py. Every folder an inner run is asked to change is made here with tempfile.mkdtemp(),
# outside every home folder and outside the inner run's temporary folders.

def _inner(pytester, monkeypatch, tests: str, settings: str = ""):
    """Runs `tests` as test_inner.py in a pytest of its own, with conftest.py plus `settings`. pytester gives that run a home
    folder of its own (HOME is its temporary folder). Only the subprocess form is used, never the in-process one."""
    pytester.makeconftest(Path(conftest.__file__).read_text(encoding="utf-8") + settings)
    pytester.makepyfile(test_inner=tests)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(filter(None, [str(Path(keeping.__file__).parents[2]), os.environ.get("PYTHONPATH")])))
    return pytester.runpytest_subprocess(timeout=60)


@pytest.fixture
def target(monkeypatch):
    """A folder outside the temporary folders, holding a dot capture folder, named to inner runs by GUARD_TARGET."""
    folder = Path(tempfile.mkdtemp())
    dot = folder / "recordings" / f".capture-{20261201:08}-{1:06}.deleting"
    (dot / "frames").mkdir(parents=True)
    monkeypatch.setenv("GUARD_TARGET", str(folder))
    yield dot
    shutil.rmtree(folder)


DELETE_LATER = """
import os, threading, time
from pathlib import Path
from leafpeek.frames import keeping

def delete_later():
    # A thread that asks the guard to delete the target's folder, and ends. Its refusal is noted while the test, or the
    # session, is still being checked: the checks join every thread first.
    def run():
        recordings = Path(os.environ["GUARD_TARGET"]) / "recordings"
        try:
            keeping._change("delete folder", recordings, next(recordings.iterdir()).name)
        except BaseException:
            pass  # the thread ends quietly; the guard has noted the refusal
    thread = threading.Thread(target=run)
    thread.start()
    return thread
"""


def test_a_thread_s_refusal_fails_its_own_test(pytester, monkeypatch, target):
    result = _inner(pytester, monkeypatch, DELETE_LATER + """
def test_one():
    delete_later()

def test_two():
    pass
""")
    assert result.ret != 0
    errors = [line for line in result.outlines if line.startswith("ERROR")]
    assert any("test_inner.py::test_one" in line for line in errors), result.outlines
    assert not any("test_two" in line for line in errors), result.outlines
    assert result.parseoutcomes()["passed"] == 2
    assert target.is_dir()


def test_reaching_another_computer_fails_a_test_that_hides_it(pytester, monkeypatch):
    result = _inner(pytester, monkeypatch, f"""
import socket

def test_hides_it():
    try:
        socket.getaddrinfo("{ELSEWHERE}", 443)
    except BaseException:
        pass
""")
    assert result.ret != 0 and result.parseoutcomes()["errors"] == 1, result.stdout.str()
    assert f"socket.getaddrinfo {ELSEWHERE}" in result.stdout.str()


def test_a_thread_still_running_after_its_test_fails_that_test(pytester, monkeypatch):
    result = _inner(pytester, monkeypatch, """
import threading
from conftest import RELEASE

def test_slow():
    threading.Thread(target=RELEASE.wait, name="slow helper").start()  # runs until every check is done
""", settings=WITH_RELEASE + "\nTEST_THREAD_WAIT = 0.2\nSESSION_THREAD_WAIT = 0.2\n")
    assert result.ret != 0
    assert "slow helper" in result.stdout.str() and "was still running" in result.stdout.str()


def _late(body: str) -> str:
    """An inner test file whose one test uses a session fixture that starts a thread, running `body`, after the last test."""
    return DELETE_LATER + f"""
import pytest

@pytest.fixture(scope="session")
def late():
    yield
    def run():
{body}
    threading.Thread(target=run, name="late helper").start()

def test_uses_it(late):
    pass
"""


@pytest.fixture
def write_target(monkeypatch):
    """A second folder outside the temporary folders, named to inner runs by GUARD_WRITE_TARGET."""
    folder = Path(os.path.realpath(tempfile.mkdtemp()))
    monkeypatch.setenv("GUARD_WRITE_TARGET", str(folder))
    yield folder
    shutil.rmtree(folder)


def test_a_late_thread_fails_the_run(pytester, monkeypatch, target, write_target):
    result = _inner(pytester, monkeypatch, """
import conftest, os
conftest.EXTRA.append(os.environ["GUARD_WRITE_TARGET"])  # protected for this inner run
""" + _late("""
        recordings = Path(os.environ["GUARD_TARGET"]) / "recordings"
        try:
            keeping._change("delete folder", recordings, next(recordings.iterdir()).name)
        except BaseException:
            pass
        try:
            open(Path(os.environ["GUARD_WRITE_TARGET"]) / "late.txt", "w").close()
        except BaseException:
            pass
"""))
    assert result.ret == 1, result.stdout.str()
    outcomes = result.parseoutcomes()
    assert outcomes["passed"] == 1 and "failed" not in outcomes and "errors" not in outcomes
    output = result.stdout.str()
    assert "after their tests ended" in output and str(target) in output and str(write_target / "late.txt") in output
    assert target.is_dir() and list(write_target.iterdir()) == []


def test_a_thread_still_running_at_the_end_fails_the_run(pytester, monkeypatch):
    result = _inner(pytester, monkeypatch, "from conftest import RELEASE\n" + _late("        RELEASE.wait()  # runs until every check is done\n"),
                    settings=WITH_RELEASE + "\nSESSION_THREAD_WAIT = 0.3\n")
    assert result.ret == 1
    assert "late helper" in result.stdout.str()


def test_a_clean_inner_run_exits_0(pytester, monkeypatch):
    result = _inner(pytester, monkeypatch, _late("        pass\n") + """
def test_with_a_quick_thread():
    threading.Thread(target=lambda: None).start()
""")
    assert result.ret == 0, result.stdout.str()


# The same checks with workers (the test speed-up item, spec D2 and acceptance criterion 5). Each inner run below gets `-n 2`
# through PYTEST_ADDOPTS, so `_inner` stays as it is. Its threads wait on RELEASE, which `pytest_unconfigure` sets after every
# check has run, instead of a number of seconds.

WITH_RELEASE = """
import threading
RELEASE = threading.Event()  # set once every check has run: a thread waiting on it outlives them all

def pytest_unconfigure(config):
    RELEASE.set()
"""


@pytest.fixture
def two_workers(monkeypatch):
    monkeypatch.setenv("PYTEST_ADDOPTS", "-n 2")


REFUSE_WHEN = """
import os, threading
from pathlib import Path
from leafpeek.frames import keeping

def refuse(when=None):
    \"\"\"A thread that asks the guard to delete the target's folder once `when` is set (at once with none), and ends.\"\"\"
    def run():
        if when is not None:
            assert when.wait(10), "the test never let the thread go on"
        recordings = Path(os.environ["GUARD_TARGET"]) / "recordings"
        try:
            keeping._change("delete folder", recordings, next(recordings.iterdir()).name)
        except BaseException:
            pass  # the thread ends quietly; the guard has noted the refusal
    thread = threading.Thread(target=run)
    thread.start()
    return thread
"""


def test_in_a_worker_a_thread_s_refusal_fails_its_own_test(pytester, monkeypatch, target, two_workers):
    result = _inner(pytester, monkeypatch, REFUSE_WHEN + """
import pytest

@pytest.fixture
def ended():
    done = threading.Event()
    yield done
    done.set()  # the test's body has ended; the check after it has not run yet

def test_one(ended):
    refuse(ended)

def test_two():
    pass
""")
    assert result.ret != 0
    errors = [line for line in result.outlines if line.startswith("ERROR")]
    assert any("test_inner.py::test_one" in line for line in errors), result.outlines
    assert not any("test_two" in line for line in errors), result.outlines
    assert result.parseoutcomes()["passed"] == 2
    assert target.is_dir()


def test_in_a_worker_a_thread_still_running_after_its_test_fails_that_test(pytester, monkeypatch, two_workers):
    result = _inner(pytester, monkeypatch, """
import threading, conftest

def test_slow():
    threading.Thread(target=conftest.RELEASE.wait, name="slow helper").start()
""", settings=WITH_RELEASE + "\nTEST_THREAD_WAIT = 0.2\nSESSION_THREAD_WAIT = 0.2\n")
    assert result.ret != 0
    assert "slow helper" in result.stdout.str() and "was still running" in result.stdout.str()


def test_in_a_worker_a_late_refusal_fails_the_run(pytester, monkeypatch, target, two_workers):
    result = _inner(pytester, monkeypatch, REFUSE_WHEN + """
import pytest

@pytest.fixture(scope="session")
def late():
    yield
    refuse()

def test_uses_it(late):
    pass
""")
    assert result.ret == 1, result.stdout.str()
    assert result.parseoutcomes()["passed"] == 1
    assert "after their tests ended" in result.stdout.str() and str(target) in result.stdout.str()
    assert target.is_dir()


@pytest.mark.parametrize("workers", ["0", "2"])
def test_a_late_refusal_fails_a_run_that_collected_no_test(pytester, monkeypatch, write_target, workers):
    """Its status would be 5, which tools/test.py takes as passing when its other pass ran something."""
    monkeypatch.setenv("PYTEST_ADDOPTS", f"-n {workers} -k no_such_test")
    result = _inner(pytester, monkeypatch, """
import conftest, os, threading
from pathlib import Path

conftest.EXTRA.append(os.environ["GUARD_WRITE_TARGET"])  # protected for this inner run

def write():
    try:
        open(Path(os.environ["GUARD_WRITE_TARGET"]) / "late.txt", "w").close()
    except BaseException:
        pass  # the thread ends quietly; the guard has noted the refusal

threading.Thread(target=write).start()  # as the file is read, before any test

def test_left_out():
    pass
""")
    output = result.stdout.str()
    assert "after their tests ended" in output and str(write_target / "late.txt") in output
    assert result.ret == 1, output
    assert list(write_target.iterdir()) == []


def test_in_a_worker_a_thread_still_running_at_the_end_fails_the_run(pytester, monkeypatch, two_workers):
    result = _inner(pytester, monkeypatch, """
import threading, conftest, pytest

@pytest.fixture(scope="session")
def late():
    yield
    threading.Thread(target=conftest.RELEASE.wait, name="late helper").start()

def test_uses_it(late):
    pass
""", settings=WITH_RELEASE + "\nSESSION_THREAD_WAIT = 0.2\n")
    assert result.ret == 1, result.stdout.str()
    assert "late helper" in result.stdout.str()


def test_a_worker_that_crashes_after_its_last_test_fails_the_run(pytester, monkeypatch, two_workers):
    """Spec D2, detail 2. xdist counts a worker's crash after its last test against that test; the controller also names the
    worker and the error xdist gives it, and fails the run itself, so that a crash fails the run even where xdist names no
    test."""
    result = _inner(pytester, monkeypatch, """
import os, pytest

@pytest.fixture(scope="session")
def crash_at_the_end():
    yield
    os._exit(3)

def test_uses_it(crash_at_the_end):
    pass
""")
    assert result.ret == 1, result.stdout.str()
    assert "ended without finishing" in result.stdout.str()


TIMED = """
import pytest

@pytest.mark.timing
def test_timed():
    pass

def test_plain():
    pass
"""
TIMING_MARKER = """
def pytest_configure(config):
    config.addinivalue_line("markers", "timing: a timing test")
"""


@pytest.mark.parametrize("asked, ran, left_out", [
    ("-n 2", {"passed": 1}, True),  # with workers: left out (the workers leave it out, so the summary counts no "deselected"), and the line says so
    ("-n 2 test_inner.py::test_timed", {"passed": 1}, False),  # named on the command line: never left out
    ("-n 0", {"passed": 2}, False),  # without workers: run with the others
])
def test_timing_tests_are_left_out_only_of_a_run_with_workers(pytester, monkeypatch, asked, ran, left_out):
    """Spec D3 and acceptance criterion 6."""
    monkeypatch.setenv("PYTEST_ADDOPTS", asked)
    result = _inner(pytester, monkeypatch, TIMED, settings=TIMING_MARKER)
    assert result.ret == 0, result.stdout.str()
    assert result.parseoutcomes() == ran, result.stdout.str()
    assert ("1 timing tests were left out of this run with workers" in result.stdout.str()) == left_out


@pytest.mark.parametrize("processors, arguments, live, expected", [
    (18, ["tests"], False, 7),  # the bound: (18 - 4) // 2, which leaves 4 logical processors free with two runs at once
    (8, ["tests"], False, 2),
    (7, ["tests"], False, 0),  # a bound of 1 or less: one process
    (6, ["tests"], False, 0),
    (None, ["tests"], False, 0),  # the number of processors unknown
    (18, [], False, 7),  # no path (only -k or -m): the bound
    (18, ["tests/test_a.py::test_one"], False, 0),  # one or two single tests: one process
    (18, ["tests/test_a.py::test_one", "tests/test_b.py::test_two[1]"], False, 0),
    (18, ["tests/test_a.py::test_one", "tests/test_a.py::test_two", "tests/test_a.py::test_three"], False, 4),  # one file
    (18, ["tests/test_a.py"], False, 4),  # files only: at most 4 for each
    (18, ["tests/test_a.py", "tests/test_b.py::test_two"], False, 7),  # two files: 8, then the bound
    (8, ["tests/test_a.py"], False, 2),  # the bound comes first
    (18, ["tests/test_a.py", "tests"], False, 7),  # a folder anywhere: the bound alone
    (18, ["tests"], True, 0),  # LEAFPEEK_LIVE set
    (18, ["tests/platform_contract"], False, 0),  # a path inside the live tests
    (18, ["tests/platform_contract/test_capture.py::test_one", "tests/test_a.py"], False, 0),
])
def test_the_worker_count_follows_its_rules(processors, arguments, live, expected, monkeypatch):
    """Spec D1 and acceptance criterion 7, with given numbers: the bound and the other rules, without the measured count."""
    monkeypatch.setattr(conftest, "CHOSEN", None)
    assert conftest.worker_count(processors, arguments, live) == expected


@pytest.mark.parametrize("processors, arguments, live, expected", [
    (18, ["tests"], False, 7),  # the bound is 7 too
    (64, ["tests"], False, 7),  # the bound is 30
    (16, ["tests"], False, 6),  # the bound is lower
    (8, ["tests"], False, 2),  # the bound is lower
    (7, ["tests"], False, 0),
    (18, ["tests/test_a.py"], False, 4),  # the limit for one file is lower
    (18, ["tests/test_a.py", "tests/test_b.py"], False, 7),
    (18, ["tests/test_a.py::test_one"], False, 0),
    (18, ["tests"], True, 0),
])
def test_the_measured_worker_count_is_never_passed(processors, arguments, live, expected):
    """Spec D1: the count chosen from the measurements (7), or less where another rule gives less."""
    assert conftest.worker_count(processors, arguments, live) == expected


TIMED_IN_ONE_PROCESS = """
import os
import pytest

@pytest.mark.timing
def test_timed():
    assert os.environ.get("PYTEST_XDIST_WORKER") is None  # in the run's own process, not a worker

def test_plain():
    assert os.environ.get("PYTEST_XDIST_WORKER") is None
"""


def test_a_run_whose_count_is_0_runs_in_one_process_with_its_timing_tests(pytester, monkeypatch):
    """Acceptance criterion 7: with `-n auto` and `--dist worksteal`, a hook answering 0 (here for LEAFPEEK_LIVE) gives one
    process, and the timing test runs."""
    monkeypatch.setenv("PYTEST_ADDOPTS", "-n auto --dist worksteal")
    monkeypatch.setenv("LEAFPEEK_LIVE", "1")
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)  # set when this test itself runs in a worker
    result = _inner(pytester, monkeypatch, TIMED_IN_ONE_PROCESS, settings=TIMING_MARKER)
    assert result.ret == 0, result.stdout.str()
    assert result.parseoutcomes() == {"passed": 2}, result.stdout.str()
    assert "left out" not in result.stdout.str()


MISSES = """
import threading
import conftest

def test_misses():
    # what tests/waiting.py's held does when its limit is reached, on a thread of the test's own
    def wait():
        conftest.MISSED.append("the stand-in's call never came")
        raise conftest.WaitMissed("the stand-in's call never came")
    thread = threading.Thread(target=wait)
    thread.start()
    assert thread.join(10) is None and not thread.is_alive()

def test_after():
    pass
"""


@pytest.mark.parametrize("workers", ["-n 0", "-n 2"])
def test_a_test_during_which_a_wait_is_missed_fails(pytester, monkeypatch, workers):
    """Acceptance criterion 4: a missed `held` wait, even on another thread, fails the test it happened in, and only that one."""
    monkeypatch.setenv("PYTEST_ADDOPTS", workers)
    result = _inner(pytester, monkeypatch, MISSES)
    assert result.ret == 1, result.stdout.str()
    assert result.parseoutcomes().get("passed") == 2 and result.parseoutcomes().get("errors") == 1, result.stdout.str()
    result.stdout.fnmatch_lines(["*ERROR at teardown of test_misses*", "*a wait reached its limit: the stand-in's call never came*"])


@pytest.mark.skipif(os.name == "nt", reason="on Windows conftest chooses a folder outside the home folder instead")
def test_a_temporary_folder_inside_the_home_folder_ends_the_run(pytester, monkeypatch):
    inside = pytester.path / "tmp"  # pytester's own folder is the inner run's home folder
    inside.mkdir()
    monkeypatch.setenv("TMPDIR", str(inside))
    result = _inner(pytester, monkeypatch, "def test_nothing():\n    pass\n")
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    assert "is inside the home folder" in result.stderr.str() + result.stdout.str()


def test_a_thread_started_outside_threading_does_not_break_the_checks(pytester, monkeypatch):
    # A thread that Python's threading module did not start (here by _thread.start_new_thread; in a live run, a callback of the
    # system's screen capture could be one) gets a stand-in Thread object, a "dummy thread", when it asks for
    # threading.current_thread(). A dummy thread cannot be joined, so the checks must pass over it, after a test and at the end.
    result = _inner(pytester, monkeypatch, """
import _thread, threading
import pytest
from conftest import RELEASE

def outside_thread():
    asked = threading.Event()
    def run():
        threading.current_thread()  # makes the dummy thread
        asked.set()
        RELEASE.wait()  # still running when the test, or the session, ends
    _thread.start_new_thread(run, ())
    assert asked.wait(10)

@pytest.fixture(scope="session")
def at_the_end():
    yield
    outside_thread()

def test_it(at_the_end):
    outside_thread()
""", settings=WITH_RELEASE)
    assert result.ret == 0, result.stdout.str()
    assert result.parseoutcomes() == {"passed": 1}, result.stdout.str()


def test_the_guard_compares_windows_paths_ignoring_letter_case_and_without_error_across_drives():
    assert conftest._inside(r"C:\Users\Owner\LeafPeekData\x", r"c:\users\owner\leafpeekdata", paths=ntpath)
    assert conftest._inside(r"C:\Users\Owner\LeafPeekData", r"C:\Users\Owner\LeafPeekData", paths=ntpath)
    assert not conftest._inside(r"D:\data", r"C:\Users\Owner", paths=ntpath)
    assert not conftest._inside(r"\\?\C:\Temp\x", r"C:\Users\Owner", paths=ntpath)
    assert not conftest._inside(r"C:\Users\Owner2", r"C:\Users\Owner", paths=ntpath)


def test_the_guard_sees_through_a_windows_path_written_with_its_long_path_prefix():
    # Review round 1, fix 2: a write spelled \\?\C:\... must not pass the guard of C:\....
    assert conftest._inside(r"\\?\C:\Users\Owner\LeafPeekData\x", r"C:\Users\Owner\LeafPeekData", paths=ntpath)
    assert conftest._inside(r"C:\Users\Owner\LeafPeekData\x", r"\\?\c:\users\owner\LeafPeekData", paths=ntpath)
    assert conftest._inside(r"\\?\UNC\server\share\data\x", r"\\server\share\data", paths=ntpath)
    assert conftest._inside(r"\\.\UNC\server\share\data\x", r"\\server\share\data", paths=ntpath)  # round 2, fix 7
    assert conftest._inside(r"//?/C:/Users/Owner/LeafPeekData/x", r"C:\Users\Owner\LeafPeekData", paths=ntpath)
    assert not conftest._inside(r"\\?\D:\Users\Owner\LeafPeekData\x", r"C:\Users\Owner\LeafPeekData", paths=ntpath)
    assert conftest._plain(r"\\?\C:\x", paths=posixpath) == r"\\?\C:\x"  # on Mac, a backslash is part of a name


# The temporary folder (spec decision 5, A; acceptance criterion 9).

def test_on_windows_a_temporary_folder_inside_the_home_folder_is_replaced_by_one_outside_it():
    chosen = conftest._temporary_folder(r"C:\Users\Owner", r"C:\Users\Owner\AppData\Local\Temp", "C:", nt=True, paths=ntpath)
    assert chosen == r"C:\Temp\leafpeek-tests" and not conftest._inside(chosen, r"C:\Users\Owner", paths=ntpath)
    assert conftest._temporary_folder(r"D:\Users\Owner", r"D:\Users\Owner\Temp", "D:", nt=True, paths=ntpath) == r"D:\Temp\leafpeek-tests"


def test_a_temporary_folder_outside_the_home_folder_is_kept_on_every_system():
    assert conftest._temporary_folder(r"C:\Users\Owner", r"E:\scratch", "C:", nt=True, paths=ntpath) == r"E:\scratch"
    assert conftest._temporary_folder("/Users/owner", "/private/var/folders/x/T", "", nt=False, paths=posixpath) == "/private/var/folders/x/T"


def test_elsewhere_a_temporary_folder_inside_the_home_folder_is_still_refused():
    assert conftest._temporary_folder("/Users/owner", "/Users/owner/tmp", "", nt=False, paths=posixpath) is None


def test_only_what_runs_left_long_ago_is_cleared(tmp_path):
    """Review round 1, fix 4: a run going on at the same time keeps its files."""
    now = time.time()
    for name in ("run-old", "run-now"):
        (tmp_path / name / "pytest-of-owner").mkdir(parents=True)
    (tmp_path / "old.txt").write_text("x", encoding="utf-8")
    for name in ("run-old", "old.txt"):
        os.utime(tmp_path / name, (now - conftest.OLD_RUN - 60, now - conftest.OLD_RUN - 60))
    conftest._clear_old_runs(str(tmp_path), now)
    assert [p.name for p in tmp_path.iterdir()] == ["run-now"] and (tmp_path / "run-now" / "pytest-of-owner").is_dir()


def test_read_only_files_that_runs_left_are_cleared_too(tmp_path, monkeypatch):
    """Windows refuses to delete them, such as the objects of a Git repository; here every system does."""
    now, real = time.time(), {name: getattr(os, name) for name in ("unlink", "remove")}

    def refusing(name):
        def delete(path, **more):
            if not os.stat(path, follow_symlinks=False, **more).st_mode & stat.S_IWRITE:
                raise PermissionError(errno.EACCES, "read-only", path)
            real[name](path, **more)
        return delete

    objects = tmp_path / "run-old" / "repository" / "objects"
    objects.mkdir(parents=True)
    for path in (objects / "one", objects / "two", tmp_path / "old.txt"):
        path.write_text("x", encoding="utf-8")
        path.chmod(stat.S_IREAD)
    for name in ("run-old", "old.txt"):
        os.utime(tmp_path / name, (now - conftest.OLD_RUN - 60, now - conftest.OLD_RUN - 60))
    with monkeypatch.context() as patch:
        for name in real:
            patch.setattr(os, name, refusing(name))
        conftest._clear_old_runs(str(tmp_path), now)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(os.name != "nt", reason="only on Windows does conftest choose the folder itself")
@pytest.mark.parametrize("workers", ["-n 0", "-n 2"])
@pytest.mark.parametrize("fails", ["", "test", "after the last test"])
def test_a_run_that_passed_clears_its_own_folder_and_no_other(pytester, monkeypatch, tmp_path_factory, fails, workers):
    """What a run leaves is wanted only to look into a failure, and a full run leaves over 500 MB."""
    inside = pytester.path / "tmp"  # pytester's own folder is the inner run's home folder
    inside.mkdir()
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.setenv(name, str(inside))
    drive = tmp_path_factory.mktemp("drive")  # outside that home folder, as the real one is
    monkeypatch.setenv("SystemDrive", str(drive))
    monkeypatch.setenv("PYTEST_ADDOPTS", workers)
    runs = drive.joinpath(*conftest.WINDOWS_TEMPORARY)
    (runs / "run-another").mkdir(parents=True)
    result = _inner(pytester, monkeypatch, f"""
import stat, tempfile, threading
from pathlib import Path
import pytest

@pytest.fixture(scope="session")
def at_the_end():
    yield
    if {fails == "after the last test"}:
        threading.Thread(target=threading.Event().wait, daemon=True).start()

def test_writes(at_the_end):
    kept = Path(tempfile.gettempdir()) / "kept.txt"
    kept.write_text("x", encoding="utf-8")
    kept.chmod(stat.S_IREAD)
    assert {fails != "test"}
""", settings="\nSESSION_THREAD_WAIT = 0.2\n")
    assert (result.ret == 0) is not bool(fails), result.stdout.str()
    left = [folder for folder in runs.iterdir() if folder.name != "run-another"]
    assert (runs / "run-another").is_dir() and [(folder / "kept.txt").is_file() for folder in left] == [True] * bool(fails)


def test_this_run_has_a_temporary_folder_of_its_own_on_windows():
    if os.name != "nt" or not tempfile.gettempdir().startswith(os.path.join(os.environ.get("SystemDrive", "C:") + "\\", *conftest.WINDOWS_TEMPORARY)):
        pytest.skip("only where conftest chose the folder itself")
    assert os.path.basename(tempfile.gettempdir()).startswith("run-") and os.environ["TMPDIR"] == tempfile.gettempdir()


def test_this_run_s_temporary_folder_is_outside_the_home_folder():
    assert not conftest._inside(os.path.realpath(tempfile.gettempdir()), conftest.HOME)


def test_fake_home_is_the_home_folder_on_every_system(fake_home):
    assert Path.home() == fake_home and Path("~/x").expanduser() == fake_home / "x"


@pytest.mark.skipif(os.name != "nt", reason="Windows' \\\\?\\Volume and \\\\?\\GLOBALROOT spellings of a path")
def test_a_write_through_a_volume_or_globalroot_spelling_of_a_protected_folder_is_refused(protected):
    r"""Acceptance criterion 8: os.path.realpath turns both spellings into \\?\C:\..., which _plain reads (plan step 1)."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32")
    drive, rest = str(protected)[:2], str(protected)[3:]
    volume, device = ctypes.create_unicode_buffer(100), ctypes.create_unicode_buffer(300)
    assert kernel32.GetVolumeNameForVolumeMountPointW(drive + "\\", volume, 100)
    assert kernel32.QueryDosDeviceW(drive, device, 300)
    for spelling in (volume.value + rest, "\\\\?\\GLOBALROOT" + device.value + "\\" + rest):
        target = spelling + "\\x.txt"
        assert conftest.refused(target), target
        with pytest.raises(conftest.OwnerDataTouched):
            open(target, "w", encoding="utf-8")
    assert not (protected / "x.txt").exists()


@pytest.mark.parametrize("given, used", [({}, conftest.STOP_LOOK), ({"poll_interval": 0.3}, 0.3)])
def test_a_server_looks_for_its_stop_often_unless_told_otherwise(monkeypatch, given, used):
    """conftest's STOP_LOOK reaches a server of the kind LeafPeek starts, and leaves alone an interval the caller gives."""
    assert conftest.STOP_LOOK < 0.1
    waits, looked = [], threading.Event()

    class Recording(socketserver._ServerSelector):  # what `serve_forever` waits with
        def select(self, timeout=None):
            waits.append(timeout)
            looked.set()
            return super().select(timeout)

    monkeypatch.setattr(socketserver, "_ServerSelector", Recording)
    server = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    serving = threading.Thread(target=server.serve_forever, kwargs=given)
    serving.start()
    try:
        assert looked.wait(10), "the server did not begin to serve"
    finally:
        server.shutdown()
        server.server_close()
        waiting.held(serving, 10, "the server's thread ended")
    assert set(waits) == {used}

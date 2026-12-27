"""The logs of the core and of each plugin (leafpeek/host/logs.py, and the logs item's spec)."""

from __future__ import annotations

import io
import logging
import os
import re
from pathlib import Path

import pytest

from leafpeek.host import logs
from system_help import unwritable
import waiting
from debugger_on import debugger_on

TIME = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} [+-]\d{4}"


def record(text, level=logging.INFO):
    return logging.LogRecord("leafpeek", level, __file__, 1, text, None, None)


def lines(path):
    return Path(path).read_text(encoding="utf-8").splitlines()


@pytest.fixture
def told():
    """Each test's failures are said afresh, whatever an earlier test said."""
    logs._told.clear()
    yield
    logs._told.clear()


def test_a_line_starts_with_the_local_time_and_its_offset_then_the_level_and_the_part(tmp_path):
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    handler.handle(record("something happened", logging.WARNING))
    handler.close()
    [line] = lines(tmp_path / "core.log")
    assert re.fullmatch(TIME + r" WARNING test_logs: something happened", line)


def test_a_plain_log_has_only_the_time_and_the_text(tmp_path):
    handler = logs.LogFile(tmp_path / "plugin.log", 10, 2, plain=True)
    handler.handle(record("| hello"))
    handler.close()
    assert re.fullmatch(TIME + r" \| hello", lines(tmp_path / "plugin.log")[0])


def test_a_closed_log_is_never_opened_again(tmp_path):
    """Criterion 8 of the crashed-children item: a reader that outlives its plugin cannot reopen the log."""
    path = tmp_path / "plugin.log"
    handler = logs.LogFile(path, 10, 2, plain=True)
    handler.handle(logs.line("one"))
    handler.close()
    before = path.read_text(encoding="utf-8")
    handler.handle(logs.line("two"))
    assert path.read_text(encoding="utf-8") == before and handler.stream is None
    path.unlink()
    handler.handle(logs.line("three"))
    assert not path.exists() and handler.stream is None


def test_a_traceback_follows_on_the_lines_after(tmp_path):
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    try:
        1 / 0
    except ZeroDivisionError:
        import sys

        failed = logging.LogRecord("leafpeek", logging.ERROR, __file__, 1, "it failed", None, sys.exc_info())
    handler.handle(failed)
    handler.close()
    found = lines(tmp_path / "core.log")
    assert found[0].endswith("ERROR test_logs: it failed") and found[1] == "Traceback (most recent call last):" and found[-1] == "ZeroDivisionError: division by zero"


def test_a_long_line_is_cut_and_says_so_and_a_message_is_one_line(tmp_path):
    handler = logs.LogFile(tmp_path / "core.log", 100, 2)
    handler.handle(record("x" * 10_000))
    handler.handle(record("one\ntwo"))
    handler.close()
    long, joined = lines(tmp_path / "core.log")
    assert long.endswith(" … (cut)") and long.count("x") == logs.LONGEST and joined.endswith("one two")


def test_the_home_folder_is_written_as_a_tilde(tmp_path):
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    handler.handle(record(f"saved in {Path.home() / 'LeafPeekData' / 'debug'} and {Path.home()}x"))
    handler.close()
    assert lines(tmp_path / "core.log")[0].endswith(f"saved in {Path('~/LeafPeekData/debug')} and {Path.home()}x")
    assert logs.shown(Path.home() / "LeafPeekData") == str(Path("~/LeafPeekData")) and logs.shown("/elsewhere/x") == str(Path("/elsewhere/x"))


def test_a_full_log_moves_to_older_files_and_the_oldest_beyond_those_kept_is_deleted(tmp_path):
    """Criterion 4, for one log."""
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    for number in range(1000):
        handler.handle(record(f"line {number:04} " + "x" * 80))  # about 100 KB in all
    handler.close()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["core.log", "core.log.1", "core.log.2"]
    for path in tmp_path.iterdir():
        assert path.stat().st_size <= 10 * 1024
    assert lines(tmp_path / "core.log")[-1].endswith("line 0999 " + "x" * 80)
    newest_old, oldest = lines(tmp_path / "core.log.1"), lines(tmp_path / "core.log.2")
    assert oldest[-1][-85:] < newest_old[0][-85:] < lines(tmp_path / "core.log")[0][-85:]  # in order: .2, then .1, then the current file


def test_older_files_beyond_a_lowered_number_kept_are_deleted(tmp_path):
    for number in range(1, 6):
        (tmp_path / f"core.log.{number}").write_text("old\n", encoding="utf-8")
    (tmp_path / "core.log").write_text("x" * 10_000 + "\n", encoding="utf-8")
    handler = logs.LogFile(tmp_path / "core.log", 10, 1)
    handler.handle(record("y" * 500))
    handler.close()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["core.log", "core.log.1"]
    assert lines(tmp_path / "core.log.1") == ["x" * 10_000]


def test_with_no_older_files_kept_the_current_file_is_emptied_when_full(tmp_path):
    handler = logs.LogFile(tmp_path / "core.log", 10, 0)
    for number in range(300):
        handler.handle(record(f"line {number} " + "x" * 80))
    handler.close()
    assert [p.name for p in tmp_path.iterdir()] == ["core.log"] and (tmp_path / "core.log").stat().st_size <= 10 * 1024
    assert lines(tmp_path / "core.log")[-1].endswith("line 299 " + "x" * 80)


def test_a_folder_that_cannot_be_written_is_said_once_and_nothing_raises(tmp_path, told, capsys):
    """Criterion 10, for one log."""
    folder = tmp_path / "logs"
    folder.mkdir()
    with unwritable(folder):
        handler = logs.LogFile(folder / "plugins" / "one.log", 10, 2, group=folder)
        other = logs.LogFile(folder / "core.log", 10, 2)
        for _ in range(5):
            handler.handle(record("dropped"))
            other.handle(record("dropped too"))
        handler.close()
        other.close()
    assert capsys.readouterr().err.count("cannot be written") == 1  # the two logs are in one logs folder
    assert list(folder.iterdir()) == []


def test_a_log_whose_folder_becomes_writable_is_written_again_a_minute_later(tmp_path, told):
    folder = tmp_path / "logs"
    folder.mkdir()
    now = [100.0]
    handler = logs.LogFile(folder / "core.log", 10, 2)
    handler.clock = lambda: now[0]
    with unwritable(folder):
        handler.handle(record("dropped"))
    handler.handle(record("too soon"))
    now[0] += logs.RETRY
    handler.handle(record("written"))
    handler.close()
    assert [line[-7:] for line in lines(folder / "core.log")] == ["written"]


def test_when_a_new_file_cannot_be_begun_lines_go_on_up_to_twice_the_size_then_are_dropped(tmp_path, told, capsys):
    """Criterion 11."""
    now = [100.0]
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    handler.clock = lambda: now[0]
    tried = []

    def fails(source, target):
        tried.append(source)
        raise PermissionError("another program has it open")

    handler.rename = fails
    for number in range(400):  # about 40 KB
        handler.handle(record(f"line {number:04} " + "x" * 80))
    size = (tmp_path / "core.log").stat().st_size
    assert 2 * 10 * 1024 - 200 < size <= 2 * 10 * 1024 + 200
    found = lines(tmp_path / "core.log")
    assert sum("lines are dropped" in line for line in found) == 1 and "lines are dropped" in found[-1]
    assert len(tried) == 1  # tried again at most once a minute
    assert capsys.readouterr().err.count("cannot begin a new file") == 1
    del handler.rename  # renaming works again, but not before a minute has passed
    handler.handle(record("still dropped"))
    now[0] += logs.RETRY
    handler.handle(record("in a new file"))
    handler.close()
    assert lines(tmp_path / "core.log")[-1].endswith("in a new file") and len(lines(tmp_path / "core.log")) == 1
    assert (tmp_path / "core.log.1").stat().st_size == size
    assert not any("still dropped" in line for path in tmp_path.iterdir() for line in lines(path))


def test_a_disk_that_fails_while_writing_never_raises(tmp_path, told, capsys):
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    handler.handle(record("first"))

    class Full:
        def tell(self):
            return 10

        def write(self, text):
            raise OSError(28, "No space left on device")

        def flush(self):
            pass

        def close(self):
            pass

    handler.stream = Full()
    handler.handle(record("lost"))
    handler.handle(record("lost too"))
    handler.close()
    assert capsys.readouterr().err.count("cannot be written") == 1


def test_the_sizes_are_the_declared_defaults_where_the_values_have_none():
    assert logs.sizes({}) == (1024, 3)
    assert logs.sizes({"log_file_kb": 10, "log_files_kept": 0}) == (10, 0)


# The core's log, opened by Host.start and closed by Host.stop (step 3).

import platform  # noqa: E402

import leafpeek  # noqa: E402
from leafpeek.engine.inputs import PushInput  # noqa: E402
from leafpeek.host import early  # noqa: E402
from leafpeek.host.host import Host  # noqa: E402

leafpeek_log = logging.getLogger("leafpeek")


@pytest.fixture
def nothing_held():
    yield
    early.release(None)


def test_the_core_s_log_starts_with_what_runs_and_keeps_warnings_until_the_host_stops(tmp_path, capsys):
    """Criterion 1."""
    host = Host(PushInput(), tmp_path / "player")
    host.start()
    try:
        leafpeek_log.warning("a warning about %s", Path.home() / "LeafPeekData" / "debug")
    finally:
        host.stop()
    leafpeek_log.warning("after the stop")
    found = lines(tmp_path / "player" / "logs" / "core.log")
    first = found[0]
    assert re.match(TIME + " INFO host.host: LeafPeek ", first) and "started" in first
    assert leafpeek.__version__ in first and platform.python_version() in first and ("macOS" in first if platform.system() == "Darwin" else True)
    assert found[1].endswith(f"settings in {tmp_path / 'player' / 'settings'}, data in {tmp_path / 'player'}")
    warning = next(line for line in found if "a warning about" in line)
    assert re.fullmatch(TIME + " WARNING test_logs: a warning about " + re.escape(str(Path("~") / "LeafPeekData" / "debug")), warning)
    assert "a warning about" in capsys.readouterr().err  # still on standard error
    assert "shut down" in found[-1] and not any("after the stop" in line for line in found)
    assert leafpeek_log.level == logging.NOTSET and all(type(h).__name__ not in ("LogFile", "ToStandardError") for h in leafpeek_log.handlers)


def test_a_line_logged_before_the_start_is_printed_at_once_and_follows_the_first_lines(tmp_path, capsys, nothing_held):
    """Criterion 2."""
    early.hold()
    host = Host(PushInput(), tmp_path / "player")
    leafpeek_log.warning("a problem found before the start")
    assert capsys.readouterr().err.count("a problem found before the start") == 1
    host.start()
    host.stop()
    found = lines(tmp_path / "player" / "logs" / "core.log")
    assert "started" in found[0] and found[1].endswith(f"data in {tmp_path / 'player'}") and found[2].endswith("a problem found before the start")
    assert "a problem found before the start" not in capsys.readouterr().err  # not printed a second time


def test_the_sizes_come_from_core_yaml_on_the_player_s_computer_and_from_the_arguments_elsewhere(tmp_path):
    """Criterion 16, and decision 4 of the plan."""
    settings = tmp_path / "player" / "settings"
    settings.mkdir(parents=True)
    (settings / "core.yaml").write_text("log_file_kb: 10\nlog_files_kept: 1\n", encoding="utf-8")
    local = Host(PushInput(), tmp_path / "player", local=True)
    elsewhere = Host(PushInput(), tmp_path / "player")  # a host that is not local has no `local` settings: the defaults
    given = Host(PushInput(), tmp_path / "player", log_file_kb=20, log_files_kept=0)
    assert [(h._open_log().maxBytes, h._open_log().backupCount) for h in (local, elsewhere, given)] == [(10 * 1024, 1), (1024 * 1024, 3), (20 * 1024, 0)]
    assert local._plugins.all[0]._log.maxBytes == 10 * 1024 and given._plugins.all[0]._log.backupCount == 0


def test_with_another_data_folder_the_logs_are_in_its_logs_folder(tmp_path, monkeypatch, nothing_held):
    """Criterion 15."""
    from leafpeek.frames import data
    from leafpeek.frames.clips import Clips
    from leafpeek.tools import run

    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    (tmp_path / "leafpeek" / "settings").mkdir(parents=True)
    (tmp_path / "leafpeek" / "settings" / "core.yaml").write_text(f"data_folder: '{tmp_path / 'elsewhere'}'\n", encoding="utf-8")
    debugger_on(tmp_path / "leafpeek")
    host, _, _ = run.build(Clips(PushInput()), False, data.leafpeek_folder(), data.data_folder())
    host.start()
    host.stop()
    assert (tmp_path / "elsewhere" / "logs" / "core.log").exists() and not (tmp_path / "leafpeek" / "logs").exists()
    assert sorted(p.name for p in (tmp_path / "elsewhere" / "logs" / "plugins").iterdir()) == ["debugger.log", "market_analyzer.log", "party_quester.log", "progression_tracker.log"]
    assert f"data in {tmp_path / 'elsewhere'}" in lines(tmp_path / "elsewhere" / "logs" / "core.log")[1]


# Errors that nothing caught (step 4, criterion 12).

import sys  # noqa: E402
import threading  # noqa: E402


def test_an_error_nothing_caught_in_a_thread_or_the_main_program_reaches_the_core_s_log(tmp_path, monkeypatch, capsys):
    """Criterion 12, as `leafpeek run` and `leafpeek host-process` set it up (both call `catch_uncaught`)."""
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    logs.catch_uncaught()
    host = Host(PushInput(), tmp_path / "player")
    host.start()
    try:
        def fails():
            raise RuntimeError("nobody caught this")

        thread = threading.Thread(target=fails, name="a thread of the core")
        thread.start()
        thread.join()
        try:
            raise KeyError("nor this")
        except KeyError:
            sys.excepthook(*sys.exc_info())
    finally:
        host.stop()
    text = (tmp_path / "player" / "logs" / "core.log").read_text(encoding="utf-8")
    assert "CRITICAL host.logs: an error was not caught in a thread of the core" in text and "RuntimeError: nobody caught this" in text
    assert "CRITICAL host.logs: an error was not caught\n" in text and "KeyError: 'nor this'" in text
    assert capsys.readouterr().err.count("RuntimeError: nobody caught this") == 1  # printed once, as before


# What no log may keep (step 7, criterion 9).

import shutil  # noqa: E402
import time  # noqa: E402
from types import MappingProxyType  # noqa: E402

from leafpeek.engine.state import Accepted, Event  # noqa: E402

SELLER, TITLE, CHAT = "Zqx Sentinel Seller", "Zqx Sentinel Shop Title", "Zqx sentinel chat line from somebody"


def test_no_log_keeps_other_players_names_shop_titles_or_chat(tmp_path, monkeypatch):
    """Criterion 9: the bundled plugins and plugins that draw the names in parts that cannot be drawn."""
    more = tmp_path / "more"
    for part in ("colour", "shape", "text", "key", "row"):
        shutil.copytree(Path(__file__).parent / "plugins" / "spills", more / f"spills_{part}")
    debugger_on(tmp_path / "player")
    host = Host(PushInput(), tmp_path / "player", [more])
    shop = {"title": TITLE, "seller": SELLER, "rows": [{"name": "Opal", "id": None, "category": "Etc", "count": 1, "per_bundle": 1, "price": 900,
                                                         "sold": False, "place": [0, 0, 200, 36]}]}
    values = MappingProxyType({"player_shop": Accepted(shop, 1.0, True), "map": Accepted("Free Market <1>", 1.0, True), "chat": Accepted([CHAT], 1.0, True),
                               "level": Accepted(41, 1.0, True)})
    monkeypatch.setattr(host.engine.state, "snapshot", lambda: values)
    host.start()
    try:
        def told_all():
            text = (tmp_path / "player" / "logs" / "core.log").read_text(encoding="utf-8")
            return all(f"the plugin spills_{part}: spills's drawing was refused: " in text for part in ("colour", "shape", "text", "key", "row"))

        sequence = [1000]

        def published_and_told():
            if told_all():
                return True
            sequence[0] += 1
            host.engine._subscriptions.publish([Event("level_up", 1, 1.0, sequence[0], MappingProxyType({"level": 42, "line": CHAT, "seller": SELLER}))])
            return False

        waiting.until(published_and_told, 15, "the wrong drawings were all noticed in the core's log (a file is all that tells)")
    finally:
        host.stop()
    files = [p for p in (tmp_path / "player" / "logs").rglob("*") if p.is_file()]
    assert len(files) == 1 + 4 + 5
    for path in files:
        text = path.read_text(encoding="utf-8")
        for sentinel in (SELLER, TITLE, CHAT, "Zqx"):
            assert sentinel not in text, f"{path.name} keeps {sentinel!r}"


# What else the core's log keeps (step 9).


def test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line(tmp_path):
    import cv2
    from test_status_bar import frame_with

    frames = PushInput()
    submitted, handed, finished, real_next = [0], [0], [0], frames.next

    def counted_next(stopped):  # the engine asks for the next picture only once it has finished the one before
        finished[0] = handed[0]
        found = real_next(stopped)
        if found is not None and found.pixels is not None:
            handed[0] += 1
        return found

    frames.next = counted_next

    def submit():
        submitted[0] += 1
        frames.submit(png)

    host = Host(frames, tmp_path / "player")
    host.start()
    try:
        png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
        core = tmp_path / "player" / "logs" / "core.log"

        def logged(*texts):
            text = core.read_text(encoding="utf-8") if core.exists() else ""
            return all(t in text for t in texts)

        def submitted_and_logged():
            if logged("at scale 1", "window was found"):
                return True
            if finished[0] == submitted[0]:  # one at a time, so that none is dropped and each can be counted
                submit()
            return False

        waiting.until(submitted_and_logged, 15, "lines about the window and its picture in the core's log")
        host.engine._subscriptions.publish([Event("game_window_lost", 1, 2.0, 10_000, MappingProxyType({}))])
        waiting.until(lambda: logged("window was lost"), 15, "a line about the window being lost")
        submit()
        # Ordering markers instead of a pause: the engine has finished every picture submitted, this one last, and the host logs two
        # problems in order, the second on a step after the one that would have logged this picture again.
        waiting.until(lambda: finished[0] == submitted[0], 15, "the engine finished the picture")
        for number, text in enumerate(("first marker", "second marker")):
            host.engine._subscriptions.publish([Event("problem", 1, 3.0, 20_000 + number, MappingProxyType({"text": text}))])
            waiting.until(lambda: logged(text), 15, f"the host logged the {text}")
    finally:
        host.stop()
    text = core.read_text(encoding="utf-8")
    assert text.count("the game's window was found, 1366×768") == 1 and text.count("the game's window was lost") == 1
    assert text.count("the game's picture is 1366×768, at scale 1") == 1


# overlay.log, and what "Open logs" shows (step 11).


def test_what_open_logs_shows_for_a_host_here_and_for_a_core_elsewhere(tmp_path):
    """Criterion 13."""
    debugger_on(tmp_path / "player")
    host = Host(PushInput(), tmp_path / "player")
    folder = tmp_path / "player" / "logs"
    assert logs.where("core", host) == (folder, "") and logs.where("debugger", host) == (folder, "")  # no file yet
    host.start()
    try:
        waiting.until((folder / "plugins" / "debugger.log").exists, 10, "the Debugger's log was made")
    finally:
        host.stop()
    assert logs.where("core", host) == (folder / "core.log", "") and logs.where("debugger", host) == (folder / "plugins" / "debugger.log", "")
    assert logs.where("core") == (None, "The logs are on the computer that runs LeafPeek's core.") == logs.where("debugger")


@pytest.mark.parametrize("owner", ["../../../other", "..", ".", "", "a/b", "/etc/hosts", "c:x", "x:y", *(["a\\b"] if os.name == "nt" else [])])
def test_a_name_that_is_not_a_plain_one_never_names_a_file(tmp_path, owner):
    """The web controls item, review finding 1: `../../../other` gave a real file outside the data folder."""
    host = Host(PushInput(), tmp_path / "player")
    (tmp_path / "player" / "logs" / "plugins").mkdir(parents=True)
    (tmp_path / "other.log").write_text("not LeafPeek's", encoding="utf-8")
    with pytest.raises(ValueError, match="is not the name of a plugin"):
        logs.where(owner, host)


def test_an_overlay_without_a_core_writes_overlay_log_in_its_data_folder(tmp_path, monkeypatch):
    from dataclasses import replace

    from fakes import FakeGame, fake_platform
    from test_overlay import Remembering

    from leafpeek.tools.overlay import Connected

    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))

    def views():  # read on a thread of the overlay's own
        leafpeek_log.warning("a warning from another thread")
        yield from ()

    Connected(views(), io.StringIO(), replace(fake_platform(FakeGame()), overlay=Remembering)).run()
    found = lines(tmp_path / "leafpeek" / "logs" / "overlay.log")
    assert "LeafPeek's overlay" in found[0] and "started" in found[0]
    assert any(line.endswith("WARNING test_logs: a warning from another thread") for line in found)
    assert found[-1].endswith("LeafPeek's overlay ended") and leafpeek_log.level == logging.NOTSET


# A logs folder that cannot be written, in a program of its own (criterion 10; review round 1, finding A). In pytest, pytest's own
# handler is on the root logger, which hides a second notice; a separate program shows what a player would see.

import subprocess  # noqa: E402

# The test makes the logs folder unwritable before each program starts, and puts it back after (system_help.unwritable).
AS_RUN = """
import sys
from pathlib import Path
from leafpeek.engine.inputs import PushInput
from leafpeek.host import early, logs
from leafpeek.host.host import Host
folder = Path(sys.argv[1])
early.hold()  # as `leafpeek run` does
logs.catch_uncaught()
host = Host(PushInput(), folder, local=True)
host.start()
host.stop()
"""

NO_HANDLER = """
import logging, sys
from pathlib import Path
from leafpeek.host import logs
folder = Path(sys.argv[1]) / "logs"
assert not logging.getLogger("leafpeek").hasHandlers()
handler = logs.LogFile(folder / "core.log", 10, 2)
for _ in range(3):
    handler.handle(logging.LogRecord("leafpeek", logging.INFO, "", 0, "dropped", None, None))
handler.close()
"""


@pytest.mark.parametrize("program", [AS_RUN, NO_HANDLER], ids=["as leafpeek run starts the host", "with no handler at all"])
def test_a_logs_folder_that_cannot_be_written_is_said_once_on_standard_error_in_a_program_of_its_own(tmp_path, program):
    home = str(tmp_path / "home")  # HOME for POSIX, USERPROFILE for Windows
    environment = {**os.environ, "HOME": home, "USERPROFILE": home, "LEAFPEEK_DATA": str(tmp_path / "data")}
    environment["PYTHONPATH"] = os.pathsep.join(filter(None, [str(Path(leafpeek.__file__).parent.parent), environment.get("PYTHONPATH")]))
    (tmp_path / "player" / "logs").mkdir(parents=True)
    with unwritable(tmp_path / "player" / "logs"):
        ended = subprocess.run([sys.executable, "-c", program, str(tmp_path / "player")], capture_output=True, text=True,
                               env=environment, timeout=60, encoding="utf-8")
    assert ended.returncode == 0, ended.stderr
    assert ended.stderr.count("cannot be written") == 1, ended.stderr


# A move to a new file that fails partway through (review round 1, finding C): nothing is lost, and a half-moved file is never
# written over.


def _all_text(folder):
    return "".join(path.read_text(encoding="utf-8") for path in folder.iterdir())


def test_when_a_later_renaming_fails_the_full_file_is_put_back_and_no_line_is_lost(tmp_path, told, capsys):
    now = [100.0]
    handler = logs.LogFile(tmp_path / "core.log", 10, 2)
    handler.clock = lambda: now[0]
    base, failing = str(tmp_path / "core.log"), [True]

    def second_fails(source, target):  # the current file becomes `.moving`; the next renaming fails; putting it back works
        if failing[0] and target != base and source != base:
            raise PermissionError("another program has core.log.1 open")
        logs.LogFile.rename(handler, source, target)

    handler.rename = second_fails
    for number in range(12):  # about 1 KB each: the tenth line would pass 10 KB
        handler.handle(record(f"A{number} " + "y" * 1000))
    assert sorted(p.name for p in tmp_path.iterdir()) == ["core.log"]  # put back, and written on
    assert all(f" A{number} " in _all_text(tmp_path) for number in range(12))
    assert capsys.readouterr().err.count("cannot begin a new file") == 1
    failing[0] = False
    now[0] += logs.RETRY
    for number in range(12):
        handler.handle(record(f"B{number} " + "y" * 1000))
    handler.close()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["core.log", "core.log.1", "core.log.2"]
    text = _all_text(tmp_path)
    assert [n for n in range(12) if f" A{n} " not in text] == [] and [n for n in range(12) if f" B{n} " not in text] == []


def test_a_half_moved_file_is_moved_first_and_never_written_over(tmp_path, told, capsys):
    """Every renaming of `.moving` fails, putting it back too: it stays, and the next move finishes it before moving anything else."""
    now = [100.0]
    handler = logs.LogFile(tmp_path / "core.log", 10, 3)
    handler.clock = lambda: now[0]
    failing = [True]

    def held(source, target):
        if failing[0] and source.endswith(".moving"):
            raise PermissionError("held open")
        logs.LogFile.rename(handler, source, target)

    handler.rename = held
    for number in range(11):
        handler.handle(record(f"A{number} " + "y" * 1000))
    assert sorted(p.name for p in tmp_path.iterdir()) == ["core.log", "core.log.moving"]
    failing[0] = False
    now[0] += logs.RETRY
    for number in range(12):
        handler.handle(record(f"B{number} " + "y" * 1000))
    handler.close()
    names = sorted(p.name for p in tmp_path.iterdir())
    assert "core.log.moving" not in names and set(names) <= {"core.log", "core.log.1", "core.log.2", "core.log.3"}
    text = _all_text(tmp_path)
    assert [n for n in range(11) if f" A{n} " not in text] == [] and [n for n in range(12) if f" B{n} " not in text] == []
    oldest = max(names)  # the half-moved file's lines are the oldest
    assert " A0 " in (tmp_path / oldest).read_text(encoding="utf-8")


def test_the_first_line_describes_the_system_as_the_platform_layer_does_and_reads_as_before_on_a_mac(monkeypatch):
    """Part 3, spec decision 5: the line is built on `system_details()`, the one way LeafPeek describes the system. On a Mac its
    words are exactly the old line's (`macOS <version> (<processor>)`)."""
    import platform as python_platform
    import sys

    from leafpeek import platform

    python = ".".join(map(str, sys.version_info[:3]))
    assert logs.started_line() == f"LeafPeek {leafpeek.__version__} started, with Python {python} on {platform.system_details()}"
    assert logs.started_line("LeafPeek's overlay").startswith("LeafPeek's overlay ")
    monkeypatch.setattr(python_platform, "system", lambda: "Darwin")
    monkeypatch.setattr(python_platform, "mac_ver", lambda: ("26.1", ("", "", ""), "arm64"))
    monkeypatch.setattr(python_platform, "machine", lambda: "arm64")
    assert logs.started_line().endswith(f"with Python {python_platform.python_version()} on macOS 26.1 (arm64)")

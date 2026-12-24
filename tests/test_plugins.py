"""The bridge between the host and its plugins, with real programs, some of which misbehave (tests/plugins)."""

from __future__ import annotations

import errno
import inspect
import json
import os
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

import leafpeek
from leafpeek.engine.state import Event
from leafpeek.engine.subscriptions import MOST, Subscriptions
from leafpeek.host import plugins as host
from leafpeek.host.driven import SamePython
from leafpeek.overlay import Text
from leafpeek.plugin import same_name, set_aside
from leafpeek.platform import posix
from system_help import alive
from unopenable import close_folder
import waiting

FOLDER = Path(__file__).parent / "plugins"
STATE = {"time": 1.0, "values": {"level": {"value": 41, "read_at": 1.0, "visible": True}}, "areas": {}, "scale": 1, "text_size": 1.0}


def pytest_generate_tests(metafunc):
    """A test that starts plugins with `start` runs both ways, as programs and in the host's own Python, unless `needs_a_program` says why
    it cannot run the second way. It is then left out, not skipped. A new test runs both ways until somebody writes a reason."""
    if "way" not in metafunc.fixturenames:
        return
    needs = metafunc.definition.get_closest_marker("needs_a_program")
    if needs is not None and not (len(needs.args) == 1 and isinstance(needs.args[0], str) and needs.args[0].strip()):
        raise pytest.UsageError(f"{metafunc.definition.nodeid}: needs_a_program needs the reason, in words")
    metafunc.parametrize("way", [None] if needs is not None else [None, SamePython], ids=["program"] if needs is not None else ["program", "same python"])


@pytest.fixture
def start(tmp_path, way):
    started = []

    def start(*names, sizes=None, collector=None, collects=(), changed=None, made=None):
        """`collects` names the plugins given leave to collect, as the host gives it to those in the development folder. `changed` are
        fields of every manifest to change. Each subscription a plugin makes is added to the list `made`."""
        events = Subscriptions()
        manifests = [replace(host.Manifest.read(FOLDER / n), **(changed or {})) for n in names]
        manifests = [replace(m, collects=True) if m.name in collects else m for m in manifests]

        def subscribe(kinds):
            subscription = events.subscribe(kinds)
            if made is not None:
                made.append(subscription)
            return subscription

        plugins = host.Plugins(manifests, tmp_path, subscribe, logs=tmp_path / "logs" / "plugins", sizes=sizes, collector=collector, run=way)
        started.append(plugins)
        return plugins, events

    yield start
    for plugins in started:
        plugins.close()


def until(plugins, true, seconds=10.0, now=time.monotonic, state=STATE):
    """Steps the plugins, as the host does, until `true()`. The bridge signals no event for what a test waits on, so it is
    polled; `now` gives the clock of each step."""
    def stepped():
        if true():
            return True
        plugins.step(now(), state)
        return False

    waiting.until(stepped, seconds, "the plugins, stepped as the host steps them, reached the state waited for")


def later(start=1000.0, step=0.5):
    """A test's clock that moves `step` seconds at each look, for `until`'s `now`."""
    clock = [start]

    def now():
        clock[0] += step
        return clock[0]

    return now


def log_of(tmp_path, name):
    path = tmp_path / "logs" / "plugins" / f"{name}.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def wait_for(true, seconds=10.0):
    waiting.until(true, seconds, "a plugin's log or files reached the state waited for (written on threads or by programs that"
                  " signal nothing)")


POSIX_GROUP = pytest.mark.skipif(os.name == "nt", reason="tests the POSIX process group; the job object has its own tests in "
                                                         "test_processes.py")


def pids_of(tmp_path, name):
    """The process ids an `orphans` or `escapes` test plugin wrote, once it has written them."""
    path = tmp_path / name / "pids"
    wait_for(path.exists)
    return [int(number) for number in path.read_text(encoding="utf-8").split()]


def written(tmp_path):
    """How many lines the `escapes` plugin's outside program has written so far, as it counts them in a file."""
    try:
        return int((tmp_path / "escapes" / "written").read_text(encoding="utf-8"))
    except (OSError, ValueError):  # not there yet, or being replaced
        return 0


def wrote_more(tmp_path, lines=3):
    """Waits until the `escapes` plugin's outside program has written `lines` more lines: it is still running and writing, and
    those lines have gone into the pipe after everything before. It signals nothing else, so its count is polled."""
    first = written(tmp_path)
    waiting.until(lambda: written(tmp_path) >= first + lines, 10, f"the outside program wrote {lines} more lines")


def stop_outside(tmp_path, run):
    """Asks the `escapes` plugin's outside program to end, and waits until `run` has read all of its output: from then on nothing
    of that run can reach its log."""
    (tmp_path / "escapes" / "stop").write_text("", encoding="utf-8")
    assert run.output_ended.wait(10), "the outside program's output did not end"


def threads_of(name):
    return [t for t in threading.enumerate() if t.is_alive() and t.name in (f"leafpeek plugin {name}", f"leafpeek log {name}")]


def after_line(text, line):
    """The lines of `text` after the first that contains `line`."""
    found = text.splitlines()
    return next((found[number + 1:] for number, each in enumerate(found) if line in each), [])


def exp(amount, sequence=1):
    return Event("exp_received", 1, 1.0, sequence, {"amount": amount, "party_bonus": False})


def label(x, y, text):
    """A plugin's `Text(x, y, text)` as the view holds it: a plain label in the neutral tone (today's white), with no mark."""
    return {"shape": "label", "x": x, "y": y, "text": text, "tone": "neutral", "mark": "none", "size": 12}


def row(plugin):
    """The texts of its rows' pieces (a button's is its label), from the drawing as the view holds it: `row` parts."""
    return [piece.get("button", piece.get("text")) for part in plugin.drawing.panel for piece in part["pieces"]]


def test_a_plugin_gets_values_events_and_clicks_and_saves_at_the_end(start, tmp_path):
    plugins, events = start("good")
    good = plugins.all[0]
    until(plugins, lambda: good.drawing.shapes == (label(1, 2, "41"),))
    events.publish([exp(5), exp(7, 2)])
    until(plugins, lambda: row(good) == ["seen 12", "Clear"])
    good.click("Clear")
    until(plugins, lambda: row(good) == ["seen 0", "Clear"])
    events.publish([exp(9)])
    until(plugins, lambda: row(good)[0] == "seen 9")
    plugins.close()
    assert json.loads((tmp_path / "good" / "saved.json").read_text(encoding="utf-8")) == [9]
    assert "| this must not get between the messages" in log_of(tmp_path, "good")
    assert not (tmp_path / "good" / "log.txt").exists()


@pytest.mark.needs_a_program("its plugin never returns")
@pytest.mark.timing
def test_misbehaving_plugins_do_not_disturb_the_others(start):
    plugins, events = start("crashes", "deaf", "stubborn", "nonsense", "good")
    good = plugins.all[-1]
    until(plugins, lambda: row(good))
    slowest = 0.0
    for i in range(1, 60):
        events.publish([exp(1, 100 * i + n) for n in range(40)])
        before = time.perf_counter()
        plugins.step(time.monotonic(), STATE)
        slowest = max(slowest, time.perf_counter() - before)
        time.sleep(0.02)
    until(plugins, lambda: row(good)[0] == f"seen {59 * 40}")
    assert slowest < 0.25
    assert "stopped" in plugins.all[0].problem and not plugins.all[3].drawing.shapes
    before = time.monotonic()
    plugins.close()
    assert time.monotonic() - before < host.PATIENCE + 1


def test_a_plugin_that_keeps_crashing_is_turned_off_and_can_be_turned_on_again(start):
    plugins, _ = start("crashes")
    crashing = plugins.all[0]
    until(plugins, lambda: not crashing.on, now=later())
    assert not crashing.on and "turned off" in crashing.problem
    crashing.turn(True)
    assert crashing.on and not crashing.problem


def test_turning_a_plugin_off_ends_it_and_takes_its_drawing_away(start, tmp_path):
    plugins, _ = start("good")
    good = plugins.all[0]
    until(plugins, lambda: row(good))
    good.turn(False)
    assert not row(good)
    until(plugins, lambda: (tmp_path / "good" / "saved.json").exists())
    good.turn(True)
    until(plugins, lambda: row(good))


def test_a_plugin_with_a_wrong_manifest_is_left_out(tmp_path):
    for name, text in (("fine", "title: Fine\ncommand: [python, main.py]"), ("wrong", "title: Wrong"), ("broken", "a: ["), ("empty", "title: Empty\ncommand: []")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text(text, encoding="utf-8")
    assert [m.title for m in host.find([tmp_path, tmp_path / "missing"])] == ["Fine"]


def test_a_plugin_whose_folder_cannot_be_opened_is_left_out_and_the_log_says_why(tmp_path, monkeypatch, caplog):
    """On Python 3.13 the search itself raised, so nothing started; 3.14 left the plugin out without a word. A folder without a
    plugin.yaml, and a file, are no plugins: nothing is said about them."""
    for name in ("closed", "fine"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text("title: Fine\ncommand: [python, main.py]", encoding="utf-8")
    (tmp_path / "core").mkdir()
    (tmp_path / "nothing").mkdir()
    (tmp_path / "notes.txt").write_text("a file", encoding="utf-8")
    close_folder(monkeypatch, tmp_path / "closed")
    assert [m.name for m in host.find([tmp_path])] == ["fine"]
    (told,) = [r.getMessage() for r in caplog.records]
    assert str(tmp_path / "closed") in told and "PermissionError: " in told


@pytest.mark.needs_a_program("its plugin never returns")
def test_a_plugin_that_hangs_is_started_again_and_its_drawing_goes_away(start, monkeypatch):
    monkeypatch.setattr(host, "STUCK", 0.3)
    plugins, _ = start("deaf")
    plugins.all[0].step(time.monotonic(), b"")
    big = {**STATE, "values": {"filler": {"value": "x" * 200_000, "read_at": 0.0, "visible": True}}}  # more than fits on the way
    until(plugins, lambda: "hangs" in plugins.all[0].problem, state=big)
    assert plugins.all[0].drawing == host.Drawing()


@pytest.mark.parametrize("shape", [{"x": float("nan")}, {"x": float("inf")}, {"y": 1e9}, {"text": "\ud800"}, {"text": "x" * 10_000}, {"size": None}, {"shape": "button"}])
def test_what_could_not_be_drawn_is_refused(shape):
    sound = {"shape": "text", "x": 1, "y": 2, "text": "hello", "colour": "#ffffff", "size": 12, "right": False}
    assert host.Drawing.of({"shapes": [sound], "panel": []}).shapes
    with pytest.raises(Exception):
        host.Drawing.of({"shapes": [{**sound, **shape}], "panel": []})


def test_a_command_that_cannot_run_turns_off_only_its_plugin(start):
    plugins, _ = start("good", "crashes")
    plugins.all[1].manifest = host.Manifest("bad", "Bad", ("a\0b",), FOLDER)
    until(plugins, lambda: row(plugins.all[0]))
    assert "could not start" in plugins.all[1].problem


@pytest.mark.needs_a_program("its plugin never returns")
def test_a_failure_in_the_bridge_itself_counts_as_a_crash_of_that_plugin(start, monkeypatch):
    plugins, _ = start("good", "deaf")
    until(plugins, lambda: row(plugins.all[0]))
    monkeypatch.setattr(plugins.all[1], "step", lambda *_: 1 / 0)
    plugins.step(time.monotonic(), STATE)
    assert "failed" in plugins.all[1].problem and row(plugins.all[0])


def count_checks(monkeypatch, plugins):
    """Counts each check of a drawing (`Drawing.of`) as it starts, and wakes whoever waits on the run's condition, so that a test
    can wait on it for the next check or for the run to settle."""
    checks = []
    check = host.Drawing.of

    def counted(message, *groups):
        checks.append(1)
        process = plugins.all[0]._process
        if process is not None:
            with process._changed:
                process._changed.notify_all()
        return check(message, *groups)

    monkeypatch.setattr(host.Drawing, "of", counted)
    return checks


@pytest.mark.needs_a_program("its plugin never returns")
def test_drawings_sent_without_a_pause_are_held_back(start, monkeypatch):
    """Criterion 4: a plugin that writes drawings without end gets at most two checked between two steps, and reads only as far
    as each renewal allows. Each step's `now` moves 0.1 s, so the share rule always has time on its side and no clock is waited on."""
    plugins, _ = start("flood")
    checks = count_checks(monkeypatch, plugins)
    renewing, stepped = [], host._Process.stepped

    def counted_from(process, now):  # the count just before the step renews, so that a check it starts counts for that step
        renewing.append(len(checks))
        stepped(process, now)

    monkeypatch.setattr(host._Process, "stepped", counted_from)
    flood, start_at = plugins.all[0], 1000.0
    for number in range(100):
        plugins.step(start_at + 0.1 * number, STATE)
        process = flood._process
        assert process is not None, flood.problem
        assert len(renewing) == number + 1
        before = renewing[-1]
        with process._changed:
            assert process._changed.wait_for(lambda: len(checks) - before >= 3 or getattr(process, "settled", False), 10), \
                "the run neither settled nor checked again within 10 seconds"
        assert len(checks) - before <= 2, f"{len(checks) - before} checks between two steps"
        if process.renewals >= 20:
            break
    assert process.renewals >= 20
    assert len(checks) <= 2 * process.renewals and process.renewals <= number + 1
    assert host.MOST_LINES * process.renewals <= process.lines_read <= host.MOST_LINES * (process.renewals + 1)


def test_no_pause_in_reading_plugin_output():
    """Criterion 1: nothing on the path from a plugin's output to its drawing waits for a set time."""
    import ast

    tree = ast.parse(Path(host.__file__).read_text(encoding="utf-8"))
    process = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Process")
    methods = {node.name: node for node in process.body if isinstance(node, ast.FunctionDef)}
    found = []
    for name in ("_read", "_read_line", "_check", "_check_once", "stepped"):
        for node in ast.walk(methods[name]) if name in methods else ():
            if not isinstance(node, ast.Call):
                continue
            called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            timed = [a for a in [*node.args, *(k.value for k in node.keywords)] if isinstance(a, ast.Constant) and isinstance(a.value, (int, float))]
            if called == "sleep" or (called in ("wait", "wait_for", "join") and (timed or (called == "wait_for" and len(node.args) > 1))):
                found.append(f"{name}: {called}")
    assert not found
    assert {"_read", "_read_line", "_check", "_check_once", "stepped"} <= methods.keys()


@pytest.mark.needs_a_program("its plugin reads standard input itself")
def test_a_burst_of_stale_drawings_does_not_delay_the_newest(start, tmp_path, monkeypatch):
    """Criterion 2: 500 drawings and then a newest one, in one write. The newest is shown within two steps of being read; the
    stale ones are dropped unchecked, all but a few."""
    plugins, _ = start("burst")
    checks = count_checks(monkeypatch, plugins)
    burst = plugins.all[0]
    said = lambda: [part["text"] for part in burst.drawing.panel]  # noqa: E731
    until(plugins, lambda: said() == ["quiet"])
    process = burst._process
    read = lambda: getattr(process, "lines_read", 0)  # noqa: E731  (so that today's code fails for its real reason, the time)
    lines, checked = read(), len(checks)
    (tmp_path / "burst" / "mode").write_text("burst", encoding="utf-8")
    seen = []  # before each step: lines read since the switch, and whether the newest is shown

    def newest():
        seen.append((read() - lines, said() == ["newest"]))
        return seen[-1][1]

    until(plugins, newest)
    steps = len(seen) - 1
    read_all = next(number for number, (read, _) in enumerate(seen) if read >= 501)
    assert len(checks) - checked < 2 * (steps + 1)
    assert len(checks) - checked + process.dropped == 501
    assert len(seen) - 1 - read_all <= 2, seen


def taker():
    """A plugin's run as far as reading its lines and checking its drawings goes, with no program behind it."""
    run = object.__new__(host._Process)
    run._name, run._title = "author", "Author's Plugin"
    run._on_collect = lambda message: None
    run._fresh_state()
    return run


def draw(text):
    return json.dumps({"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": text}]}).encode() + b"\n"


def shown(run):
    return [part["text"] for part in run.drawing.panel]


def test_a_collect_between_drawings_is_handled_and_only_the_newest_is_checked(monkeypatch):
    """Criterion 5."""
    run, collected, checked = taker(), [], []
    run._on_collect = collected.append
    check = host.Drawing.of
    monkeypatch.setattr(host.Drawing, "of", lambda message, *groups: checked.append(1) or check(message, *groups))
    run.stepped(1.0)
    run._read_line(draw("first"))
    run._read_line(json.dumps({"type": "collect", "kind": "stop"}).encode() + b"\n")
    run._read_line(draw("second"))
    assert collected == [{"type": "collect", "kind": "stop"}]
    assert run._check_once() and not run._check_once()
    assert shown(run) == ["second"] and len(checked) == 1 and run.dropped == 1


def test_an_unreadable_line_does_not_drop_a_waiting_drawing(caplog):
    """Criterion 9."""
    run = taker()
    run.stepped(1.0)
    run._read_line(draw("waiting"))
    run._read_line(b"{not json\n")
    assert run.refused.endswith(f"the drawing was not readable (LeafPeek {leafpeek.__version__})")
    assert run._check_once()
    assert shown(run) == ["waiting"] and run.dropped == 0 and not run.refused
    assert len([r for r in caplog.records if "drawing was refused" in r.getMessage()]) == 1


def test_a_click_s_extra_drawing_does_not_leave_the_plugin_a_step_behind():
    """Criterion 10: a click's step brings two drawings (the click's and the state's), and both are checked in it; each later
    step's one drawing is then checked at once."""
    run = taker()
    run.stepped(1.0)
    run._read_line(draw("click"))
    assert run._check_once() and shown(run) == ["click"]
    run._read_line(draw("state 1"))
    assert run._check_once() and shown(run) == ["state 1"]
    for number in range(2, 5):
        run.stepped(float(number))
        run._read_line(draw(f"state {number}"))
        assert run._check_once() and shown(run) == [f"state {number}"]
        assert not run._check_once()


def test_a_step_renews_only_within_the_share():
    """Criterion 11: a step renews a run's limits only if its work since the last renewal took at most a fifth of the time since."""
    run = taker()
    run.stepped(10.0)
    assert run.renewals == 1 and run.checks_left == host.MOST_CHECKS
    run.checks_left, run.work = 0, 1.0
    run.stepped(14.0)  # 1 s of work in 4 s: more than a fifth
    assert run.renewals == 1 and run.checks_left == 0
    run.stepped(15.0)  # 1 s in 5 s: a fifth
    assert run.renewals == 2 and run.checks_left == host.MOST_CHECKS and run.work == 0.0


def test_a_renewal_allows_two_checks_and_no_more():
    """Criterion 4, exactly: the flood test's plugin rarely gets the checker to its limit (the reader fills its own first), so the
    limit itself is shown here, one drawing at a time."""
    run = taker()
    run.stepped(1.0)
    for number in range(2):
        run._read_line(draw(f"drawing {number}"))
        assert run._check_once()
    run._read_line(draw("one too many"))
    assert not run._check_once() and shown(run) == ["drawing 1"]
    run.stepped(2.0)
    assert run._check_once() and shown(run) == ["one too many"]


def test_a_huge_line_each_step_counts_its_reading_as_work(monkeypatch):
    """A line far longer than LONGEST is read to its end and dropped. That reading counts as work and its bytes count against the
    limit, so a plugin that writes one each step is held to a fifth of the host's time like any other. Each `readline` here moves
    a stand-in clock by one second, so the work counted is exact."""
    clock, parts = [0.0], [b"x" * host.LONGEST] * 9 + [b"x" * 10 + b"\n"]

    class Output:
        def readline(self, size):
            clock[0] += 1.0
            return parts.pop(0) if parts else b""

    monkeypatch.setattr(host, "time", type("Clock", (), {"perf_counter": staticmethod(lambda: clock[0]), "monotonic": staticmethod(time.monotonic)}))
    run = taker()
    run._program = type("Program", (), {"stdout": Output()})()
    run.stepped(1.0)
    reader = threading.Thread(target=run._read, name="leafpeek test reader")
    reader.start()
    try:
        with run._changed:
            assert run._changed.wait_for(lambda: run._reader_held or run._reading_done, 10)
        assert run._reader_held and run.lines_read == 1 and run.refused
        assert run.work == 9.0  # the nine readings of the rest of the line (the first is the line's head, read before it is known)
        assert run.bytes_left == host.LONGEST - (9 * host.LONGEST + 11)
        run.stepped(1.0 + 44.0)  # 9 s of work in 44 s: more than a fifth
        assert run.renewals == 1 and run._reader_held
    finally:
        with run._changed:
            run._ending = True
            run._changed.notify_all()
        reader.join()


def test_a_refused_check_is_recorded_before_the_run_settles():
    """Whoever is woken when a check ends (as a test waiting for `settled` is) already sees its refusal."""
    run, seen = taker(), []

    class Watched(type(run._changed)):
        def notify_all(self):
            seen.append((run._checking, run.refused))
            super().notify_all()

    run._changed = Watched()
    run.stepped(1.0)
    run._read_line(json.dumps({"type": "draw", "shapes": [{"shape": "nothing"}], "panel": []}).encode() + b"\n")
    seen.clear()
    assert run._check_once()
    assert seen and all(refused for checking, refused in seen if not checking)
    assert run.refused


@pytest.mark.needs_a_program("its plugin reads standard input itself")
def test_a_run_s_threads_end_without_another_step(start, tmp_path, monkeypatch):
    """Criterion 7: a run whose checker waits for a renewal that never comes (no check is allowed at all here) still ends its
    threads when it is turned off, with no further step."""
    monkeypatch.setattr(host, "MOST_CHECKS", 0)
    (tmp_path / "burst").mkdir()
    (tmp_path / "burst" / "mode").write_text("burst", encoding="utf-8")
    plugins, _ = start("burst")
    checks = count_checks(monkeypatch, plugins)
    burst = plugins.all[0]
    plugins.step(1000.0, STATE)
    process = burst._process
    wait_for(lambda: process.lines_read == 501 and process._box is not None)
    threads = [t for t in threading.enumerate() if t.name == "leafpeek plugin burst"]
    assert len(threads) == 4  # writing, reading, checking, and reading its standard error
    burst.turn(False)
    wait_for(lambda: not any(t.is_alive() for t in threads))
    assert not checks and process.checks_left == 0 and not process.drawing.panel  # the checker never checked: it only waited


@pytest.mark.needs_a_program("its plugin reads standard input itself")
def test_a_run_closed_while_its_reader_is_held_says_goodbye(start, tmp_path, monkeypatch):
    """Criterion 8: closed while its reader waits at its limit, with no further step, it still gets its goodbye, saves, and
    stops by itself."""
    plugins, _ = start("flood_listening")
    count_checks(monkeypatch, plugins)
    flooding = plugins.all[0]
    plugins.step(1000.0, STATE)
    process = flooding._process
    with process._changed:
        assert process._changed.wait_for(lambda: process.settled, 10)
    threads = [t for t in threading.enumerate() if t.name == "leafpeek plugin flood_listening"]
    plugins.close()
    assert (tmp_path / "flood_listening" / "goodbye").read_text(encoding="utf-8") == "saved"
    assert process.how_it_ended() == "stopped with exit code 0"
    assert "forcibly" not in log_of(tmp_path, "flood_listening")
    wait_for(lambda: not any(t.is_alive() for t in threads))


def test_a_plugin_that_runs_well_again_has_no_problem(start, monkeypatch):
    monkeypatch.setattr(host, "STEADY", 0.2)
    plugins, _ = start("good")
    until(plugins, lambda: row(plugins.all[0]))
    plugins.all[0].crashed(time.monotonic(), "stopped")
    assert plugins.all[0].problem
    until(plugins, lambda: not plugins.all[0].problem)
    until(plugins, lambda: row(plugins.all[0]))


def test_too_many_buttons_or_letters_are_refused():
    def panel(part, count):
        return {"shapes": [], "panel": [{"colour": "#ffffff", "parts": [part] * count}]}

    for part, most in (({"button": "Go", "id": "go"}, host.MOST_BUTTONS), ({"text": "x" * 500}, host.MOST_LETTERS // 500)):
        host.Drawing.of(panel(part, most))
        with pytest.raises(ValueError):
            host.Drawing.of(panel(part, most + 1))


def test_today_s_drawing_reaches_a_display_converted():
    """UI parts item: the view is not a plugin message any more, so this checks the conversion rather than a round trip: today's
    row is a `row` part, monospaced, with no mark and the neutral tone for #ffe060; today's text is a label; data is unchanged."""
    from leafpeek.host.ui_parts import read
    message = {"shapes": [{"shape": "text", "x": 1, "y": 2, "text": "hello", "colour": "#ffffff", "size": 12, "right": False}], "data": {"exp": [1, 2.5, None]},
               "panel": [{"colour": "#ffe060", "parts": [{"text": "12 kills"}, {"button": "Reset", "id": "r"}]}]}
    view = json.loads(json.dumps(host.Drawing.of(message).to_json()))
    assert view == {"shapes": [label(1, 2, "hello")], "data": {"exp": [1, 2.5, None]}, "web_panel": None, "overview": None, "explains": [],
                    "panel": [{"type": "row", "pieces": [{"text": "12 kills"}, {"button": "Reset", "id": "r"}], "mono": True, "mark": "none", "tone": "neutral"}]}
    assert read(view)["panel"] == [{"type": "row", "tone": "neutral", "pieces": [{"text": "12 kills"}, {"button": "Reset", "id": "r"}], "mono": True,
                                    "mark": "none", "colour": None}]


@pytest.mark.parametrize("data", [float("nan"), {"a": [float("inf")]}, "x" * host.MOST_DATA, {"\ud800": 1}])
def test_data_that_a_browser_could_not_read_is_refused(data):
    with pytest.raises(ValueError):
        host.Drawing.of({"shapes": [], "panel": [], "data": data})


def test_a_click_that_is_not_a_button_goes_to_on_click_and_a_button_wins():
    from leafpeek.plugin import Button, Plugin, Row
    plugin, pressed, asked = Plugin(), [], []
    plugin.draw(lambda state: [Row(Button("search Opal", lambda: pressed.append(1)))])
    plugin.on_click(asked.append)
    plugin._out = open(os.devnull, "w", encoding="utf-8")
    plugin.receive({"type": "state", "time": 0.0, "values": {}, "areas": {}, "scale": 1.0, "text_size": 1.0})
    plugin.receive({"type": "click", "id": "search Opal"})
    plugin.receive({"type": "click", "id": "search Blue Potion"})
    assert pressed == [1] and asked == ["search Blue Potion"]


def test_the_manifest_s_on_is_read_although_yaml_turns_the_key_into_true(tmp_path):
    assert host.Manifest.read(FOLDER / "off").on is False and host.Manifest.read(FOLDER / "good").on is True
    assert host.Manifest.read(FOLDER / "counter").events == ()  # the stand-in of tests/test_host_settings.py asks for no events
    (tmp_path / "quoted").mkdir()
    (tmp_path / "quoted" / "plugin.yaml").write_text('title: Quoted\ncommand: [python, main.py]\n"on": false', encoding="utf-8")
    assert host.Manifest.read(tmp_path / "quoted").on is False
    (tmp_path / "wrong").mkdir()
    (tmp_path / "wrong" / "plugin.yaml").write_text("title: Wrong\ncommand: [python, main.py]\non: sometimes", encoding="utf-8")
    assert [m.name for m in host.find([tmp_path])] == ["quoted"]


def test_a_plugin_in_a_folder_named_core_is_not_started(tmp_path, caplog):
    for name in ("core", "fine"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]", encoding="utf-8")
    assert [m.name for m in host.find([tmp_path])] == ["fine"]
    assert "`core` names the core's settings" in caplog.text and str(tmp_path / "core") in caplog.text


def test_a_plugin_is_told_the_stint_of_each_event(start):
    plugins, events = start("stints")
    until(plugins, lambda: plugins.all[0].drawing.shapes == (label(1, 2, "none"),))  # started, and so subscribed
    events.publish([Event("level_up", 3, 1.0, 1, {"old": 41, "new": 42, "across_gap": False})])
    until(plugins, lambda: plugins.all[0].drawing.shapes == (label(1, 2, "3"),))


def level_up(stint, sequence=1):
    return Event("level_up", stint, 1.0, sequence, {"old": 41, "new": 42, "across_gap": False})


def test_a_plugin_on_at_the_start_gets_the_events_from_before_its_program_ran(start):
    """First events, criterion 1: the event comes before its first drawing, so no drawing is without it."""
    plugins, events = start("stints")
    events.publish([level_up(3)])
    until(plugins, lambda: plugins.all[0].drawing.shapes)
    assert plugins.all[0].drawing.shapes == (label(1, 2, "3"),)


def test_a_plugin_turned_on_later_gets_the_events_from_its_start_on(start):
    """First events, criterion 3."""
    made = []
    plugins, events = start("stints", changed={"on": False}, made=made)
    stints = plugins.all[0]
    plugins.step(time.monotonic(), STATE)
    assert made == []
    events.publish([level_up(3)])
    stints.turn(True)
    until(plugins, lambda: stints.drawing.shapes)
    assert stints.drawing.shapes == (label(1, 2, "none"),)
    events.publish([level_up(4, 2)])
    until(plugins, lambda: stints.drawing.shapes == (label(1, 2, "4"),))


@pytest.mark.parametrize("ran", [False, True], ids=["before its first step", "while it runs"])
def test_a_plugin_turned_off_and_on_gets_no_event_from_before(start, ran):
    """First events, criterion 4."""
    plugins, events = start("good")
    good = plugins.all[0]
    events.publish([exp(5)])
    if ran:
        until(plugins, lambda: row(good) == ["seen 5", "Clear"])
    good.turn(False)
    events.publish([exp(7, 2)])
    good.turn(True)
    until(plugins, lambda: row(good))
    assert row(good) == ["seen 0", "Clear"]
    events.publish([exp(9, 3)])
    until(plugins, lambda: row(good) == ["seen 9", "Clear"])


def test_a_start_that_fails_leaves_no_subscription_behind(start):
    """First events, criterion 5."""
    made = []
    plugins, events = start("stints", changed={"command": ("a\0b",)}, made=made)
    now = time.monotonic()
    plugins.step(now, STATE)
    assert "could not start" in plugins.all[0].problem
    events.publish([level_up(3)])
    assert len(made) == 1 and made[0].poll() == []
    plugins.step(now + 1.5, STATE)  # past the wait of 1 second after the first crash
    events.publish([level_up(4, 2)])
    assert len(made) == 2 and made[1].poll() == []


def test_too_many_events_before_the_first_step_count_as_a_crash_and_it_starts_again(start):
    """First events, criterion 6: publishing waits for nothing, and what waits is bounded."""
    plugins, events = start("stints")
    events.publish([level_up(3, n) for n in range(MOST + 1)])
    stints = plugins.all[0]
    plugins.step(time.monotonic() - 5.0, STATE)  # so that the steps below are past its wait
    assert "is too slow for its events" in stints.problem
    until(plugins, lambda: stints.drawing.shapes)
    assert stints.drawing.shapes == (label(1, 2, "none"),)


def test_closing_before_the_first_step_ends_the_subscriptions(start):
    made = []
    plugins, events = start("stints", "good", made=made)
    plugins.close()
    events.publish([level_up(3), exp(5, 2)])
    assert len(made) == 2 and [s.poll() for s in made] == [[], []]


def test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one(tmp_path, caplog):
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "plugin.yaml").write_text("title: Old\ncommand: [python, main.py]\nevents: [session_started]", encoding="utf-8")
    assert [m.name for m in host.find([tmp_path])] == ["old"]
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1 and str(tmp_path / "old") in warnings[0] and "stint_started" in warnings[0]


def test_plugin_on_given_an_old_event_name_says_the_new_one(capsys):
    from leafpeek.plugin import Plugin
    plugin, called = Plugin(), []
    assert plugin.on("session_started")(called.append) == called.append
    assert capsys.readouterr().err == "plugin.on asks for session_started, which is now called stint_started\n"
    plugin.on("session_ended")(called.append)
    assert capsys.readouterr().err == "plugin.on asks for session_ended, which is now called stint_ended\n"
    plugin.on("stint_started")(called.append)
    plugin.on("exp_received")(called.append)
    assert capsys.readouterr().err == ""
    plugin.receive({"type": "event", "event": {"kind": "session_started", "stint": 1, "time": 1.0, "sequence": 1, "data": {}}})
    assert len(called) == 1  # still kept under the name it was given


def test_a_plugin_reads_its_settings_and_is_told_when_they_change():
    from leafpeek.plugin import Plugin
    plugin, seen, told = Plugin(), [], []
    plugin.on_start(lambda: seen.append(dict(plugin.settings)))
    plugin.on_settings(told.append)
    assert dict(plugin.settings) == {}
    plugin.receive({"type": "hello", "protocol": 1, "data_folder": ".", "settings": {"lookback_days": 7}})
    assert seen == [{"lookback_days": 7}] and told == []
    plugin.receive({"type": "settings", "settings": {"lookback_days": 3}})
    assert plugin.settings["lookback_days"] == 3 and len(told) == 1 and told[0]["lookback_days"] == 3
    with pytest.raises(TypeError):
        plugin.settings["lookback_days"] = 1
    plugin.receive({"type": "something_new", "anything": 1})  # a message it does not know is ignored
    old = Plugin()
    old.receive({"type": "hello", "protocol": 1, "data_folder": "."})  # from a host without settings
    assert dict(old.settings) == {}


# Each plugin's log (the logs item: criteria 3 to 8).

import re  # noqa: E402

from leafpeek.host import logs  # noqa: E402

TIME = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} [+-]\d{4}"


def test_what_a_plugin_writes_on_standard_error_is_in_its_log_with_the_time(start, tmp_path):
    """Criterion 3."""
    plugins, _ = start("talks")
    talks = plugins.all[0]
    until(plugins, lambda: row(talks) == ["still talking"])
    wait_for(lambda: "(cut)" in log_of(tmp_path, "talks"))
    found = log_of(tmp_path, "talks").splitlines()
    assert re.fullmatch(TIME + r" LeafPeek: started \(LeafPeek .+, protocol 1\)", found[0])
    assert re.fullmatch(TIME + r" \| hello", found[1])
    assert found[2].endswith("| not \ufffd\ufffd UTF-8")
    assert found[3].endswith(" … (cut)") and found[3].count("y") < logs.LONGEST and len(found) == 4  # the rest of the long line is dropped
    assert not (tmp_path / "talks" / "log.txt").exists() and talks.on and not talks.problem


@pytest.mark.needs_a_program("in the host's own Python, what a plugin prints does hold up the host")
@pytest.mark.timing
def test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size(start, tmp_path, monkeypatch):
    """Criteria 4 (for a plugin's log) and 5."""
    # The plugin writes its 20 MB before it reads anything, so a busy computer can take longer than STUCK to read them all and the
    # host would end it as hung. This test is about the log's size and the host's step, not about that: the stuck limit has its
    # own tests (review round 2). The output stays far above the log's limit (10 KB and 2 older parts), so the cap is still proved.
    monkeypatch.setattr(host, "STUCK", 300)
    plugins, _ = start("loud", sizes=(10, 2))
    loud, slowest = plugins.all[0], 0.0
    end = time.monotonic() + 60
    while row(loud) != ["loud and done"]:
        assert time.monotonic() < end, "its drawing did not arrive"
        before = time.perf_counter()
        plugins.step(time.monotonic(), STATE)
        slowest = max(slowest, time.perf_counter() - before)
        time.sleep(0.1)
    assert slowest < 0.1 and loud.on and not loud.problem
    process = loud._process
    plugins.close()  # the drawing can arrive while up to a pipe's worth of its output is still unread: the files are listed once the
    assert process.output_ended.wait(30), "its output was not read to the end"  # reader has read to the end, not while it moves them
    folder = tmp_path / "logs" / "plugins"
    assert sorted(p.name for p in folder.iterdir()) == ["loud.log", "loud.log.1", "loud.log.2"]
    assert all(p.stat().st_size <= 10 * 1024 + 1100 for p in folder.iterdir())  # 10 KB and one line


def test_a_crash_is_in_the_plugin_s_log_after_its_last_lines_and_in_the_core_s(start, tmp_path, caplog):
    """Criterion 6, the first half."""
    caplog.set_level("INFO", "leafpeek")
    plugins, _ = start("crashes")
    crashing = plugins.all[0]
    until(plugins, lambda: crashing.problem)
    wait_for(lambda: "starting it again" in log_of(tmp_path, "crashes"))
    found = [line[len("2026-12-08 14:03:12.345 -0500 "):] for line in log_of(tmp_path, "crashes").splitlines()]
    assert found[0].startswith("LeafPeek: started") and found[1] == "| about to fail" and found[2] == "| Traceback (most recent call last):"
    assert found[-3:] == ["| RuntimeError: it fails on purpose", "LeafPeek: crashed: stopped with exit code 1", "LeafPeek: starting it again in 1 seconds"]
    warning = next(r.getMessage() for r in caplog.records if "crashed" in r.getMessage())
    assert warning.startswith("the plugin crashes crashed: stopped with exit code 1; starting it again in 1 seconds")
    assert logs.shown(tmp_path / "logs" / "plugins" / "crashes.log") in warning
    assert crashing.problem == "crashes stopped"  # what the player sees is as before


def test_a_plugin_turned_off_after_crashes_says_so_in_both_logs(start, tmp_path, caplog):
    """Criterion 6: after 5 crashes in the test's clock."""
    plugins, _ = start("crashes")
    crashing = plugins.all[0]
    until(plugins, lambda: not crashing.on, now=later())
    wait_for(lambda: "turned off after" in log_of(tmp_path, "crashes"))
    assert log_of(tmp_path, "crashes").splitlines()[-1].endswith("LeafPeek: turned off after 5 crashes in 10 minutes")
    assert log_of(tmp_path, "crashes").count("LeafPeek: crashed: stopped with exit code 1") == 5
    assert "turned off after 5 crashes in 10 minutes" in caplog.text


@pytest.mark.needs_a_program("its plugin starts programs")
@pytest.mark.timing
def test_a_crash_noticed_on_a_step_does_not_wait_for_output_that_never_ends(start, tmp_path):
    """Criterion 6: a program the plugin started keeps its standard error open after it crashed."""
    plugins, _ = start("forks")
    forks = plugins.all[0]
    slowest, crashed_at = 0.0, None
    end = time.monotonic() + 15
    while forks.manifest and time.monotonic() < end:
        before = time.perf_counter()
        plugins.step(time.monotonic(), STATE)
        took = time.perf_counter() - before
        if forks.problem and crashed_at is None:
            crashed_at, slowest = time.monotonic(), took
        if crashed_at is not None and forks._process is not None:
            break
        time.sleep(0.02)
    assert crashed_at is not None and forks._process is not None, "it was not started again"
    assert slowest < 0.1  # the step on which the crash was noticed
    assert time.monotonic() - crashed_at < 1 + 0.5  # started again on time
    wait_for(lambda: "starting it again in 1 seconds" in log_of(tmp_path, "forks"))
    assert "LeafPeek: crashed: stopped with exit code 4" in log_of(tmp_path, "forks")


@pytest.mark.needs_a_program("its plugin never returns")
def test_a_plugin_that_reads_nothing_and_one_that_does_not_end_say_so(start, tmp_path, monkeypatch):
    """Criterion 7. One after the other: with so short a wait, a busy computer could end the second for reading nothing as well."""
    monkeypatch.setattr(host, "PATIENCE", 0.5)
    big = {**STATE, "values": {"filler": {"value": "x" * 200_000, "read_at": 0.0, "visible": True}}}  # more than fits on the way
    with monkeypatch.context() as impatient:
        impatient.setattr(host, "STUCK", 0.3)
        plugins, _ = start("deaf")
        until(plugins, lambda: "hangs" in plugins.all[0].problem, state=big)
        wait_for(lambda: "crashed" in log_of(tmp_path, "deaf"))
        assert "LeafPeek: crashed: read nothing for 0.3 seconds, so it was ended" in log_of(tmp_path, "deaf")
        plugins.close()
    plugins, _ = start("stubborn")
    until(plugins, lambda: plugins.all[0]._process is not None)
    plugins.close()
    assert log_of(tmp_path, "stubborn").splitlines()[-1].endswith("LeafPeek: ended forcibly; it did not end within 0.5 seconds")


def test_turning_a_plugin_off_and_shutting_down_are_in_its_log(start, tmp_path, caplog):
    caplog.set_level("INFO", "leafpeek")
    plugins, _ = start("good")
    good = plugins.all[0]
    until(plugins, lambda: row(good))
    good.turn(False)
    good.turn(True)
    until(plugins, lambda: row(good))
    plugins.close()
    said = [line.split(" LeafPeek: ")[1] for line in log_of(tmp_path, "good").splitlines() if " LeafPeek: " in line]
    assert [s.split(" (")[0] for s in said] == ["started", "stopped", "started", "ended"]
    assert said[1] == "stopped (turned off by the player)" and said[3] == "ended (shut down)"
    core = [r.getMessage() for r in caplog.records if r.getMessage().startswith("the plugin good")]
    assert core == ["the plugin good started", "the plugin good was turned off by the player", "the plugin good started", "the plugin good ended (shut down)"]


def test_the_same_traceback_again_is_counted_not_printed(start, tmp_path):
    """Criterion 8."""
    plugins, _ = start("repeats")
    repeats = plugins.all[0]
    until(plugins, lambda: row(repeats) == ["Fail"])
    for _ in range(50):
        wait_for(lambda: repeats._process.waiting < host.MOST_CLICKS)  # with that many waiting, a click is not taken
        repeats.click("Fail")
    wait_for(lambda: repeats._process.waiting == 0)
    plugins.close()
    text = log_of(tmp_path, "repeats")
    assert text.count("Traceback (most recent call last):") == 1 and text.count("ValueError: the same mistake") == 1
    assert text.splitlines()[-2].endswith("| the same error again, 49 times")  # then LeafPeek's "ended (shut down)"


DIALOG = {"shape": "dialog", "x": 0, "y": 0, "width": 10, "height": 10}


def test_a_plugin_cannot_draw_a_dialog():
    """Settings window criterion 18: `Drawing.of` refuses the settings window's shape like any other wrong one, and the
    protocol's shapes are the three of today and the UI parts item's outline and label, never a dialog."""
    from leafpeek.plugin import SHAPES
    with pytest.raises(host.Wrong):
        host.Drawing.of({"shapes": [DIALOG], "panel": []})
    assert set(SHAPES) == {"box", "line", "text", "outline", "label"}


def test_nothing_of_a_running_plugin_s_drawing_with_a_dialog_is_drawn(tmp_path, caplog):
    """Criterion 18 through a running plugin: the drawing is refused whole, and the one before it stays."""
    folder = tmp_path / "plugins" / "windowed"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: windowed\ncommand: [python, main.py]\n", encoding="utf-8")
    first = json.dumps({"type": "draw", "shapes": [{"shape": "text", "x": 1, "y": 2, "text": "before", "colour": "#ffffff", "size": 12, "right": False}], "panel": []})
    then = json.dumps({"type": "draw", "shapes": [DIALOG, {"shape": "box", "x": 1, "y": 1, "width": 2, "height": 2, "colour": "#00ff00"}], "panel": []})
    # The refused drawing only once the first is shown: the host checks only the newest of drawings that arrive together.
    (folder / "main.py").write_text(f"import os, sys\nfor line in sys.stdin:\n    print({then!r} if os.path.exists('then') else {first!r}, flush=True)\n",
                                    encoding="utf-8")
    plugins = host.Plugins([host.Manifest.read(folder)], tmp_path / "data", Subscriptions().subscribe, logs=tmp_path / "logs" / "plugins")
    try:
        windowed = plugins.all[0]
        until(plugins, lambda: windowed.drawing.shapes == (label(1, 2, "before"),))
        (folder / "then").write_text("", encoding="utf-8")
        until(plugins, lambda: "windowed's drawing was refused: shape 1: a shape LeafPeek does not know" in caplog.text)
        assert windowed.drawing.shapes == (label(1, 2, "before"),)  # the refused drawing replaced nothing
        assert windowed.shown_problem.startswith("windowed's drawing was refused: shape 1")
    finally:
        plugins.close()


# Ending a plugin's own programs with it (the crashed-children item). The test plugins `orphans` and `escapes` end by themselves;
# these tests only ask whether a process is alive, and never signal one.


def crash(plugins, tmp_path, name, runs=None):
    """Starts the only plugin, waits for its programs' ids, makes it crash, and steps only until the crash is noticed, so that it
    is not started again. The ids. The run that crashed is added to `runs`, when given."""
    plugin = plugins.all[0]
    until(plugins, lambda: (tmp_path / name / "pids").exists())
    pids = pids_of(tmp_path, name)
    if runs is not None:
        runs.append(plugin._process)
    plugin.click("crash")
    until(plugins, lambda: plugin.problem)
    return pids


@pytest.mark.needs_a_program("its plugin starts programs")
def test_a_crash_ends_the_programs_the_plugin_started(start, tmp_path):
    """Criteria 1 and 2: both programs would sleep 30 seconds."""
    plugins, _ = start("orphans")
    pids = crash(plugins, tmp_path, "orphans")
    wait_for(lambda: not any(alive(pid) for pid in pids))
    wait_for(lambda: not threads_of("orphans"))


@pytest.mark.needs_a_program("its plugin starts programs")
@pytest.mark.parametrize("how", ["turn off", "close"])
def test_ending_politely_ends_the_programs_too(start, tmp_path, how):
    """Criterion 4."""
    plugins, _ = start("orphans")
    until(plugins, lambda: (tmp_path / "orphans" / "pids").exists())
    pids = pids_of(tmp_path, "orphans")
    if how == "turn off":
        plugins.all[0].turn(False)
    else:
        plugins.close()
    wait_for(lambda: not any(alive(pid) for pid in pids))
    wait_for(lambda: not [t for t in threads_of("orphans") if t.name == "leafpeek plugin orphans"])
    if how == "close":
        assert log_of(tmp_path, "orphans").splitlines()[-1].endswith("LeafPeek: ended (shut down)")


@pytest.mark.needs_a_program("its plugin starts programs")
@POSIX_GROUP
def test_the_group_is_ended_only_while_its_leader_is_unreaped(start, tmp_path, monkeypatch):
    """Criterion 5: the group's number is the run's own only while its program has not been reaped."""
    real, calls = os.killpg, []

    def spy(number, sig):
        try:
            os.waitid(os.P_PID, number, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            unreaped = True
        except ChildProcessError:
            unreaped = False
        calls.append((number, unreaped))
        return real(number, sig)

    monkeypatch.setattr(posix.os, "killpg", spy)
    plugins, _ = start("orphans", "good")
    orphans, good = plugins.all
    until(plugins, lambda: (tmp_path / "orphans" / "pids").exists() and row(good))
    first, second = orphans._process._program.pid, good._process._program.pid
    orphans.click("crash")
    until(plugins, lambda: orphans.problem)
    plugins.close()
    assert calls and all(unreaped for _, unreaped in calls)
    assert {number for number, _ in calls} == {first, second}


@pytest.mark.needs_a_program("it is about the program's own number")
@POSIX_GROUP
def test_a_program_collected_behind_the_host_s_back_is_not_signalled(start, monkeypatch, caplog):
    """Plan review 1, edit 1: once something else has reaped the program, its number may be another's, so nothing is signalled."""
    caplog.set_level("INFO", "leafpeek")
    calls = []
    monkeypatch.setattr(posix.os, "killpg", lambda number, sig: calls.append(number))
    plugins, _ = start("good")
    good = plugins.all[0]
    until(plugins, lambda: row(good))
    pid = good._process._program.pid
    good._process.send({"type": "goodbye"})
    os.waitpid(pid, 0)  # collected by the test, not by the host; `good` ends by itself on goodbye
    until(plugins, lambda: good.problem)
    assert calls == []
    assert any(r.getMessage().startswith("the plugin good had already been collected by something else") for r in caplog.records)


@pytest.mark.needs_a_program("its plugin starts programs")
def test_nothing_follows_leafpeek_s_line_about_a_crash(start, tmp_path):
    """Criterion 3. This proves the group is ended (step 3) more than the silencing (step 4); the `escapes` tests below prove that."""
    plugins, runs = start("orphans")[0], []
    crash(plugins, tmp_path, "orphans", runs)
    wait_for(lambda: "LeafPeek: starting it again in 1 seconds" in log_of(tmp_path, "orphans"))
    assert runs[0].output_ended.wait(10), "the crashed run's output did not end"  # from here on nothing of it can be added
    text = log_of(tmp_path, "orphans")
    assert text.splitlines()[-1].endswith("LeafPeek: starting it again in 1 seconds")
    assert not [line for line in after_line(text, "LeafPeek: crashed: stopped with exit code 4") if "| child still here" in line]


@pytest.mark.needs_a_program("its plugin starts programs")
def test_a_program_outside_the_group_is_left_alone_and_silent(start, tmp_path, monkeypatch):
    """Criterion 6: its program is in a session of its own, so it is not the plugin's to end; it ends by itself after 30 seconds,
    or when the test asks. OUTPUT_WAIT, for which the line about the crash waits for output that does not end here, is lowered."""
    monkeypatch.setattr(host, "OUTPUT_WAIT", 0.2)
    plugins, runs = start("escapes")[0], []
    [pid] = crash(plugins, tmp_path, "escapes", runs)
    wait_for(lambda: "LeafPeek: crashed:" in log_of(tmp_path, "escapes"))
    wrote_more(tmp_path)
    assert alive(pid)
    stop_outside(tmp_path, runs[0])
    assert not [line for line in after_line(log_of(tmp_path, "escapes"), "LeafPeek: crashed:") if "| child still here" in line]


@pytest.mark.needs_a_program("its plugin starts programs")
@pytest.mark.parametrize("which", [1, 3, 4])
def test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs(start, tmp_path, monkeypatch, which):
    """The item "end a plugin's program when the host fails to finish starting it", criteria 1 to 5. The `which`-th of the run's
    four threads cannot start: the first is the writer (so `hello` is never written), the third is the checker and the fourth
    reads standard error (for those two, the writer and reader run, and the plugin has started its two other programs)."""
    real_start, real_init = threading.Thread.start, host._Process.__init__
    real_killpg = getattr(os, "killpg", None)  # POSIX only: the spy below is for the process group
    counted, runs, calls = [0], [], []

    def failing_start(thread):
        if thread.name == "leafpeek plugin orphans":
            counted[0] += 1
            if counted[0] == which:
                if which >= 3:
                    wait_for((tmp_path / "orphans" / "pids").exists)
                raise RuntimeError("can't start new thread")
        return real_start(thread)

    def kept_init(self, *args, **kwargs):
        runs.append(self)
        real_init(self, *args, **kwargs)

    def spy(number, sig):
        try:
            os.waitid(os.P_PID, number, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            unreaped = True
        except ChildProcessError:
            unreaped = False
        calls.append((number, unreaped))
        return real_killpg(number, sig)

    monkeypatch.setattr(threading.Thread, "start", failing_start)
    monkeypatch.setattr(host._Process, "__init__", kept_init)
    if real_killpg is not None:
        monkeypatch.setattr(posix.os, "killpg", spy)
    try:
        plugins, _ = start("orphans")
        plugin = plugins.all[0]
        until(plugins, lambda: plugin.problem)
        program = runs[0]._program
        assert plugin.problem == "orphans could not start: can't start new thread"
        assert program.returncode is not None and not alive(program.pid)
        if which >= 3:
            pids = pids_of(tmp_path, "orphans")
            wait_for(lambda: not any(alive(pid) for pid in pids))
        if real_killpg is not None:
            assert calls == [(program.pid, True)]
        wait_for(lambda: not [t for t in threads_of("orphans") if t.name == "leafpeek plugin orphans"])
    finally:
        # Not part of what is tested: the test cleaning up after a failure, when the code under test has not ended the run, so
        # that nothing is left running for 30 seconds: the run's program and every program still in its group. It does nothing
        # once the run has been ended.
        monkeypatch.undo()
        program = runs[0]._program if runs and hasattr(runs[0], "_program") else None
        if program is not None and program.returncode is None:
            program.end_all()
            program.wait(5)


@pytest.mark.needs_a_program("its plugin starts programs")
def test_a_closed_plugin_log_is_not_opened_again(start, tmp_path, monkeypatch):
    """Criterion 7: the program outside the group goes on writing after the plugin was shut down. OUTPUT_WAIT, for which the line
    about the end waits for output that does not end here, is lowered."""
    monkeypatch.setattr(host, "OUTPUT_WAIT", 0.2)
    plugins, _ = start("escapes")
    until(plugins, lambda: (tmp_path / "escapes" / "pids").exists())
    [pid] = pids_of(tmp_path, "escapes")
    run = plugins.all[0]._process
    plugins.close()
    waiting.until(lambda: plugins.all[0]._log.stream is None, 10, "the plugin's log was closed (nothing signals it)")
    assert log_of(tmp_path, "escapes").splitlines()[-1].endswith("LeafPeek: ended (shut down)")
    path = tmp_path / "logs" / "plugins" / "escapes.log"
    path.unlink()
    wrote_more(tmp_path)
    assert alive(pid)  # it was still writing all the while
    stop_outside(tmp_path, run)
    assert not path.exists()


@pytest.mark.needs_a_program("its plugin starts programs")
def test_a_run_turned_off_is_silenced_once_its_output_had_its_time(start, tmp_path, monkeypatch):
    """Goal 3 for a run turned off, where LeafPeek writes no line about its end: after OUTPUT_WAIT, nothing of that run is added.
    OUTPUT_WAIT is lowered; the run is silenced when it has passed, and the outside program's lines written after are not added."""
    monkeypatch.setattr(host, "OUTPUT_WAIT", 0.2)
    plugins, _ = start("escapes")
    until(plugins, lambda: (tmp_path / "escapes" / "pids").exists())
    [pid] = pids_of(tmp_path, "escapes")
    run = plugins.all[0]._process
    plugins.all[0].turn(False)
    waiting.until(lambda: run._quiet, 10, "the run turned off was silenced (nothing signals it)")
    text = log_of(tmp_path, "escapes")  # a line is written, or not, under the same lock that silences
    wrote_more(tmp_path)
    assert alive(pid)  # still writing all the while
    stop_outside(tmp_path, run)
    assert log_of(tmp_path, "escapes") == text


@pytest.mark.parametrize("name, folded, expected", [
    ("Seller", "Seller", True), ("Seller", "Someone Else", False), ("SeIIer", "Seller", True),
    ("Seller", "SeIIer", True), ("IvoIl", "lvoll", True), ("Ivy", "lvoll", False), ("Sel", "Seller", False),
    (None, "Seller", None), ("", "Seller", None), ("Seller", None, None), ("Seller", "", None)])
def test_two_names_are_the_same_once_every_capital_i_is_a_lowercase_l(name, folded, expected):
    """The one rule both built-in plugins use to tell the player's own shop: a capital I and a lowercase l have the same
    pixels in the status bar's font, so the names are compared with every capital I written as a lowercase l."""
    assert same_name(name, folded) is expected


def test_set_aside_moves_a_file_to_a_free_name_and_never_replaces_one(tmp_path):
    path = tmp_path / "a.json"
    path.write_text("one", encoding="utf-8")
    assert set_aside(path) == tmp_path / "a-damaged.json"
    path.write_text("two", encoding="utf-8")
    assert set_aside(path) == tmp_path / "a-damaged-2.json"
    assert (tmp_path / "a-damaged.json").read_text(encoding="utf-8") == "one" and (tmp_path / "a-damaged-2.json").read_text(encoding="utf-8") == "two"
    assert not path.exists()


def test_set_aside_without_links_leaves_no_empty_file_when_the_new_one_cannot_be_closed(tmp_path, monkeypatch):
    """As in a browser, whose Python has no `os.link`."""
    from leafpeek import plugin as library
    path, close = tmp_path / "a.json", os.close
    path.write_text("one", encoding="utf-8")

    def closed(number):
        close(number)
        raise OSError(errno.EIO, "the disk failed")

    with monkeypatch.context() as patch:
        patch.delattr(library.os, "link")
        patch.setattr(library.os, "close", closed)
        with pytest.raises(OSError, match="the disk failed"):
            set_aside(path)
    assert [p.name for p in tmp_path.iterdir()] == ["a.json"] and path.read_text(encoding="utf-8") == "one"


def test_set_aside_moves_companions_to_the_same_new_name(tmp_path):
    path = tmp_path / "s.db"
    path.write_text("db", encoding="utf-8")
    (tmp_path / "s.db-journal").write_text("journal", encoding="utf-8")
    (tmp_path / "s-damaged.db-journal").write_text("old", encoding="utf-8")  # so s-damaged is not free, although s-damaged.db is
    assert set_aside(path, ("-journal", "-wal")) == tmp_path / "s-damaged-2.db"
    assert (tmp_path / "s-damaged-2.db").read_text(encoding="utf-8") == "db" and (tmp_path / "s-damaged-2.db-journal").read_text(encoding="utf-8") == "journal"
    assert (tmp_path / "s-damaged.db-journal").read_text(encoding="utf-8") == "old"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["s-damaged-2.db", "s-damaged-2.db-journal", "s-damaged.db-journal"]


def test_set_aside_moves_the_file_back_when_a_companion_cannot_be_moved(tmp_path, monkeypatch):
    from leafpeek import plugin as library
    path = tmp_path / "s.db"
    path.write_text("db", encoding="utf-8")
    (tmp_path / "s.db-journal").write_text("journal", encoding="utf-8")
    real = os.link

    def link(source, target):
        if str(source).endswith("-journal"):
            raise PermissionError("not allowed")
        real(source, target)

    monkeypatch.setattr(library.os, "link", link)
    with pytest.raises(OSError):
        set_aside(path, ("-journal",))
    assert path.read_text(encoding="utf-8") == "db" and (tmp_path / "s.db-journal").read_text(encoding="utf-8") == "journal"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["s.db", "s.db-journal"]


def test_set_aside_takes_the_next_name_when_another_program_made_it_meanwhile(tmp_path, monkeypatch):
    from leafpeek import plugin as library
    path = tmp_path / "a.json"
    path.write_text("mine", encoding="utf-8")
    real, calls = os.link, []

    def link(source, target):
        if not calls:  # another program makes the name between the look and the move
            (tmp_path / "a-damaged.json").write_text("other", encoding="utf-8")
        calls.append(target)
        real(source, target)

    monkeypatch.setattr(library.os, "link", link)
    assert set_aside(path) == tmp_path / "a-damaged-2.json"
    assert (tmp_path / "a-damaged.json").read_text(encoding="utf-8") == "other" and (tmp_path / "a-damaged-2.json").read_text(encoding="utf-8") == "mine"


def test_set_aside_reports_both_errors_when_a_move_cannot_be_undone(tmp_path, monkeypatch):
    from leafpeek import plugin as library
    path = tmp_path / "a.json"
    path.write_text("one", encoding="utf-8")
    real = os.unlink

    def unlink(target, *args, **kwargs):
        if str(target).endswith("a-damaged.json"):
            raise OSError(errno.EBUSY, "second refusal")
        if str(target).endswith("a.json"):
            raise PermissionError(errno.EACCES, "first refusal")
        return real(target, *args, **kwargs)

    monkeypatch.setattr(library.os, "unlink", unlink)
    with pytest.raises(PermissionError) as raised:
        set_aside(path)
    assert raised.value.errno == errno.EACCES
    assert "first refusal" in str(raised.value) and "second refusal" in str(raised.value)
    assert path.read_text(encoding="utf-8") == "one" and (tmp_path / "a-damaged.json").read_text(encoding="utf-8") == "one"


def doubling(n, name):
    """YAML in which `name` is a list of 2**(n-1) letters made from n small lists."""
    return "x0: &l0 [a]\n" + "".join(f"x{i}: &l{i} [*l{i-1}, *l{i-1}]\n" for i in range(1, n)) + f"{name}: *l{n-1}\n"


@pytest.mark.timing
@pytest.mark.parametrize("key", ["title", "command", "events"])
def test_a_manifest_value_that_grows_when_written_is_refused_quickly(tmp_path, key):
    """The fastest of five refusals after one unmeasured one, so that a busy machine does not fail it."""
    others = {"title": "title: T\n", "command": "command: [python, main.py]\n", "events": "events: [x]\n"}
    (tmp_path / "grows").mkdir()
    (tmp_path / "grows" / "plugin.yaml").write_text(doubling(20, key) + "".join(v for k, v in others.items() if k != key), encoding="utf-8")
    with pytest.raises(ValueError):
        host.Manifest.read(tmp_path / "grows")
    fastest = float("inf")
    for _ in range(5):
        start = time.perf_counter()
        with pytest.raises(ValueError):
            host.Manifest.read(tmp_path / "grows")
        fastest = min(fastest, time.perf_counter() - start)
    assert fastest < 1


def test_a_manifest_s_on_that_grows_when_written_gives_a_short_reason(tmp_path):
    (tmp_path / "grows").mkdir()
    (tmp_path / "grows" / "plugin.yaml").write_text(doubling(20, '"on"') + "title: T\ncommand: [python, main.py]\n", encoding="utf-8")
    with pytest.raises(ValueError) as error:
        host.Manifest.read(tmp_path / "grows")
    assert len(str(error.value)) < 300, len(str(error.value))


@pytest.mark.parametrize("text", ["title: T\ncommand: [python, main.py]\nevents: abc", "title: [a]\ncommand: [python, main.py]",
                                  "title: T\ncommand: python", "- title"])
def test_a_manifest_value_of_the_wrong_kind_is_refused(tmp_path, text):
    (tmp_path / "wrong").mkdir()
    (tmp_path / "wrong" / "plugin.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        host.Manifest.read(tmp_path / "wrong")


def test_a_manifest_with_a_number_or_true_or_false_for_text_is_read(tmp_path):
    (tmp_path / "numbers").mkdir()
    (tmp_path / "numbers" / "plugin.yaml").write_text("title: 5\ncommand: [python, 5]\n", encoding="utf-8")
    found = host.Manifest.read(tmp_path / "numbers")
    assert (found.title, found.command) == ("5", (sys.executable, "5"))
    assert host.Manifest.read(FOLDER / "off").title == "False"


# Collecting for a collection task: only the Development plugin may ask (design section 12.5).

class FakeCollector:
    def __init__(self, folder, pictures_from=None):
        self.folder, self.asked, self.pictures_from = folder, [], pictures_from

    ended = 0  # how often `end` was called: the plugin allowed to collect has ended

    def end(self):
        self.ended += 1

    def ask(self, message, answer):
        self.asked.append(dict(message))
        answer({"type": "collected", "task": "t", "kind": "capture", "status": "saved", "name": "t-1", "text": "saved t-1"})


def _lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


@pytest.mark.needs_a_program("only a program can collect")
def test_only_the_development_plugin_may_ask_to_collect(start, tmp_path, caplog):
    collector = FakeCollector(tmp_path / "tasks")
    plugins, _ = start("collector", collector=collector)
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    run = plugins.all[0]._process
    # Ordering markers: the plugin's third line comes after both requests, and the bridge counts a line once it has handled it;
    # the plugin writes `after_asking` on the first state it gets after its requests, and an answer would have reached it first.
    until(plugins, lambda: run.lines_read >= 3 and (tmp_path / "collector" / "after_asking").exists())
    assert collector.asked == [] and not (tmp_path / "collector" / "collected.jsonl").exists()
    said = [r.getMessage() for r in caplog.records if "asked to collect" in r.getMessage()]
    assert said == ["the plugin collector asked to collect pictures, which only the Development plugin may do"]


@pytest.mark.needs_a_program("only a program can collect")
def test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder(start, tmp_path):
    collector = FakeCollector(tmp_path / "tasks")
    plugins, _ = start("collector", collector=collector, collects={"collector"})
    until(plugins, lambda: len(_lines(tmp_path / "collector" / "collected.jsonl")) == 2)
    assert collector.asked == [{"type": "collect", "task": "t", "kind": "capture", "amount": 1}] * 2
    assert _lines(tmp_path / "collector" / "collected.jsonl")[0]["name"] == "t-1"
    assert json.loads((tmp_path / "collector" / "hello.json").read_text(encoding="utf-8"))["tasks_folder"] == str(tmp_path / "tasks")
    assert "pictures_from" not in json.loads((tmp_path / "collector" / "hello.json").read_text(encoding="utf-8"))  # the collector's is None


@pytest.mark.needs_a_program("only a program can collect")
def test_a_plugin_allowed_to_collect_is_told_where_the_pictures_come_from(start, tmp_path):
    plugins, _ = start("collector", collector=FakeCollector(tmp_path / "tasks", "windows"), collects={"collector"})
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    assert json.loads((tmp_path / "collector" / "hello.json").read_text(encoding="utf-8"))["pictures_from"] == "windows"


@pytest.mark.needs_a_program("only a program can collect")
def test_a_plugin_not_allowed_to_collect_is_not_told_the_tasks_folder(start, tmp_path):
    plugins, _ = start("collector", collector=FakeCollector(tmp_path / "tasks", "windows"))
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    hello = json.loads((tmp_path / "collector" / "hello.json").read_text(encoding="utf-8"))
    assert "tasks_folder" not in hello and "pictures_from" not in hello


@pytest.mark.needs_a_program("only a program can collect")
def test_a_plugin_allowed_to_collect_on_a_host_without_a_collector_is_not_told_the_tasks_folder(start, tmp_path, caplog):
    plugins, _ = start("collector", collects={"collector"})
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    hello = json.loads((tmp_path / "collector" / "hello.json").read_text(encoding="utf-8"))
    assert "tasks_folder" not in hello and "pictures_from" not in hello


def test_a_yaml_cannot_give_a_plugin_leave_to_collect():
    assert (FOLDER / "collector" / "plugin.yaml").read_text(encoding="utf-8").count("collects: true") == 1
    assert host.Manifest.read(FOLDER / "collector").collects is False


@pytest.mark.needs_a_program("only a program can collect")
def test_turning_the_development_plugin_off_ends_its_task_recording(start, tmp_path):
    collector = FakeCollector(tmp_path / "tasks")
    plugins, _ = start("collector", collector=collector, collects={"collector"})
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    plugins.all[0].turn(False)
    assert collector.ended == 1


@pytest.mark.needs_a_program("only a program can collect")
def test_a_crash_of_the_development_plugin_ends_its_task_recording(start, tmp_path):
    collector = FakeCollector(tmp_path / "tasks")
    plugins, _ = start("collector", collector=collector, collects={"collector"})
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    plugins.all[0].crashed(time.monotonic(), "stopped")
    assert collector.ended == 1


@pytest.mark.needs_a_program("only a program can collect")
def test_another_plugin_ending_ends_no_task_recording(start, tmp_path):
    collector = FakeCollector(tmp_path / "tasks")
    plugins, _ = start("collector", collector=collector)
    until(plugins, lambda: (tmp_path / "collector" / "hello.json").exists())
    plugins.all[0].turn(False)
    assert collector.ended == 0


class _CannotBeWaitedFor:
    """Stands for a system that cannot end the program: `wait` always finds it still running. The real program is ended."""

    def __init__(self, real):
        self.real, self.pid = real, real.pid
        self.stdin, self.stdout, self.stderr = real.stdin, real.stdout, real.stderr
        self.returncode = None

    def running(self):
        return self.real.running()

    def end_all(self):
        return self.real.end_all()

    def wait(self, timeout):
        return None

    def ask_to_stop(self):
        self.real.ask_to_stop()


@pytest.mark.needs_a_program("its plugin never returns")
def test_a_plugin_that_cannot_be_ended_is_left_with_one_warning_and_the_host_goes_on(start, monkeypatch, caplog):
    """Spec decision 2: no wait without a limit. Before, the host waited for such a program for ever."""
    caplog.set_level("WARNING", "leafpeek")
    real_processes, made = host.platform.processes(), []

    class Processes:
        def start(self, *args, **kwargs):
            made.append(_CannotBeWaitedFor(real_processes.start(*args, **kwargs)))
            return made[-1]

    monkeypatch.setattr(host.platform, "processes", Processes)
    monkeypatch.setattr(host, "ENDED_WAIT", 0.5)
    monkeypatch.setattr(host, "PATIENCE", 0.3)  # it never ends when asked; the time it is given first is not what is tested
    plugins, _ = start("stubborn")
    until(plugins, lambda: plugins.all[0]._process is not None and plugins.all[0]._process.running)
    process = plugins.all[0]._process
    try:
        before = time.monotonic()
        plugins.close()
        assert time.monotonic() - before < host.PATIENCE + host.ENDED_WAIT + 1
        warnings = [r.getMessage() for r in caplog.records if "could not be ended" in r.getMessage()]
        assert warnings == ["the plugin stubborn could not be ended: it was still running 0.5 seconds after it was ended; "
                            "LeafPeek goes on without it"]
        assert process.how_it_ended() == "could not be ended: still running 0.5 seconds after it was ended"
    finally:
        for child in made:
            child.real.end_all()
            child.real.wait(5)


def test_a_short_title_for_the_dock_is_read_and_a_wrong_one_ignored_with_one_log_line(tmp_path, caplog):
    """The new overlay layout's criterion 15: `short_title` is at most 16 letters of text; longer, or not text, the plugin still
    loads, with no short title and one log line naming the plugin and the field."""
    for name, value in (("fits", "Tracker"), ("long", "A title far too long"), ("number", "12"), ("listed", "[a]"), ("none", None)):
        (tmp_path / name).mkdir()
        line = "" if value is None else f"short_title: {value}\n"
        (tmp_path / name / "plugin.yaml").write_text(f"title: A plugin\ncommand: [python, main.py]\n{line}", encoding="utf-8")
    with caplog.at_level("WARNING", "leafpeek"):
        found = {m.name: m.short_title for m in host.find([tmp_path])}
    assert found == {"fits": "Tracker", "long": None, "number": None, "listed": None, "none": None}
    lines = [r.getMessage() for r in caplog.records]
    assert len(lines) == 3 and all("short_title" in line for line in lines)
    assert {name for name in ("long", "number", "listed") if any(name in line for line in lines)} == {"long", "number", "listed"}


# The library's ends and its handover, for a host that runs a plugin in its own Python (the item "host and shipped plugins without
# threads or programs").

def _failing_plugin():
    from leafpeek.plugin import Plugin
    plugin = Plugin()
    plugin.on_settings(lambda settings: 1 / 0)
    return plugin


def test_two_plugins_in_one_python_count_their_repeated_errors_apart(capsys):
    """Both fail with the same traceback, one three times and the other twice: each prints it once, and its own count at its end."""
    first, second = _failing_plugin(), _failing_plugin()
    for plugin in (first, second, first, second, first):
        plugin.receive({"type": "settings", "settings": {}})
    assert capsys.readouterr().err.count("ZeroDivisionError") == 2
    first.finish()
    assert capsys.readouterr().err == "the same error again, 2 times\n"
    second.finish()
    assert capsys.readouterr().err == "the same error again, 1 times\n"


def test_finishing_a_plugin_twice_saves_once(capsys):
    from leafpeek.plugin import Plugin
    plugin, saved = Plugin(), []
    plugin.on_end(lambda: 1 / 0)
    plugin.on_end(lambda: saved.append("saved"))
    plugin.finish()
    plugin.finish()
    assert saved == ["saved"] and capsys.readouterr().err.count("ZeroDivisionError") == 1


def test_run_hands_the_plugin_over_to_a_host_that_is_loading_it_and_reads_nothing(monkeypatch):
    from leafpeek import plugin as library
    plugin, taken, ended = library.Plugin(), [], []
    plugin.on_end(lambda: ended.append(1))

    class Unread:
        def __iter__(self):
            raise AssertionError("standard input was read")

    monkeypatch.setattr(sys, "stdin", Unread())
    monkeypatch.setattr(library, "_take", taken.append)
    out = sys.stdout
    plugin.run()
    assert taken == [plugin] and not ended and sys.stdout is out


@pytest.fixture
def no_link(monkeypatch):
    """Python without `os.link`, as in a browser, where it does not exist."""
    monkeypatch.delattr(os, "link")


def test_set_aside_without_os_link_takes_the_first_free_name(no_link, tmp_path):
    path = tmp_path / "s.db"
    for number, text in enumerate(("one", "two"), 1):
        path.write_text(text, encoding="utf-8")
        (tmp_path / "s.db-journal").write_text(f"journal {number}", encoding="utf-8")
        assert set_aside(path, ("-journal", "-wal")) == tmp_path / ("s-damaged.db" if number == 1 else "s-damaged-2.db")
    assert {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()} == {
        "s-damaged.db": "one", "s-damaged.db-journal": "journal 1", "s-damaged-2.db": "two", "s-damaged-2.db-journal": "journal 2"}


def test_set_aside_without_os_link_never_replaces_a_name_taken_after_the_look(no_link, tmp_path, monkeypatch):
    path, real, made = tmp_path / "a.json", Path.exists, []
    path.write_text("mine", encoding="utf-8")

    def exists(self, *args, **kwargs):
        there = real(self, *args, **kwargs)
        if not there and self.name == "a-damaged.json" and not made:  # made by another program just after it was found free
            made.append(self.write_text("other", encoding="utf-8"))
        return there

    monkeypatch.setattr(Path, "exists", exists)
    assert set_aside(path) == tmp_path / "a-damaged-2.json"
    assert {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()} == {"a-damaged.json": "other", "a-damaged-2.json": "mine"}


@pytest.mark.parametrize("cleaned", [True, False], ids=["the empty file is removed", "the empty file cannot be removed"])
def test_a_move_without_os_link_that_fails_leaves_the_file_and_says_why(no_link, tmp_path, monkeypatch, cleaned):
    """Its new name is closed before the rename, which Windows would otherwise refuse, and the rename's own error is the one raised."""
    path, opened, closed = tmp_path / "a.json", [], []
    path.write_text("mine", encoding="utf-8")
    real_open, real_close = os.open, os.close

    def refuse(source, target):
        assert opened and set(opened) <= set(closed), "the new file is still open"
        raise PermissionError(errno.EACCES, "first refusal")

    def unlink(target, *args, **kwargs):
        raise OSError(errno.EBUSY, "second refusal")

    monkeypatch.setattr(os, "open", lambda *args, **kwargs: opened.append(real_open(*args, **kwargs)) or opened[-1])
    monkeypatch.setattr(os, "close", lambda number: closed.append(number) or real_close(number))
    monkeypatch.setattr(os, "replace", refuse)
    if not cleaned:
        monkeypatch.setattr(os, "unlink", unlink)
    with pytest.raises(PermissionError, match="first refusal"):
        set_aside(path)
    monkeypatch.undo()
    assert path.read_text(encoding="utf-8") == "mine"
    assert (tmp_path / "a-damaged.json").exists() is not cleaned


def test_an_attribute_error_from_os_link_itself_is_passed_on(tmp_path, monkeypatch):
    """Only a Python without `os.link` moves a file the other way, not one whose `os.link` fails with the same kind of error."""
    path = tmp_path / "a.json"
    path.write_text("mine", encoding="utf-8")

    def link(source, target):
        raise AttributeError("a fault inside os.link")

    monkeypatch.setattr(os, "link", link)
    with pytest.raises(AttributeError, match="a fault inside"):
        set_aside(path)
    assert [p.name for p in tmp_path.iterdir()] == ["a.json"]


# Another kind of run in place of a program (leafpeek/host/driven.py), and what that settled for programs.

OWNER = """
import queue, sys
from pathlib import Path
import leafpeek, leafpeek.plugins
from leafpeek.host import plugins as bridge
from leafpeek.host.host import Host
data, seen = Path(sys.argv[2]), queue.SimpleQueue()
leafpeek.plugins.__file__ = str(data / "none" / "__init__.py")  # without the plugins that come with LeafPeek

def told(name, what):
    real = getattr(bridge.Running, name)
    def then_tell(self, *given):
        real(self, *given)
        if self._process is not None or name == "turn":
            seen.put(what(self))
    setattr(bridge.Running, name, then_tell)

told("step", lambda plugin: plugin._process._program.pid)
told("turn", lambda plugin: "turned")
host = Host(leafpeek.PushInput(), data / "host", [Path(sys.argv[1])])
host.start()
print(seen.get(timeout=30), flush=True)
host.send({"type": "turn", "plugin": "stubborn", "on": False})
while seen.get(timeout=30) != "turned":
    pass
host.stop()
"""


def test_a_plugin_turned_off_just_before_the_program_ends_is_still_ended(tmp_path):
    """A player's click turns a plugin off, and LeafPeek stops at once. This plugin does not end when asked, and would run 60 seconds more.
    Python waits at its end for the thread that ends the plugin only when that thread is no daemon. A new thread is of the kind of the one
    that makes it, which for a click is the host's own, a daemon: so the click goes through a running host here."""
    import shutil
    import subprocess
    shutil.copytree(FOLDER / "stubborn", tmp_path / "plugins" / "stubborn")
    manifest = tmp_path / "plugins" / "stubborn" / "plugin.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8") + "\non: true\n", encoding="utf-8")
    done = subprocess.run([sys.executable, "-c", OWNER, str(tmp_path / "plugins"), str(tmp_path)], capture_output=True, text=True, encoding="utf-8",
                          timeout=60, check=True)
    assert not alive(int(done.stdout)), done.stderr
    assert "the plugin stubborn was ended forcibly: it did not end within 2 seconds" in done.stderr


def test_python_does_not_wait_at_its_end_for_the_lines_about_a_crash(tmp_path):
    """They wait for the last output of the plugin's program, on a thread of their own. LeafPeek may end meanwhile, so it is a daemon."""
    plugins = host.Plugins([host.Manifest.read(FOLDER / "crashes")], tmp_path, Subscriptions().subscribe, logs=tmp_path / "logs" / "plugins")
    try:
        until(plugins, lambda: plugins.all[0].problem)
        assert plugins.all[0]._said.daemon
    finally:
        plugins.close()


def test_plugins_start_the_kind_of_run_they_are_given(tmp_path):
    made = []

    class Counted(host._Process):
        def __init__(self, *args, **more):
            made.append(self)
            super().__init__(*args, **more)

    plugins = host.Plugins([host.Manifest.read(FOLDER / "good")], tmp_path, Subscriptions().subscribe, run=Counted)
    try:
        until(plugins, lambda: row(plugins.all[0]))
        assert made == [plugins.all[0]._process]
    finally:
        plugins.close()


def _ways_of(name, test):
    """The ways in which pytest is told to run a test, or None for one that starts no plugins with `start`."""
    if not name.startswith("test_") or not {"start", "way"} & inspect.signature(test).parameters.keys():
        return None
    marks, given = {m.name: m for m in getattr(test, "pytestmark", [])}, []
    pytest_generate_tests(SimpleNamespace(fixturenames=["way"], definition=SimpleNamespace(nodeid=name, get_closest_marker=marks.get),
                                          parametrize=lambda _, ways, ids: given.extend(ways)))
    return given


def test_the_tests_that_need_a_program_are_the_reviewed_ones():
    """Criterion 4: the rest runs both ways, so that the two cannot drift apart. A name is added here with the reason on its test, once
    somebody looked whether it could run in the host's own Python."""
    ways = {name: found for name, test in list(globals().items()) if inspect.isfunction(test) and (found := _ways_of(name, test)) is not None}
    needs = {name for name, found in ways.items() if found == [None]}
    assert needs == {
        "test_a_burst_of_stale_drawings_does_not_delay_the_newest",
        "test_a_closed_plugin_log_is_not_opened_again",
        "test_a_crash_ends_the_programs_the_plugin_started",
        "test_a_crash_noticed_on_a_step_does_not_wait_for_output_that_never_ends",
        "test_a_crash_of_the_development_plugin_ends_its_task_recording",
        "test_a_failure_in_the_bridge_itself_counts_as_a_crash_of_that_plugin",
        "test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size",
        "test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder",
        "test_a_plugin_allowed_to_collect_is_told_where_the_pictures_come_from",
        "test_a_plugin_allowed_to_collect_on_a_host_without_a_collector_is_not_told_the_tasks_folder",
        "test_a_plugin_not_allowed_to_collect_is_not_told_the_tasks_folder",
        "test_a_plugin_that_cannot_be_ended_is_left_with_one_warning_and_the_host_goes_on",
        "test_a_plugin_that_hangs_is_started_again_and_its_drawing_goes_away",
        "test_a_plugin_that_reads_nothing_and_one_that_does_not_end_say_so",
        "test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs",
        "test_a_program_collected_behind_the_host_s_back_is_not_signalled",
        "test_a_program_outside_the_group_is_left_alone_and_silent",
        "test_a_run_closed_while_its_reader_is_held_says_goodbye",
        "test_a_run_s_threads_end_without_another_step",
        "test_a_run_turned_off_is_silenced_once_its_output_had_its_time",
        "test_another_plugin_ending_ends_no_task_recording",
        "test_drawings_sent_without_a_pause_are_held_back",
        "test_ending_politely_ends_the_programs_too",
        "test_misbehaving_plugins_do_not_disturb_the_others",
        "test_nothing_follows_leafpeek_s_line_about_a_crash",
        "test_only_the_development_plugin_may_ask_to_collect",
        "test_the_group_is_ended_only_while_its_leader_is_unreaped",
        "test_turning_the_development_plugin_off_ends_its_task_recording",
    }
    both = [name for name, found in ways.items() if found == [None, SamePython]]
    assert len(both) >= 17 and len(both) + len(needs) == len(ways)


def test_a_test_left_to_programs_without_a_reason_stops_the_run():
    @pytest.mark.needs_a_program(" ")
    def test_x(start):
        pass

    with pytest.raises(pytest.UsageError, match="needs the reason"):
        _ways_of("test_x", test_x)


def test_start_starts_the_kind_of_run_that_the_test_is_named_after(way, start):
    plugins, _ = start("good")
    until(plugins, lambda: row(plugins.all[0]))
    assert type(plugins.all[0]._process) is (way or host._Process)

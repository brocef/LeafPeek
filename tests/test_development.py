"""The Development plugin: collection task files, its panel, and that a packaged release leaves it out (docs/recordings.md,
"Collection tasks"). Task files and results are made in tmp_path; the repository's own tasks/ is only read."""

from __future__ import annotations

import json
import time
import tomllib
from pathlib import Path

import pytest

from conftest import make_frame
from leafpeek.devtools.development import tasks
from leafpeek.devtools.development.tasks import Panel, Task, TaskError, count, load, load_all, wrap
from leafpeek.frames.recording import RecordingWriter
from leafpeek.host import plugins as host
from leafpeek.plugin import Button

REPOSITORY = Path(__file__).resolve().parents[1]
WORK = "leafpeek.work/2026-12-10-some-item"
RECORDING = f"title: Shop scrolling\nwork: {WORK}\nkind: recording\ninstructions: Scroll the list.\n"
CAPTURE = f"title: Market-value item\nwork: {WORK}\nkind: capture\namount: 5\ndelay: 5\ninstructions: Rest the pointer on an item.\n"


def write(folder, name, text):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    return folder / name


def result(folder, task, name, notes=None, frames=1):
    with RecordingWriter(folder / task / name, notes=f"task {task}" if notes is None else notes, start=0) as writer:
        for n in range(frames):
            writer.frame(make_frame(seed=n, at=float(n)))


def texts(rows):
    return [" ".join(p.text if isinstance(p, Button) else str(p) for p in row.parts) for row in rows]


def buttons(rows):
    return [p.text for row in rows for p in row.parts if isinstance(p, Button)]


def press(rows, text):
    (button,) = [p for row in rows for p in row.parts if isinstance(p, Button) and p.text == text]
    return button


# Task files

def test_a_task_file_loads_with_its_defaults(tmp_path):
    task = load(write(tmp_path / "tasks", "shop-scrolling.yaml", RECORDING))
    assert task == Task("shop-scrolling", "Shop scrolling", WORK, "recording", 1, 120, 0, "Scroll the list.")
    capture = load(write(tmp_path / "tasks", "market-value-item.yaml", CAPTURE.replace("delay: 5\n", "")))
    assert (capture.amount, capture.delay, capture.seconds) == (5, 0, 0)


WRONG = [
    ("title", RECORDING.replace("title: Shop scrolling\n", "")),
    ("work", RECORDING.replace(f"work: {WORK}\n", "")),
    ("kind", RECORDING.replace("kind: recording\n", "")),
    ("instructions", RECORDING.replace("instructions: Scroll the list.\n", "")),
    ("colour", RECORDING + "colour: red\n"),
    ("kind", RECORDING.replace("kind: recording", "kind: video")),
    ("amount", RECORDING + "amount: 0\n"),
    ("amount", RECORDING + "amount: 51\n"),
    ("amount", RECORDING + "amount: true\n"),
    ("seconds", RECORDING + "seconds: 601\n"),
    ("delay", CAPTURE.replace("delay: 5", "delay: 31")),
    ("seconds", CAPTURE + "seconds: 60\n"),
    ("delay", RECORDING + "delay: 3\n"),
    ("title", RECORDING.replace("title: Shop scrolling", "title: " + "x" * 61)),
    ("instructions", RECORDING.replace("instructions: Scroll the list.", "instructions: " + "x" * 1001)),
    ("work", RECORDING.replace(f"work: {WORK}", "work: some item")),
    *(("platform", RECORDING + f"platform: {value}\n") for value in ("linux", "Mac", "''", "true", "1")),
]


@pytest.mark.parametrize(("field", "text"), WRONG)
def test_a_wrong_task_file_is_reported_with_its_file_and_field(tmp_path, field, text):
    with pytest.raises(TaskError) as raised:
        load(write(tmp_path / "tasks", "x.yaml", text))
    assert str(raised.value).startswith(f"tasks/x.yaml: {field} ")


@pytest.mark.parametrize("value", ["linux", "Mac", "''", "true", "1"])
def test_a_wrong_platform_names_the_three_it_may_be(tmp_path, value):
    with pytest.raises(TaskError) as raised:
        load(write(tmp_path / "tasks", "x.yaml", RECORDING + f"platform: {value}\n"))
    assert str(raised.value) == "tasks/x.yaml: platform must be mac, windows or any"


@pytest.mark.parametrize(("line", "platform"), [("platform: mac\n", "mac"), ("platform: windows\n", "windows"),
                                                ("platform: any\n", "any"), ("", "any")])
def test_a_task_s_platform_is_read_and_any_by_default(tmp_path, line, platform):
    assert load(write(tmp_path / "tasks", "x.yaml", RECORDING + line)).platform == platform


def test_a_task_file_that_is_not_a_list_of_names_and_values_is_reported(tmp_path):
    for text in ("- a\n- b\n", "title: [\n"):
        with pytest.raises(TaskError) as raised:
            load(write(tmp_path / "tasks", "x.yaml", text))
        assert str(raised.value).startswith("tasks/x.yaml: ")


def test_a_wrong_task_file_leaves_the_others_loaded(tmp_path):
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", RECORDING)
    write(folder, "b.yaml", RECORDING + "amount: 0\n")
    write(folder, "c.yaml", CAPTURE)
    write(folder, "notes.txt", "not a task")
    loaded, problems = load_all(folder)
    assert [t.id for t in loaded] == ["a", "c"] and len(problems) == 1 and problems[0].startswith("tasks/b.yaml: amount")


@pytest.mark.parametrize("name", ["Shop.yaml", "a.b.yaml", "-a.yaml", "a" * 61 + ".yaml"])
def test_a_task_file_whose_name_is_not_a_plain_id_is_refused(tmp_path, name):
    with pytest.raises(TaskError) as raised:
        load(write(tmp_path / "tasks", name, RECORDING))
    assert str(raised.value).startswith(f"tasks/{name}: its name")


def test_the_heading_names_the_kind_and_amount(tmp_path):
    assert load(write(tmp_path, "shop-scrolling.yaml", RECORDING)).heading == "(Recording x1) Shop scrolling"
    assert load(write(tmp_path, "market-value-item.yaml", CAPTURE)).heading == "(Capture x5) Market-value item"
    assert load(write(tmp_path, "market-value-item.yaml", CAPTURE + "platform: mac\n")).heading == "(Capture x5, Mac only) Market-value item"
    assert load(write(tmp_path, "shop-scrolling.yaml", RECORDING + "platform: windows\n")).heading == "(Recording x1, Windows only) Shop scrolling"
    assert load(write(tmp_path, "shop-scrolling.yaml", RECORDING + "platform: any\n")).heading == "(Recording x1) Shop scrolling"


def test_the_task_s_id_is_the_collector_s(tmp_path):
    from leafpeek.host.collecting import TASK

    assert tasks.TASK is TASK


def test_the_panel_counts_and_limits_as_the_collector_does():
    from leafpeek.host import collecting

    assert tasks.count is collecting.count and tasks.MOST_AMOUNT is collecting.MOST_AMOUNT


# Progress

def test_progress_counts_only_finished_results_of_that_task(tmp_path):
    results = tmp_path / "results"
    result(results, "t", "t-1")
    result(results, "t", "t-3")
    result(results, "t", "t-4", notes="task u")  # another task's notes
    result(results, "t", "t-5", frames=0)  # no picture
    result(results, "t", ".t-6")  # set aside
    result(results, "t", "x-7")
    (results / "t" / "t-8").mkdir()  # not a recording
    result(results, "u", "u-1")
    assert count(results, "t") == 2 and count(results, "u") == 1 and count(results, "v") == 0 and count(None, "t") == 0


# The panel

def panel_of(tmp_path, *files, results=None):
    folder = tmp_path / "tasks"
    for name, text in files:
        write(folder, name, text)
    return Panel(folder, results if results is not None else tmp_path / "results")


def test_the_panel_starts_on_the_first_unfinished_task_and_moves_between_tasks(tmp_path):
    results = tmp_path / "results"
    result(results, "a", "a-1")
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE), results=results)
    rows = panel.rows(0.0)
    assert texts(rows)[0] == "Development: task 2 of 2 Previous Next" and texts(rows)[1] == "(Capture x5) Market-value item: 0 of 5"
    press(rows, "Next").action()
    rows = panel.rows(0.0)
    assert texts(rows)[0].startswith("Development: task 1 of 2") and texts(rows)[1] == "(Recording x1) Shop scrolling: 1 of 1"
    press(rows, "Previous").action()
    assert texts(panel.rows(0.0))[0].startswith("Development: task 2 of 2")


# Which computer's pictures: a (Mac), b (Windows), c (any)

MAC, WINDOWS, ANY = (CAPTURE.replace("Market-value item", name) + line for name, line in
                     (("Task a", "platform: mac\n"), ("Task b", "platform: windows\n"), ("Task c", "")))
NOT_KNOWN = "Where the pictures come from is not known: check which computer each task is for."


def three(tmp_path):
    folder = tmp_path / "tasks"
    for name, text in (("a.yaml", MAC), ("b.yaml", WINDOWS), ("c.yaml", ANY)):
        write(folder, name, text)
    return folder


@pytest.mark.parametrize(("source", "shown", "not_shown"), [("windows", ["Task b", "Task c"], "Not shown: 1 task for Mac"),
                                                            ("mac", ["Task a", "Task c"], "Not shown: 1 task for Windows")])
def test_only_the_tasks_that_fit_are_shown_with_a_count_of_the_others(tmp_path, source, shown, not_shown):
    panel = Panel(three(tmp_path), tmp_path / "results", pictures_from=source)
    seen = []
    for _ in range(3):
        rows = panel.rows(0.0)
        assert texts(rows)[:2] == ["Development: task %d of 2 Previous Next" % (panel.index + 1), not_shown]
        assert NOT_KNOWN not in texts(rows)
        seen.append(texts(rows)[2].split(") ")[1].split(":")[0])
        press(rows, "Next").action()
    assert seen == [*shown, shown[0]]


def test_with_no_task_that_fits_the_panel_says_so_and_offers_no_button(tmp_path):
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", MAC)
    write(folder, "b.yaml", MAC.replace("Task a", "Task b"))
    write(folder, "z.yaml", RECORDING + "platform: linux\n")
    rows = Panel(folder, tmp_path / "results", pictures_from="windows").rows(0.0)
    assert texts(rows) == ["No collection tasks for pictures from Windows.", "Not shown: 2 tasks for Mac",
                           "tasks/z.yaml: platform must be mac, windows or any"]
    assert rows[2].colour == tasks.RED and buttons(rows) == []
    rows = Panel(folder, tmp_path / "results", pictures_from="mac").rows(0.0)
    assert texts(rows)[0] == "Development: task 1 of 2 Previous Next" and "Not shown" not in " ".join(texts(rows))


def test_when_the_source_is_not_known_every_task_is_shown_with_a_warning(tmp_path):
    rows = Panel(three(tmp_path), tmp_path / "results").rows(0.0)
    assert texts(rows)[:3] == ["Development: task 1 of 3 Previous Next", NOT_KNOWN, "(Capture x5, Mac only) Task a: 0 of 5"]
    rows = panel_of(tmp_path / "plain", ("a.yaml", RECORDING), ("b.yaml", CAPTURE)).rows(0.0)
    assert texts(rows) == ["Development: task 1 of 2 Previous Next", "(Recording x1) Shop scrolling: 0 of 1", "Scroll the list.",
                           "Start Recording"]


@pytest.mark.parametrize("source", ["linux", "", 5])
def test_a_panel_given_a_computer_other_than_mac_or_windows_treats_it_as_not_known(tmp_path, source):
    panel = Panel(three(tmp_path), tmp_path / "results", pictures_from=source)
    assert panel.pictures_from is None and panel.hidden == {}
    assert texts(panel.rows(0.0)) == texts(Panel(three(tmp_path), tmp_path / "results").rows(0.0))
    folder = tmp_path / "mac-only"
    write(folder, "a.yaml", MAC)
    rows = Panel(folder, tmp_path / "results", pictures_from=source).rows(0.0)
    assert texts(rows)[:3] == ["Development: task 1 of 1", NOT_KNOWN, "(Capture x5, Mac only) Task a: 0 of 5"]


def test_the_panel_starts_on_the_first_unfinished_task_that_fits(tmp_path):
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", MAC)
    write(folder, "c.yaml", ANY)
    panel = Panel(folder, tmp_path / "results", pictures_from="windows")
    assert panel.task.id == "c" and [t.id for t in panel.tasks] == ["c"] and panel.hidden == {"mac": 1}


@pytest.mark.parametrize(("hello", "expected"), [({"pictures_from": "windows"}, "windows"), ({"pictures_from": "mac"}, "mac"),
                                                 ({"pictures_from": "linux"}, None), ({"pictures_from": 5}, None),
                                                 ({"pictures_from": None}, None), ({}, None)])
def test_pictures_from_is_mac_or_windows_or_not_known(hello, expected):
    assert tasks.pictures_from({"type": "hello", **hello}) == expected


def test_the_panel_made_from_a_hello_shows_only_the_tasks_that_fit(tmp_path):
    folder, results = three(tmp_path), tmp_path / "results"
    panel = Panel.from_hello(folder, {"type": "hello", "tasks_folder": str(results), "pictures_from": "windows"})
    assert panel.results == results and texts(panel.rows(0.0))[:2] == ["Development: task 1 of 2 Previous Next",
                                                                        "Not shown: 1 task for Mac"]
    panel = Panel.from_hello(folder, {"type": "hello"})
    assert panel.results is None and texts(panel.rows(0.0))[:2] == ["Development: task 1 of 3 Previous Next", NOT_KNOWN]
    assert Panel.from_hello(folder, {"type": "hello", "tasks_folder": 5}).results is None


def test_previous_and_next_are_shown_only_with_more_than_one_task(tmp_path):
    rows = panel_of(tmp_path, ("a.yaml", RECORDING)).rows(0.0)
    assert texts(rows)[0] == "Development: task 1 of 1" and buttons(rows) == ["Start Recording"]


def test_a_collected_task_is_green_and_keeps_its_button(tmp_path):
    results = tmp_path / "results"
    result(results, "a", "a-1")
    rows = panel_of(tmp_path, ("a.yaml", RECORDING), results=results).rows(0.0)
    assert rows[1].colour == tasks.GREEN and buttons(rows) == ["Start Recording"]
    rows = panel_of(tmp_path / "other", ("a.yaml", RECORDING)).rows(0.0)
    assert rows[1].colour != tasks.GREEN


def test_capture_with_a_delay_counts_down_and_then_asks_once(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = sent.append
    panel.now = 100.0
    press(panel.rows(100.0), "Capture").action()
    for now in (100.0, 101.0, 102.5, 104.9):
        panel.tick(now)
        assert sent == []
    rows = panel.rows(102.5)
    assert "Capture in 3" in texts(rows) [-1] and buttons(rows) == ["Cancel"]
    panel.tick(105.0)
    panel.tick(105.5)
    assert sent == [{"type": "collect", "task": "b", "kind": "capture", "amount": 5}]
    assert buttons(panel.rows(105.5)) == ["Capture"]


def test_capture_without_a_delay_asks_at_once(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE.replace("delay: 5\n", "")))
    panel.send, panel.now = sent.append, 3.0
    press(panel.rows(3.0), "Capture").action()
    assert sent == [{"type": "collect", "task": "b", "kind": "capture", "amount": 5}]


def test_cancel_during_the_countdown_asks_nothing(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send, panel.now = sent.append, 100.0
    press(panel.rows(100.0), "Capture").action()
    press(panel.rows(101.0), "Cancel").action()
    for now in (104.0, 106.0, 200.0):
        panel.tick(now)
    assert sent == [] and buttons(panel.rows(200.0)) == ["Capture"]


def test_start_recording_asks_and_the_panel_shows_the_time_and_stop(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("a.yaml", RECORDING + "seconds: 240\n"), ("b.yaml", CAPTURE))
    panel.send, panel.now = sent.append, 10.0
    press(panel.rows(10.0), "Start Recording").action()
    assert sent == [{"type": "collect", "task": "a", "kind": "record", "seconds": 240, "amount": 1}]
    assert buttons(panel.rows(10.0)) == ["Stop Recording"]  # Previous and Next are hidden while it records
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "started", "name": "a-1", "text": "recording a-1"}, 10.5)
    rows = panel.rows(52.5)
    assert "recording 0:42 of 4:00 Stop Recording" in texts(rows) and buttons(rows) == ["Stop Recording"]
    press(rows, "Stop Recording").action()
    assert sent[-1] == {"type": "collect", "task": "a", "kind": "stop"}
    result(tmp_path / "results", "a", "a-1")
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "saved", "name": "a-1", "text": "saved a-1: 170 pictures"}, 53.0)
    rows = panel.rows(53.0)
    assert texts(rows)[1] == "(Recording x1) Shop scrolling: 1 of 1" and "saved a-1: 170 pictures" in texts(rows)
    assert buttons(rows) == ["Previous", "Next", "Start Recording"]


def test_a_recording_that_failed_part_way_is_counted_since_its_pictures_are_kept(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Start Recording").action()
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "started", "name": "a-1", "text": "recording a-1"}, 0.5)
    result(tmp_path / "results", "a", "a-1", frames=3)  # what was written before the disk filled
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "failed", "name": "a-1", "text": "a-1 could not be written"}, 9.0)
    assert texts(panel.rows(9.0))[1] == "(Recording x1) Shop scrolling: 1 of 1"


def test_previous_and_next_are_hidden_during_a_countdown(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Next").action()
    press(panel.rows(0.0), "Capture").action()
    assert buttons(panel.rows(1.0)) == ["Cancel"]


def test_a_refused_recording_gives_the_buttons_back(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Start Recording").action()
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "refused", "name": "", "text": "another recording is being saved (x)"}, 1.0)
    rows = panel.rows(1.0)
    assert buttons(rows) == ["Previous", "Next", "Start Recording"] and rows[-1].colour == tasks.RED


def test_an_answer_is_shown_for_ten_seconds_and_a_refusal_in_red(tmp_path):
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.answered({"type": "collected", "task": "b", "kind": "capture", "status": "saved", "name": "b-1", "text": "saved b-1"}, 0.0)
    assert texts(panel.rows(9.9))[-1] == "saved b-1" and panel.rows(9.9)[-1].colour != tasks.RED
    assert "saved b-1" not in texts(panel.rows(10.1))
    panel.answered({"type": "collected", "task": "b", "kind": "capture", "status": "refused", "name": "", "text": "there is no picture"}, 20.0)
    assert panel.rows(21.0)[-1].colour == tasks.RED


def test_the_stop_sent_at_start_is_answered_quietly(tmp_path):
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    before = texts(panel.rows(0.0))
    panel.answered({"type": "collected", "task": "", "kind": "stop", "status": "refused", "name": "", "text": "nothing is being recorded"}, 0.0)
    assert texts(panel.rows(0.0)) == before


def test_instructions_are_wrapped_into_rows_of_at_most_seventy_letters():
    text = " ".join(f"word{n}" for n in range(400))
    rows = wrap(text)
    assert len(rows) == 15 and all(len(r) <= 70 for r in rows) and rows[0].startswith("word0 word1 ")
    assert wrap("one\ntwo  three") == ["one two three"]


def test_a_numbered_step_begins_its_own_row():
    text = "Do this:\n1. Walk\n   left.\n2. Open Settings.\n- Then capture.\nPress Stop."
    assert wrap(text) == ["Do this:", "1. Walk left.", "2. Open Settings.", "- Then capture. Press Stop."]


def test_no_button_text_is_used_twice_in_any_state_of_the_panel(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE))
    panel.send, panel.now = lambda m: None, 0.0
    states = [panel.rows(0.0)]
    press(states[-1], "Start Recording").action()
    states.append(panel.rows(0.0))
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "started", "name": "a-1", "text": ""}, 0.0)
    states.append(panel.rows(1.0))
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "saved", "name": "a-1", "text": ""}, 1.0)
    press(panel.rows(1.0), "Next").action()
    states.append(panel.rows(1.0))
    press(states[-1], "Capture").action()
    states.append(panel.rows(1.0))
    for rows in states:
        assert len(buttons(rows)) == len(set(buttons(rows)))


def test_a_missing_tasks_folder_is_said_in_the_panel(tmp_path):
    rows = Panel(tmp_path / "nowhere", tmp_path / "results").rows(0.0)
    assert texts(rows) == [f"No tasks folder at {tmp_path / 'nowhere'}"]
    (tmp_path / "empty").mkdir()
    assert texts(Panel(tmp_path / "empty", tmp_path / "results").rows(0.0)) == ["No collection tasks."]


def test_a_wrong_task_file_is_listed_in_red(tmp_path):
    rows = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", RECORDING + "amount: 0\n")).rows(0.0)
    (wrong,) = [r for r in rows if texts([r])[0].startswith("tasks/b.yaml")]
    assert wrong.colour == tasks.RED


# The plugin itself, run as the host runs it

class FakeCollector:
    def __init__(self, folder):
        self.folder, self.asked = folder, []

    def ask(self, message, answer):
        self.asked.append(dict(message))


def test_the_development_plugin_runs_draws_its_panel_and_ends_a_leftover_recording(tmp_path):
    from dataclasses import replace

    from leafpeek.engine.subscriptions import Subscriptions

    manifest = replace(host.Manifest.read(REPOSITORY / "leafpeek" / "devtools" / "development"), collects=True)
    assert manifest.name == "development" and manifest.events == ()
    collector = FakeCollector(tmp_path / "results")
    plugins = host.Plugins([manifest], tmp_path / "plugin-data", Subscriptions().subscribe, collector=collector)
    state = {"time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
    try:
        end = time.monotonic() + 15
        while not plugins.all[0].drawing.panel:
            assert time.monotonic() < end, "no panel was drawn"
            plugins.step(time.monotonic(), state)
            time.sleep(0.05)
        first = plugins.all[0].drawing.panel
        assert collector.asked[:1] == [{"type": "collect", "task": "", "kind": "stop"}]  # a recording left from an earlier run ends
        words = json.dumps([p.to_json() if hasattr(p, "to_json") else str(p) for p in first])
        assert "Development" in words or "No collection tasks" in words
        if '"Next"' in words:
            plugins.all[0].click("Next")
            while plugins.all[0].drawing.panel == first:
                assert time.monotonic() < end, "Next changed nothing"
                plugins.step(time.monotonic(), state)
                time.sleep(0.05)
    finally:
        plugins.close()


# A packaged release

def test_the_development_plugin_is_left_out_of_the_package():
    found = tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]
    assert "leafpeek.devtools*" in found["packages"]["find"]["exclude"]
    patterns = [p for patterns in found.get("package-data", {}).values() for p in patterns]
    assert not [p for p in patterns if p.startswith("devtools")]


def test_nothing_outside_devtools_imports_from_it():
    used = [path for path in (REPOSITORY / "leafpeek").rglob("*.py")
            if "devtools" not in path.relative_to(REPOSITORY / "leafpeek").parts[:1] and "leafpeek.devtools" in path.read_text(encoding="utf-8")]
    assert used == []

"""The Development plugin: collection task files, its panel, and that a packaged release leaves it out (docs/recordings.md,
"Collection tasks"). Task files and results are made in tmp_path; the repository's own tasks/ is only read."""

from __future__ import annotations

import json
import time
import tomllib
from pathlib import Path

import pytest

import waiting as waits  # tests/waiting.py; this file has a `waiting` of its own

from conftest import make_frame
from leafpeek.devtools.development import tasks
from leafpeek.devtools.development.tasks import Panel, Task, TaskError, count, load, load_all, steps
from leafpeek.frames.recording import RecordingWriter
from leafpeek.host import collecting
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


def row_of(rows, start):
    """The one row whose text begins with `start`."""
    (found,) = [r for r in rows if texts([r])[0].startswith(start)]
    return found


def after_heading(rows):
    """The text of the row after the task's heading: its buttons, or the line standing in for them."""
    lines = texts(rows)
    (heading,) = [n for n, line in enumerate(lines) if line.startswith(("(Recording", "(Capture"))]
    return lines[heading + 1]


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
    assert texts(rows)[1] == "Development: task 2 of 2 Previous Next" and texts(rows)[2] == "(Capture x5) Market-value item: 0 of 5"
    press(rows, "Next").action()
    rows = panel.rows(0.0)
    assert texts(rows)[1].startswith("Development: task 1 of 2") and texts(rows)[2] == "(Recording x1) Shop scrolling: 1 of 1"
    press(rows, "Previous").action()
    assert texts(panel.rows(0.0))[1].startswith("Development: task 2 of 2")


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
        assert texts(rows)[1:3] == ["Development: task %d of 2 Previous Next" % (panel.index + 1), not_shown]
        assert NOT_KNOWN not in texts(rows)
        seen.append(texts(rows)[3].split(") ")[1].split(":")[0])
        press(rows, "Next").action()
    assert seen == [*shown, shown[0]]


def test_with_no_task_that_fits_the_panel_says_so_and_offers_no_button(tmp_path):
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", MAC)
    write(folder, "b.yaml", MAC.replace("Task a", "Task b"))
    write(folder, "z.yaml", RECORDING + "platform: linux\n")
    rows = Panel(folder, tmp_path / "results", pictures_from="windows").rows(0.0)
    assert texts(rows) == ["Report", "No collection tasks for pictures from Windows.", "Not shown: 2 tasks for Mac",
                           "tasks/z.yaml: platform must be mac, windows or any"]
    assert rows[3].tone == "bad" and buttons(rows) == ["Report"]
    rows = Panel(folder, tmp_path / "results", pictures_from="mac").rows(0.0)
    assert texts(rows)[1] == "Development: task 1 of 2 Previous Next" and "Not shown" not in " ".join(texts(rows))


def test_when_the_source_is_not_known_every_task_is_shown_with_a_warning(tmp_path):
    rows = Panel(three(tmp_path), tmp_path / "results").rows(0.0)
    assert texts(rows)[1:4] == ["Development: task 1 of 3 Previous Next", NOT_KNOWN, "(Capture x5, Mac only) Task a: 0 of 5"]
    rows = panel_of(tmp_path / "plain", ("a.yaml", RECORDING), ("b.yaml", CAPTURE)).rows(0.0)
    assert texts(rows) == ["Report", "Development: task 1 of 2 Previous Next", "(Recording x1) Shop scrolling: 0 of 1", "Start Recording",
                           "Scroll the list."]


@pytest.mark.parametrize("source", ["linux", "", 5])
def test_a_panel_given_a_computer_other_than_mac_or_windows_treats_it_as_not_known(tmp_path, source):
    panel = Panel(three(tmp_path), tmp_path / "results", pictures_from=source)
    assert panel.pictures_from is None and panel.hidden == {}
    assert texts(panel.rows(0.0)) == texts(Panel(three(tmp_path), tmp_path / "results").rows(0.0))
    folder = tmp_path / "mac-only"
    write(folder, "a.yaml", MAC)
    rows = Panel(folder, tmp_path / "results", pictures_from=source).rows(0.0)
    assert texts(rows)[1:4] == ["Development: task 1 of 1", NOT_KNOWN, "(Capture x5, Mac only) Task a: 0 of 5"]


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
    assert panel.results == results and texts(panel.rows(0.0))[1:3] == ["Development: task 1 of 2 Previous Next",
                                                                        "Not shown: 1 task for Mac"]
    panel = Panel.from_hello(folder, {"type": "hello"})
    assert panel.results is None and texts(panel.rows(0.0))[:2] == ["Development: task 1 of 3 Previous Next", NOT_KNOWN]
    assert Panel.from_hello(folder, {"type": "hello", "tasks_folder": 5}).results is None


def test_previous_and_next_are_shown_only_with_more_than_one_task(tmp_path):
    rows = panel_of(tmp_path, ("a.yaml", RECORDING)).rows(0.0)
    assert texts(rows)[1] == "Development: task 1 of 1" and buttons(rows) == ["Report", "Start Recording"]


def test_a_collected_task_is_green_and_keeps_its_button(tmp_path):
    results = tmp_path / "results"
    result(results, "a", "a-1")
    rows = panel_of(tmp_path, ("a.yaml", RECORDING), results=results).rows(0.0)
    assert rows[2].tone == "good" and buttons(rows) == ["Report", "Start Recording", "Discard Last"]
    rows = panel_of(tmp_path / "other", ("a.yaml", RECORDING)).rows(0.0)
    assert rows[2].tone == "neutral"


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
    assert "Capture in 3" in after_heading(rows) and buttons(rows) == ["Report", "Cancel"]
    panel.tick(105.0)
    panel.tick(105.5)
    assert sent == [{"type": "collect", "task": "b", "kind": "capture", "amount": 5}]
    assert buttons(panel.rows(105.5)) == ["Report", "Capture"]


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
    assert sent == [] and buttons(panel.rows(200.0)) == ["Report", "Capture"]


def test_start_recording_asks_and_the_panel_shows_the_time_and_stop(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("a.yaml", RECORDING + "seconds: 240\n"), ("b.yaml", CAPTURE))
    panel.send, panel.now = sent.append, 10.0
    press(panel.rows(10.0), "Start Recording").action()
    assert sent == [{"type": "collect", "task": "a", "kind": "record", "seconds": 240, "amount": 1}]
    assert buttons(panel.rows(10.0)) == ["Report", "Stop Recording"]  # Previous and Next are hidden while it records
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "started", "name": "a-1", "text": "recording a-1"}, 10.5)
    rows = panel.rows(52.5)
    assert "recording 0:42 of 4:00 Stop Recording" in texts(rows) and buttons(rows) == ["Report", "Stop Recording"]
    press(rows, "Stop Recording").action()
    assert sent[-1] == {"type": "collect", "task": "a", "kind": "stop"}
    result(tmp_path / "results", "a", "a-1")
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "saved", "name": "a-1", "text": "saved a-1: 170 pictures"}, 53.0)
    rows = panel.rows(53.0)
    assert texts(rows)[2] == "(Recording x1) Shop scrolling: 1 of 1" and "saved a-1: 170 pictures" in texts(rows)
    assert buttons(rows) == ["Report", "Previous", "Next", "Start Recording", "Discard Last"]


def test_a_recording_that_failed_part_way_is_counted_since_its_pictures_are_kept(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Start Recording").action()
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "started", "name": "a-1", "text": "recording a-1"}, 0.5)
    result(tmp_path / "results", "a", "a-1", frames=3)  # what was written before the disk filled
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "failed", "name": "a-1", "text": "a-1 could not be written"}, 9.0)
    assert texts(panel.rows(9.0))[2] == "(Recording x1) Shop scrolling: 1 of 1"


def test_previous_and_next_are_hidden_during_a_countdown(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Next").action()
    press(panel.rows(0.0), "Capture").action()
    assert buttons(panel.rows(1.0)) == ["Report", "Cancel"]


def test_a_refused_recording_gives_the_buttons_back(tmp_path):
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", CAPTURE))
    panel.send, panel.now = lambda m: None, 0.0
    press(panel.rows(0.0), "Start Recording").action()
    panel.answered({"type": "collected", "task": "a", "kind": "record", "status": "refused", "name": "", "text": "another recording is being saved (x)"}, 1.0)
    rows = panel.rows(1.0)
    assert buttons(rows) == ["Report", "Previous", "Next", "Start Recording"] and row_of(rows, "another recording").tone == "bad"


def test_an_answer_is_shown_for_ten_seconds_and_a_refusal_in_red(tmp_path):
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.answered({"type": "collected", "task": "b", "kind": "capture", "status": "saved", "name": "b-1", "text": "saved b-1"}, 0.0)
    assert row_of(panel.rows(9.9), "saved b-1").tone == "neutral"
    assert "saved b-1" not in texts(panel.rows(10.1))
    panel.answered({"type": "collected", "task": "b", "kind": "capture", "status": "refused", "name": "", "text": "there is no picture"}, 20.0)
    assert row_of(panel.rows(21.0), "there is no picture").tone == "bad"


def test_the_stop_sent_at_start_is_answered_quietly(tmp_path):
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    before = texts(panel.rows(0.0))
    panel.answered({"type": "collected", "task": "", "kind": "stop", "status": "refused", "name": "", "text": "nothing is being recorded"}, 0.0)
    assert texts(panel.rows(0.0)) == before


def test_instructions_are_sent_whole_one_row_a_step_for_the_overlay_to_wrap(tmp_path):
    """Spec criterion 20: 1000 letters in 3 steps give 3 rows, each asking to be wrapped, holding every word; none is dropped."""
    step = lambda n, count: f"{n}. " + " ".join(f"w{n}x{i:03}" for i in range(count))  # noqa: E731
    text = "\n".join([step(1, 40), step(2, 40), step(3, 39)])
    text += " " + "y" * (1000 - len(text) - 1)
    assert len(text) == 1000
    assert steps(text) == text.split("\n") and steps("one\ntwo  three") == ["one two three"]
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", f"title: Long\nwork: {WORK}\nkind: capture\ninstructions: |\n" + "".join(f"  {line}\n" for line in text.split("\n")))
    panel = Panel(folder, tmp_path / "results")
    rows = panel.rows(0.0)
    shown = [r for r in rows if r.parts and str(r.parts[0])[:2] in ("1.", "2.", "3.")]
    assert len(shown) == 3 and all(r.message().get("wrap") is True for r in shown)
    assert " ".join(texts(shown)).split() == text.split()


def test_a_numbered_step_begins_its_own_row():
    text = "Do this:\n1. Walk\n   left.\n2. Open Settings.\n- Then capture.\nPress Stop."
    assert steps(text) == ["Do this:", "1. Walk left.", "2. Open Settings.", "- Then capture. Press Stop."]


def panel_states(tmp_path):
    """The panel in each of the states a recording, a capture and a discard given up pass through, as lists of rows."""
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
    panel.tick(6.0)  # the countdown ends and the capture is asked for
    result(tmp_path / "results", "b", "b-1")
    panel.answered({"type": "collected", "task": "b", "kind": "capture", "status": "saved", "name": "b-1", "text": ""}, 7.0)
    states.append(panel.rows(7.0))
    press(states[-1], "Discard Last").action()
    states.append(panel.rows(7.0))
    press(states[-1], "Yes, Discard").action()
    states.append(panel.rows(7.0))
    panel.tick(67.0)  # no answer: the discard is given up
    states.append(panel.rows(67.0))
    return panel, states


def test_every_row_of_the_panel_asks_to_be_wrapped_in_a_tone(tmp_path):
    """Spec criterion 21: every row is a typed row with wrap, in tone bad where it was red, good where it was green, else
    neutral; the Report menu's rows too."""
    _, states = panel_states(tmp_path)
    panel = panel_of(tmp_path / "other", ("a.yaml", CAPTURE))
    menu = []
    for button in ("Report", "Unrecognized element", "Level"):
        menu.append(panel.rows(0.0))
        press(menu[-1], button).action()
    menu.append(panel.rows(0.0))
    for rows in [*states, *menu]:
        for row in rows:
            message = row.message()
            assert message["type"] == "row" and message["wrap"] is True and message["tone"] in ("bad", "good", "neutral"), message
    assert any(r.tone == "bad" for r in states[-1])  # the discard given up is said in red


def test_the_task_s_buttons_come_directly_under_its_heading_then_the_answer_then_the_instructions(tmp_path):
    """Spec criterion 22, in every state the walk above passes through."""
    _, states = panel_states(tmp_path)
    answered = 0
    for rows in states:
        lines = texts(rows)
        (heading,) = [n for n, line in enumerate(lines) if line.startswith(("(Recording", "(Capture"))]
        instructions = [n for n, line in enumerate(lines) if line in ("Scroll the list.", "Rest the pointer on an item.")]
        between = lines[heading + 1:instructions[0]]
        assert instructions == [len(lines) - 1] and 1 <= len(between) <= 2, lines
        assert any(word in between[0] for word in ("Start Recording", "Capture", "recording", "Discard")), lines
        answered += len(between) == 2
    assert answered >= 2  # the saved capture's answer, and the discard given up


def test_no_button_text_is_used_twice_in_any_state_of_the_panel(tmp_path):
    _, states = panel_states(tmp_path)
    assert ["Discard Last", "Yes, Discard"] == [b for b in ("Discard Last", "Yes, Discard") if any(b in buttons(r) for r in states)]
    for rows in states:
        assert len(buttons(rows)) == len(set(buttons(rows)))


def test_a_missing_tasks_folder_is_said_in_the_panel(tmp_path):
    rows = Panel(tmp_path / "nowhere", tmp_path / "results").rows(0.0)
    assert texts(rows) == ["Report", f"No tasks folder at {tmp_path / 'nowhere'}"]
    (tmp_path / "empty").mkdir()
    assert texts(Panel(tmp_path / "empty", tmp_path / "results").rows(0.0)) == ["Report", "No collection tasks."]


def test_a_wrong_task_file_is_listed_in_red(tmp_path):
    rows = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", RECORDING + "amount: 0\n")).rows(0.0)
    (wrong,) = [r for r in rows if texts([r])[0].startswith("tasks/b.yaml")]
    assert wrong.tone == "bad"


# The Report menu (docs/recordings.md, "Reports")

def test_without_a_tasks_folder_the_panel_is_as_before(tmp_path):
    """Criterion 1: a panel that may not collect has no Report row: these are the rows it drew before the menu, with the line
    standing in for the task's buttons under its heading."""
    folder = tmp_path / "tasks"
    write(folder, "a.yaml", RECORDING)
    write(folder, "b.yaml", CAPTURE)
    assert texts(Panel(folder, None).rows(0.0)) == [
        "Development: task 1 of 2 Previous Next", "(Recording x1) Shop scrolling: 0 of 1",
        "LeafPeek gave this plugin no tasks folder, so it cannot collect", "Scroll the list."]
    assert texts(Panel(tmp_path / "nowhere", None).rows(0.0)) == [f"No tasks folder at {tmp_path / 'nowhere'}"]
    (tmp_path / "empty").mkdir()
    assert texts(Panel(tmp_path / "empty", None).rows(0.0)) == ["No collection tasks."]


def test_the_menu_is_first_even_with_no_tasks(tmp_path):
    (tmp_path / "empty").mkdir()
    for folder in (tmp_path / "empty", tmp_path / "nowhere"):
        rows = Panel(folder, tmp_path / "results").rows(0.0)
        assert texts(rows)[0] == "Report" and buttons(rows) == ["Report"]
    rows = panel_of(tmp_path, ("b.yaml", CAPTURE)).rows(0.0)
    assert texts(rows)[0] == "Report"


KIND_ROWS = ["Item Map Level HP or MP", "EXP Mesos Job Name", "Gain message Something else"]


def test_the_menu_steps_through_its_levels_with_back(tmp_path):
    """Criterion 2."""
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    press(panel.rows(0.0), "Report").action()
    assert texts(panel.rows(0.0))[0] == "Report: Unrecognized element Hover not counted Back"
    press(panel.rows(0.0), "Unrecognized element").action()
    rows = panel.rows(0.0)
    assert texts(rows)[:4] == ["What was not recognized? Back", *KIND_ROWS] and all(len(r.parts) <= 4 for r in rows[1:4])
    press(rows, "Back").action()
    assert texts(panel.rows(0.0))[0] == "Report: Unrecognized element Hover not counted Back"
    press(panel.rows(0.0), "Back").action()
    assert texts(panel.rows(0.0))[0] == "Report"
    assert texts(panel.rows(0.0))[1].startswith("Development: task 1 of 1")


def choose(panel, kind, now):
    panel.tick(now)
    press(panel.rows(now), "Report").action()
    press(panel.rows(now), "Unrecognized element").action()
    press(panel.rows(now), kind).action()


def test_a_report_is_asked_for_after_the_countdown(tmp_path):
    """Criterion 3."""
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = sent.append
    choose(panel, "Level", 100.0)
    assert texts(panel.rows(100.0))[0] == "Report (Level) in 5 Cancel"
    panel.tick(103.2)
    assert texts(panel.rows(103.2))[0] == "Report (Level) in 2 Cancel" and sent == []
    panel.tick(105.0)
    panel.tick(105.5)
    assert sent == [{"type": "collect", "kind": "report", "about": "level", "readers": ["level_badge"]}]
    assert texts(panel.rows(105.5))[0] == "Saving the report…"


def test_cancel_asks_for_nothing(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = sent.append
    choose(panel, "Map", 100.0)
    press(panel.rows(101.0), "Cancel").action()
    for now in (104.0, 106.0, 200.0):
        panel.tick(now)
    assert sent == [] and texts(panel.rows(200.0))[0] == "Report" and "Capture" in buttons(panel.rows(200.0))


def test_no_capture_or_recording_button_while_a_report_counts_down_or_saves(tmp_path):
    for task, button in ((("b.yaml", CAPTURE), "Capture"), (("a.yaml", RECORDING), "Start Recording")):
        sent = []
        panel = panel_of(tmp_path / button, task)
        panel.send = sent.append
        choose(panel, "Item", 100.0)
        assert button not in buttons(panel.rows(100.0))
        panel.tick(105.0)
        assert texts(panel.rows(105.0))[0] == "Saving the report…" and button not in buttons(panel.rows(105.0))
        assert sent == [{"type": "collect", "kind": "report", "about": "item", "readers": ["inventory", "inventory_part", "shop", "player_shop", "descriptions"]}]
    # A task capture counting down shows Report, which then does nothing.
    panel = panel_of(tmp_path / "counting", ("b.yaml", CAPTURE))
    panel.send, panel.now = (lambda m: None), 0.0
    press(panel.rows(0.0), "Capture").action()
    press(panel.rows(1.0), "Report").action()
    assert texts(panel.rows(1.0))[0] == "Report" and buttons(panel.rows(1.0)) == ["Report", "Cancel"]


def test_a_hover_that_was_not_counted_is_reported_in_two_clicks(tmp_path):
    sent = []
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = sent.append
    press(panel.rows(100.0), "Report").action()
    panel.tick(100.0)
    old = press(panel.rows(100.0), "Hover not counted")
    old.action()
    assert texts(panel.rows(100.0))[0].startswith("Report (Hover not counted) in 5")
    panel.tick(102.0)
    old.action()  # a second click starts no new countdown
    panel.tick(105.0)
    assert sent == [{"type": "collect", "kind": "report", "about": "hover", "readers": ["player_shop", "descriptions"]}]


@pytest.mark.parametrize(("status", "red"), [("saved", False), ("refused", True), ("failed", True)])
def test_a_report_s_answer_is_shown_and_counts_nothing(tmp_path, status, red):
    """Criterion 4."""
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = lambda m: None
    choose(panel, "Level", 100.0)
    panel.tick(105.0)
    counts = dict(panel.counts)
    panel.answered({"type": "collected", "task": "", "kind": "report", "status": status, "name": "", "text": "the answer"}, 106.0)
    rows = panel.rows(115.9)
    assert texts(rows)[0] == "Report" and (row_of(rows, "the answer").tone == "bad") is red
    assert "the answer" not in texts(panel.rows(116.1)) and panel.counts == counts
    (tmp_path / "empty").mkdir()
    empty = Panel(tmp_path / "empty", tmp_path / "results")
    empty.answered({"type": "collected", "task": "", "kind": "report", "status": status, "name": "", "text": "the answer"}, 0.0)
    assert texts(empty.rows(1.0)) == ["Report", "No collection tasks.", "the answer"]


def test_every_reader_that_comes_with_leafpeek_is_named_by_a_kind():
    """Criterion 5: a new reader fails this until a kind of the menu names it."""
    from leafpeek.devtools.development.menu import KINDS
    from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
    readers = {reader.name for extension in BUILT_IN_EXTENSIONS for reader in extension.readers}
    assert {name for _, _, names in KINDS for name in names} == readers
    assert [text for _, text, _ in KINDS] == ["Item", "Map", "Level", "HP or MP", "EXP", "Mesos", "Job", "Name", "Gain message",
                                              "Something else"]


# Discard Last and the leftover row (docs/recordings.md, "Collection tasks")

def answer(panel, kind, status, task, name, now, text=""):
    panel.answered({"type": "collected", "task": task, "kind": kind, "status": status, "name": name, "text": text}, now)


def test_discard_last_is_offered_only_when_there_is_a_result_and_nothing_under_way(tmp_path):
    no_result = panel_of(tmp_path / "none", ("b.yaml", CAPTURE))
    assert "Discard Last" not in buttons(no_result.rows(0.0))
    results = tmp_path / "results"
    result(results, "b", "b-1")
    result(results, "a", "a-1")
    assert "Discard Last" not in buttons(panel_of(tmp_path / "unasked", ("b.yaml", CAPTURE), results=None).rows(0.0))
    unasked = Panel(tmp_path / "files", None)
    assert "Discard Last" not in buttons(unasked.rows(0.0))
    # A capture: beside Capture; not during its countdown, nor while it is written
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE), results=results)
    panel.send, panel.now = (lambda m: None), 0.0
    assert buttons(panel.rows(0.0)) == ["Report", "Capture", "Discard Last"]
    press(panel.rows(0.0), "Capture").action()
    assert "Discard Last" not in buttons(panel.rows(1.0))
    panel.tick(6.0)
    assert buttons(panel.rows(6.0)) == ["Report", "Capture"]
    result(results, "b", "b-2")
    answer(panel, "capture", "saved", "b", "b-2", 6.5)
    assert buttons(panel.rows(6.5)) == ["Report", "Capture", "Discard Last"]
    choose(panel, "Level", 10.0)
    assert "Discard Last" not in buttons(panel.rows(10.0))
    panel.tick(15.0)
    assert "Discard Last" not in buttons(panel.rows(15.0))
    # A recording: beside Start Recording; not while it records
    panel = panel_of(tmp_path / "rec", ("a.yaml", RECORDING), results=results)
    panel.send, panel.now = (lambda m: None), 0.0
    assert buttons(panel.rows(0.0)) == ["Report", "Start Recording", "Discard Last"]
    press(panel.rows(0.0), "Start Recording").action()
    assert "Discard Last" not in buttons(panel.rows(1.0))


def discard_panel(tmp_path, text=CAPTURE.replace("delay: 5\n", ""), task="a", frames=1, times=None):
    results = tmp_path / "results"
    if times is None:
        result(results, task, f"{task}-1", frames=frames)
    else:
        with RecordingWriter(results / task / f"{task}-1", notes=f"task {task}", start=0) as writer:
            for n, at in enumerate(times):
                writer.frame(make_frame(seed=n, at=at))
    sent = []
    panel = panel_of(tmp_path, (f"{task}.yaml", text), results=results)
    panel.send, panel.now = sent.append, 0.0
    return panel, sent


def test_discard_last_asks_first_and_keep_sends_nothing(tmp_path):
    panel, sent = discard_panel(tmp_path)
    press(panel.rows(0.0), "Discard Last").action()
    rows = panel.rows(0.0)
    assert after_heading(rows) == "Discard a-1 (1 picture)? Yes, Discard Keep" and buttons(rows) == ["Report", "Yes, Discard", "Keep"]
    press(rows, "Keep").action()
    assert after_heading(panel.rows(0.0)) == "Capture Discard Last" and sent == []


def test_a_recording_s_length_and_pictures_are_shown_before_discarding(tmp_path):
    panel, _ = discard_panel(tmp_path, text=RECORDING, times=[0.0, 1.0, 2.0, 3.0])
    press(panel.rows(0.0), "Discard Last").action()
    assert after_heading(panel.rows(0.0)).startswith("Discard a-1 (0:03, 4 pictures)?")
    (tmp_path / "results" / "a" / "a-1" / "recording.jsonl").write_text("not json\nnor this\n", encoding="utf-8")
    panel.keep()
    press(panel.rows(0.0), "Discard Last").action()
    assert after_heading(panel.rows(0.0)).startswith("Discard a-1 (cannot be read)?")


def test_yes_discard_sends_the_request_and_waits_for_the_answer(tmp_path):
    panel, sent = discard_panel(tmp_path)
    press(panel.rows(0.0), "Discard Last").action()
    press(panel.rows(0.0), "Yes, Discard").action()
    assert sent == [{"type": "collect", "kind": "discard", "task": "a", "name": "a-1", "amount": 5}]
    rows = panel.rows(0.5)
    assert after_heading(rows) == "Discarding a-1…" and buttons(rows) == ["Report"]
    folder = tmp_path / "results" / "a"
    (folder / "discarded").mkdir()
    (folder / "a-1").rename(folder / "discarded" / "a-1")
    answer(panel, "discard", "discarded", "a", "a-1", 1.0, "discarded a-1: 0 of 5 now")
    rows = panel.rows(1.0)
    assert texts(rows)[2] == "(Capture x5) Market-value item: 0 of 5" and texts(rows)[4] == "discarded a-1: 0 of 5 now"
    assert rows[4].tone == "neutral" and buttons(rows) == ["Report", "Capture"]
    answer(panel, "discard", "refused", "a", "a-1", 2.0, "a-1 is not there")
    assert row_of(panel.rows(2.0), "a-1 is not there").tone == "bad"


def test_previous_and_next_are_hidden_while_confirming_or_discarding(tmp_path):
    results = tmp_path / "results"
    result(results, "a", "a-1")
    panel = panel_of(tmp_path, ("a.yaml", CAPTURE), ("b.yaml", CAPTURE), results=results)
    panel.send, panel.now = (lambda m: None), 0.0
    assert "Next" in buttons(panel.rows(0.0))
    press(panel.rows(0.0), "Discard Last").action()
    assert "Next" not in buttons(panel.rows(0.0))
    panel.next()
    assert panel.task.id == "a"
    press(panel.rows(0.0), "Yes, Discard").action()
    assert "Next" not in buttons(panel.rows(0.0)) and "Previous" not in buttons(panel.rows(0.0))
    answer(panel, "discard", "discarded", "a", "a-1", 1.0)
    assert "Next" in buttons(panel.rows(1.0))


def test_a_late_discard_answer_changes_no_state(tmp_path):
    panel, _ = discard_panel(tmp_path)
    answer(panel, "discard", "discarded", "a", "a-1", 1.0, "discarded a-1: 0 of 5 now")
    rows = panel.rows(1.0)
    assert "discarded a-1: 0 of 5 now" in texts(rows) and "Capture" in buttons(rows)



# Answers end only their own waiting state, and each waiting state ends by itself (docs/recordings.md, "Collection tasks")

NO_DELAY = CAPTURE.replace("delay: 5\n", "")


def test_a_report_answer_leaves_an_open_menu_as_it_is(tmp_path):
    """Criterion 8: an answer for a report of an earlier run of the plugin."""
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = lambda m: None
    panel.tick(100.0)
    press(panel.rows(100.0), "Report").action()
    press(panel.rows(100.0), "Unrecognized element").action()
    answer(panel, "report", "saved", "", "", 101.0, "saved the report")
    assert panel.menu.level == "kinds" and "saved the report" in texts(panel.rows(101.0))
    press(panel.rows(101.0), "Level").action()
    due = panel.menu.due
    answer(panel, "report", "failed", "", "", 102.0, "it failed")
    assert (panel.menu.level, panel.menu.due) == ("counting", due)
    assert texts(panel.rows(102.0))[0].startswith("Report (Level) in") and "it failed" in texts(panel.rows(102.0))


def test_a_recording_answer_for_another_task_leaves_the_recording(tmp_path):
    """Criterion 9."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", RECORDING))
    panel.send, panel.now = (lambda m: None), 0.0
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-1", 1.0)
    answer(panel, "record", "saved", "b", "b-1", 2.0, "saved b-1")
    rows = panel.rows(3.0)
    assert (panel.recording, panel.since) == ("a", 1.0) and "Stop Recording" in buttons(rows)
    assert any(text.startswith("recording 0:02 of 2:00") for text in texts(rows))


def test_a_started_answer_while_nothing_records_sets_nothing(tmp_path):
    """Criterion 9."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send, panel.now = (lambda m: None), 0.0
    answer(panel, "record", "started", "a", "a-1", 1.0, "recording a-1")
    assert (panel.recording, panel.since) == (None, None) and "Start Recording" in buttons(panel.rows(1.0))


def test_a_discard_answer_for_another_result_leaves_discarding(tmp_path):
    """Criterion 10."""
    panel, _ = discard_panel(tmp_path)
    result(tmp_path / "results", "a", "a-2")
    panel._recount("a")
    press(panel.rows(0.0), "Discard Last").action()
    press(panel.rows(0.0), "Yes, Discard").action()
    answer(panel, "discard", "discarded", "a", "a-1", 1.0, "discarded a-1")
    assert panel.discarding == "a-2" and "Discarding a-2…" in texts(panel.rows(1.0))


def test_discard_last_stays_hidden_on_each_task_with_a_capture_being_written(tmp_path):
    """Criterion 1: captures with no countdown on two tasks, one after the other."""
    results = tmp_path / "results"
    result(results, "a", "a-1")
    result(results, "b", "b-1")
    panel = panel_of(tmp_path, ("a.yaml", NO_DELAY), ("b.yaml", NO_DELAY), results=results)
    panel.send, panel.now = (lambda m: None), 0.0
    press(panel.rows(0.0), "Capture").action()
    panel.next()
    assert "Discard Last" in buttons(panel.rows(0.0))
    press(panel.rows(0.0), "Capture").action()
    assert "Discard Last" not in buttons(panel.rows(0.0))
    panel.previous()
    assert panel.task.id == "a" and "Discard Last" not in buttons(panel.rows(0.0))
    answer(panel, "capture", "saved", "a", "a-2", 1.0)
    assert "Discard Last" in buttons(panel.rows(1.0))
    panel.next()
    assert "Discard Last" not in buttons(panel.rows(1.0))


def given_up(rows, start):
    """The answer row, which is red and begins with `start`."""
    found = row_of(rows, start)
    assert found.tone == "bad"
    return texts([found])[0]


def test_a_capture_with_no_answer_gives_discard_last_back_after_30_seconds(tmp_path):
    """Criterion 2."""
    panel, _ = discard_panel(tmp_path)
    panel.tick(10.0)
    press(panel.rows(10.0), "Capture").action()
    panel.tick(39.9)
    assert "Discard Last" not in buttons(panel.rows(39.9))
    panel.tick(40.0)
    rows = panel.rows(40.0)
    assert "Discard Last" in buttons(rows) and panel.capturing == {}
    assert given_up(rows, "No answer from LeafPeek about the capture for a") == (
        "No answer from LeafPeek about the capture for a after 30 seconds; check the core's log")


def test_two_captures_of_one_task_are_given_up_one_at_a_time(tmp_path):
    """Each capture is given up 30 seconds after it was asked for: the older one first, while the newer one is still waited for."""
    panel, _ = discard_panel(tmp_path)
    for at in (0.0, 20.0):
        panel.tick(at)
        press(panel.rows(at), "Capture").action()
    panel.tick(30.0)
    assert "Discard Last" not in buttons(panel.rows(30.0)) and panel.capturing == {"a": [20.0]}
    panel.tick(50.0)
    assert "Discard Last" in buttons(panel.rows(50.0)) and panel.capturing == {}


def test_a_started_answer_for_another_task_or_a_second_one_changes_nothing(tmp_path):
    """`started` sets when the recording began only for the task being recorded, and only once."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", RECORDING))
    panel.send, panel.now = (lambda m: None), 0.0
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-1", 1.0)
    until = panel.recording_until
    answer(panel, "record", "started", "b", "b-1", 5.0)
    answer(panel, "record", "started", "a", "a-2", 6.0)
    assert (panel.recording, panel.since, panel.recording_until) == ("a", 1.0, until)


def test_a_late_saved_of_a_recording_given_up_on_does_not_end_the_next_one(tmp_path):
    """Clips starts a new recording while the one before is still being written, so a recording given up on can be saved
    after the next one of the same task has started: only the next one's own answer, by its name, ends it."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send = lambda m: None
    panel.tick(0.0)
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-1", 1.0)
    panel.tick(241.0)  # 120 seconds, then as long again
    assert panel.recording is None
    press(panel.rows(242.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-2", 243.0)
    answer(panel, "record", "saved", "a", "a-1", 244.0, "saved a-1")
    rows = panel.rows(244.0)
    assert (panel.recording, panel.since, panel.recording_name) == ("a", 243.0, "a-2") and "Stop Recording" in buttons(rows)
    answer(panel, "record", "saved", "a", "a-2", 250.0, "saved a-2")
    assert panel.recording is None and "Start Recording" in buttons(panel.rows(250.0))


def test_before_started_a_saved_leaves_the_recording_waiting_and_a_refusal_ends_it(tmp_path):
    """A late `saved` of an earlier recording of the task, before this one's `started`, leaves it waiting; a refusal ends it."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send, panel.now = (lambda m: None), 0.0
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "saved", "a", "a-1", 1.0, "saved a-1")
    assert panel.recording == "a" and "starting the recording Stop Recording" in texts(panel.rows(1.0))
    answer(panel, "record", "refused", "a", "", 2.0, "another recording is being saved (a-1); try again when it ends")
    assert panel.recording is None and "Start Recording" in buttons(panel.rows(2.0))


def test_a_failure_before_started_ends_the_recording_at_once(tmp_path):
    """The host can answer `failed` with no `started` before it (when the result's number cannot be kept): it ends the wait at
    once rather than after 30 seconds."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send = lambda m: None
    panel.tick(0.0)
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "failed", "a", "a-1", 1.0, "it could not be done: disk full")
    rows = panel.rows(1.0)
    assert panel.recording is None and "Start Recording" in buttons(rows)
    assert row_of(rows, "it could not be done: disk full").tone == "bad"


@pytest.mark.parametrize("status", ["failed", "saved"])
@pytest.mark.parametrize("started", [False, True])
def test_a_late_answer_of_a_recording_given_up_on_never_ends_the_next_one(tmp_path, status, started):
    """A recording given up on after its `started` can still fail or be saved late: an answer with its name ends neither the
    next recording's wait for its `started` nor the wait for its result."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING))
    panel.send = lambda m: None
    panel.tick(0.0)
    press(panel.rows(0.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-1", 1.0)
    panel.tick(241.0)  # 120 seconds, then as long again
    assert panel.recording is None
    press(panel.rows(242.0), "Start Recording").action()
    if started:
        answer(panel, "record", "started", "a", "a-2", 243.0)
    answer(panel, "record", status, "a", "a-1", 244.0, f"{status} a-1")
    assert panel.recording == "a" and "Stop Recording" in buttons(panel.rows(244.0))
    assert panel.recording_name == ("a-2" if started else None)
    if not started:  # its own failure, before its `started`, still ends it
        answer(panel, "record", "failed", "a", "a-2", 245.0, "failed a-2")
        assert panel.recording is None


def test_a_recording_that_never_starts_is_given_up_after_30_seconds(tmp_path):
    """Criterion 3."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING), ("b.yaml", RECORDING))
    panel.send = lambda m: None
    panel.tick(5.0)
    press(panel.rows(5.0), "Start Recording").action()
    panel.tick(34.9)
    assert "starting the recording Stop Recording" in texts(panel.rows(34.9))
    panel.tick(35.0)
    rows = panel.rows(35.0)
    assert "Start Recording" in buttons(rows) and "Next" in buttons(rows) and "starting the recording Stop Recording" not in texts(rows)
    given_up(rows, "No answer from LeafPeek after 30 seconds: the recording may not have started")


@pytest.mark.parametrize(("seconds", "limit", "minutes"), [(60, 180.0, "2 minutes"), (300, 600.0, "5 minutes")])
def test_a_recording_is_waited_for_until_its_longest_time_and_as_long_again(tmp_path, seconds, limit, minutes):
    """Criterion 4: at least 2 minutes after its longest time, and at least as long again as the recording."""
    panel = panel_of(tmp_path, ("a.yaml", RECORDING + f"seconds: {seconds}\n"))
    panel.send = lambda m: None
    panel.tick(5.0)
    press(panel.rows(5.0), "Start Recording").action()
    answer(panel, "record", "started", "a", "a-1", 10.0)
    panel.tick(10.0 + limit - 0.1)
    assert "Stop Recording" in buttons(panel.rows(10.0 + limit - 0.1))
    panel.tick(10.0 + limit)
    rows = panel.rows(10.0 + limit)
    assert "Start Recording" in buttons(rows) and "Stop Recording" not in buttons(rows)
    assert f"for a {minutes} after its longest time" in given_up(rows, "No answer from LeafPeek about the recording")


def test_a_report_with_no_answer_is_given_up_after_60_seconds(tmp_path):
    """Criterion 5."""
    panel = panel_of(tmp_path, ("b.yaml", CAPTURE))
    panel.send = lambda m: None
    choose(panel, "Level", 100.0)
    panel.tick(105.0)
    panel.tick(164.9)
    assert texts(panel.rows(164.9))[0] == "Saving the report…"
    panel.tick(165.0)
    rows = panel.rows(165.0)
    assert texts(rows)[0] == "Report" and "Capture" in buttons(rows)
    given_up(rows, "No answer from LeafPeek about the report after 60 seconds")


def test_a_discard_with_no_answer_is_given_up_after_60_seconds(tmp_path):
    """Criterion 6."""
    results = tmp_path / "results"
    result(results, "a", "a-1")
    panel = panel_of(tmp_path, ("a.yaml", NO_DELAY), ("b.yaml", NO_DELAY), results=results)
    panel.send = lambda m: None
    panel.tick(10.0)
    press(panel.rows(10.0), "Discard Last").action()
    press(panel.rows(10.0), "Yes, Discard").action()
    panel.tick(69.9)
    assert "Discarding a-1…" in texts(panel.rows(69.9))
    panel.tick(70.0)
    rows = panel.rows(70.0)
    assert buttons(rows) == ["Report", "Previous", "Next", "Capture", "Discard Last"]
    assert given_up(rows, "No answer from LeafPeek about discarding a-1 after 60 seconds") == (
        "No answer from LeafPeek about discarding a-1 after 60 seconds; check the core's log and tasks/a/discarded/ in the data "
        "folder")


def waiting(panel):
    return ({k: list(v) for k, v in panel.capturing.items()}, panel.recording, panel.since, panel.discarding, panel.menu.level)


@pytest.mark.parametrize("kind", ["capture", "record", "report", "discard"])
def test_a_late_answer_after_giving_up_is_shown_and_counted(tmp_path, kind):
    """Criterion 7."""
    results = tmp_path / "results"
    result(results, "a", "a-1")
    text = RECORDING if kind == "record" else NO_DELAY
    panel = panel_of(tmp_path, ("a.yaml", text), results=results)
    panel.send = lambda m: None
    panel.tick(0.0)
    if kind == "capture":
        press(panel.rows(0.0), "Capture").action()
    elif kind == "record":
        press(panel.rows(0.0), "Start Recording").action()
    elif kind == "report":
        choose(panel, "Level", 0.0)
        panel.tick(5.0)
    else:
        press(panel.rows(0.0), "Discard Last").action()
        press(panel.rows(0.0), "Yes, Discard").action()
    panel.tick(1000.0)
    before = waiting(panel)
    assert before == ({}, None, None, None, "closed")
    if kind == "discard":
        (results / "a" / "discarded").mkdir()
        (results / "a" / "a-1").rename(results / "a" / "discarded" / "a-1")
        answer(panel, "discard", "discarded", "a", "a-1", 1001.0, "the late answer")
    elif kind == "report":
        answer(panel, "report", "saved", "", "", 1001.0, "the late answer")
    else:
        result(results, "a", "a-2")
        answer(panel, kind, "saved", "a", "a-2", 1001.0, "the late answer")
    assert waiting(panel) == before and "the late answer" in texts(panel.rows(1001.0))
    assert panel.counts["a"] == {"capture": 2, "record": 2, "report": 1, "discard": 0}[kind]

def test_the_panel_counts_result_folders_with_no_task_file(tmp_path):
    results = tmp_path / "results"
    for name in ("a", "B", "c", "d e"):
        (results / name).mkdir(parents=True)
    (results / "events.jsonl").write_text("", encoding="utf-8")
    row = "Results with no task file: 2 folders in the data folder (leafpeek recording task-folders lists them)"
    panel = panel_of(tmp_path, ("a.yaml", CAPTURE), ("b.yaml", CAPTURE + "nonsense: 1\n"), results=results)
    assert texts(panel.rows(0.0))[2] == row
    one = tmp_path / "one"
    (one / "results" / "a").mkdir(parents=True)
    (one / "results" / "z").mkdir(parents=True)
    assert "Results with no task file: 1 folder in the data folder (leafpeek recording task-folders lists them)" in texts(
        panel_of(one, ("a.yaml", CAPTURE)).rows(0.0))
    only = tmp_path / "only"
    (only / "results" / "a").mkdir(parents=True)
    assert not any(t.startswith("Results with no task file") for t in texts(panel_of(only, ("a.yaml", CAPTURE)).rows(0.0)))
    (tmp_path / "empty").mkdir()
    assert texts(Panel(tmp_path / "empty", results).rows(0.0)) == [
        "Report", "No collection tasks.", "Results with no task file: 4 folders in the data folder (leafpeek recording task-folders lists them)"]
    assert texts(Panel(tmp_path / "empty", None).rows(0.0)) == ["No collection tasks."]



def test_the_panel_s_start_opens_no_result_to_count_leftovers(tmp_path, monkeypatch):
    results = tmp_path / "results"
    result(results, "old", "old-1")
    result(results, "gone", "gone-1")
    (results / "a").mkdir(parents=True)

    def opened(*args):
        pytest.fail("a result was opened to count the folders with no task file")

    monkeypatch.setattr(collecting, "_counts", opened)
    panel = panel_of(tmp_path, ("a.yaml", CAPTURE), results=results)
    assert "Results with no task file: 2 folders in the data folder (leafpeek recording task-folders lists them)" in texts(
        panel.rows(0.0))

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
        def drawn():
            plugins.step(time.monotonic(), state)
            return plugins.all[0].drawing.panel

        waits.until(drawn, 15, "the plugin drew its panel, stepped as the host steps it (nothing signals a drawing)")
        first = plugins.all[0].drawing.panel
        assert collector.asked[:1] == [{"type": "collect", "task": "", "kind": "stop"}]  # a recording left from an earlier run ends
        words = json.dumps(list(first))  # the view's parts
        assert "Development" in words or "No collection tasks" in words
        if '"Next"' in words:
            plugins.all[0].click("Next")
            def changed():
                plugins.step(time.monotonic(), state)
                return plugins.all[0].drawing.panel != first

            waits.until(changed, 15, "Next changed the panel")
    finally:
        plugins.close()


class AnsweringCollector(FakeCollector):
    """Answers a report as saved, as the real collector would once the report is written."""

    def ask(self, message, answer):
        super().ask(message, answer)
        if message.get("kind") == "report":
            answer({"type": "collected", "task": "", "kind": "report", "status": "saved", "name": "report-level-1",
                    "text": "saved report-level-1: 14 values read, 6 not read"})


def test_a_development_host_shows_report_and_passes_a_report_to_the_collector(tmp_path, monkeypatch):
    """Criterion 14: the real Development plugin, run by a development host, files a report through its menu."""
    import leafpeek
    from leafpeek.engine.inputs import PushInput

    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    collector = AnsweringCollector(tmp_path / "data" / "tasks")
    built = leafpeek.Host(PushInput(), tmp_path / "data", development=REPOSITORY / "leafpeek" / "devtools", collector=collector)
    later = [0.0]  # added to the clock: the countdown is on the clock of state.time, which is the host's

    def panel():
        (plugin,) = [p for p in built.view()["plugins"] if p["name"] == "development"]
        return [piece.get("button", piece.get("text")) for part in plugin["panel"] if part["type"] == "row" for piece in part["pieces"]]

    def until(seen, what):
        def stepped():
            if seen(panel()):
                return True
            built._step(time.monotonic() + later[0])
            return False

        waits.until(stepped, 20, f"the panel showed {what}, stepped as the host steps it")

    try:
        until(lambda shown: "Report" in shown, "Report")
        built.send({"type": "click", "plugin": "development", "id": "Report"})
        until(lambda shown: "Unrecognized element" in shown, "Unrecognized element")
        built.send({"type": "click", "plugin": "development", "id": "Unrecognized element"})
        until(lambda shown: "Level" in shown, "the kinds")
        built.send({"type": "click", "plugin": "development", "id": "Level"})
        until(lambda shown: any(str(p).startswith("Report (Level) in ") for p in shown), "the countdown")
        assert not [m for m in collector.asked if m.get("kind") == "report"]
        later[0] = 6.0
        until(lambda shown: "saved report-level-1: 14 values read, 6 not read" in shown, "the answer")
        assert [m for m in collector.asked if m.get("kind") == "report"] == [
            {"type": "collect", "kind": "report", "about": "level", "readers": ["level_badge"]}]
        assert "Report" in panel()
    finally:
        built.stop()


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

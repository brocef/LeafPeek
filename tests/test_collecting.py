"""The collector: what the Development plugin asks for a collection task, checked, named and passed to Clips."""

from __future__ import annotations

import json
import shutil
import threading
from datetime import datetime

import pytest

from fakes import FakeGame, fake_platform
from leafpeek.engine.inputs import LocalCapture
from leafpeek.frames import recording
from leafpeek.frames.clips import Clips
from leafpeek.host.collecting import TaskCollector


@pytest.fixture
def clips(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    time = [0.0]

    class Wait:
        def wait(self, seconds):
            time[0] += seconds

    source = Clips(LocalCapture(fake_platform(FakeGame(clock=lambda: time[0])), clock=lambda: time[0]))
    source.run = lambda seconds: [source.next(Wait()) for _ in range(int(seconds * 4))]
    source.open()
    yield source
    source.close()


@pytest.fixture
def collector(clips, tmp_path):
    return TaskCollector(clips, tmp_path / "tasks")


def ask(collector, **message):
    """Asks with `amount` 1 for a capture or record when the test gives none, so that the request is a valid one."""
    if message.get("kind") in ("capture", "record"):
        message.setdefault("amount", 1)
    answers = []
    collector.ask(message, answers.append)
    return answers


def wait(clips):
    for thread in clips._capturing:
        thread.join(5)
    if clips._writer is not None:
        clips._writer.join(5)


def test_a_capture_for_a_task_is_saved_in_its_folder_and_answered(clips, collector, tmp_path):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="capture")
    wait(clips)
    path = tmp_path / "tasks" / "t" / "t-1"
    entries = list(recording.read_entries(path))
    assert entries[0]["notes"] == "task t" and [e["type"] for e in entries] == ["header", "frame"]
    assert answers == [{"type": "collected", "task": "t", "kind": "capture", "status": "saved", "name": "t-1", "text": "saved t-1"}]


def test_results_are_numbered_after_the_highest_already_there(clips, collector, tmp_path):
    for name in ("t-1", "t-4", ".t-9", "t-x", "u-7"):
        (tmp_path / "tasks" / "t" / name).mkdir(parents=True)
    assert collector.next_name("t") == "t-5"
    assert collector.next_name("u") == "u-1"  # no folder yet
    clips.run(1)
    ask(collector, type="collect", task="t", kind="capture")
    wait(clips)
    assert (tmp_path / "tasks" / "t" / "t-5" / "recording.jsonl").exists()


@pytest.mark.parametrize("task", ["../x", "a/b", ".x", "X", "", "a" * 61, 7, None])
def test_a_task_id_that_is_not_a_plain_name_is_refused(clips, collector, tmp_path, task):
    before = sorted(tmp_path.rglob("*"))
    clips.run(1)
    answers = ask(collector, type="collect", task=task, kind="capture")
    wait(clips)
    assert [a["status"] for a in answers] == ["refused"] and "task" in answers[0]["text"]
    assert sorted(tmp_path.rglob("*")) == before


def test_a_refused_request_makes_no_folder(clips, collector, tmp_path):
    answers = ask(collector, type="collect", task="t", kind="capture")  # no picture yet
    assert answers[0]["status"] == "refused" and answers[0]["text"] == "there is no picture of the game to save"
    assert [p.name for p in (tmp_path / "tasks").iterdir()] == ["events.jsonl"]  # only the refusal's line


def test_a_recording_for_a_task_is_started_stopped_and_answered_twice(clips, collector, tmp_path):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="record", seconds=60)
    clips.run(2)
    answers += ask(collector, type="collect", task="t", kind="stop")
    clips.run(1)
    wait(clips)
    # A stop that was taken has no answer of its own: the recording's `saved` follows it.
    assert [(a["kind"], a["status"], a["name"]) for a in answers] == [("record", "started", "t-1"), ("record", "saved", "t-1")]
    assert answers[1]["text"] == "saved t-1: 10 pictures"  # the newest picture, the 8 of 2 seconds, and the one that ended it
    assert next(recording.read_entries(tmp_path / "tasks" / "t" / "t-1"))["notes"] == "task t"


@pytest.mark.parametrize("seconds", [0, 601, True, "60", None])
def test_seconds_outside_one_to_six_hundred_are_refused(clips, collector, tmp_path, seconds):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="record", seconds=seconds)
    assert [a["status"] for a in answers] == ["refused"] and "seconds" in answers[0]["text"]
    assert clips.saving == "" and [p.name for p in (tmp_path / "tasks").iterdir()] == ["events.jsonl"]


def test_stop_with_nothing_recording_is_refused(clips, collector):
    clips.run(1)
    assert ask(collector, type="collect", task="t", kind="stop") == [
        {"type": "collected", "task": "t", "kind": "stop", "status": "refused", "name": "", "text": "nothing is being recorded"}]


def test_an_unknown_kind_is_refused(clips, collector):
    clips.run(1)
    (answer,) = ask(collector, type="collect", task="t", kind="delete")
    assert answer["status"] == "refused" and "kind" in answer["text"]


def test_an_error_in_clips_is_answered_failed_and_not_raised(clips, collector, monkeypatch, caplog):
    def broken(*_, **__):
        raise RuntimeError("broken")

    monkeypatch.setattr(clips, "capture_to", broken)
    clips.run(1)
    (answer,) = ask(collector, type="collect", task="t", kind="capture")
    assert answer["status"] == "failed" and "broken" in answer["text"]
    assert any("broken" in (r.exc_text or "") or r.exc_info for r in caplog.records)


def test_stop_needs_no_task_and_ends_any_task_recording(clips, collector, tmp_path):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="record", seconds=60)
    answers += ask(collector, type="collect", task="", kind="stop")
    clips.run(1)
    wait(clips)
    assert [a["status"] for a in answers] == ["started", "saved"]


def test_a_deleted_result_s_number_is_not_used_again(clips, collector, tmp_path):
    clips.run(1)
    for _ in range(2):
        ask(collector, type="collect", task="t", kind="capture")
        wait(clips)
    folder = tmp_path / "tasks" / "t"
    shutil.rmtree(folder / "t-2")
    assert collector.next_name("t") == "t-3"
    ask(collector, type="collect", task="t", kind="capture")
    wait(clips)
    assert sorted(p.name for p in folder.iterdir() if not p.name.startswith(".")) == ["t-1", "t-3"]
    for name in ("t-1", "t-3"):
        shutil.rmtree(folder / name)
    assert collector.next_name("t") == "t-4"  # even with every result deleted


def test_the_highest_number_is_kept_before_the_recording_starts(clips, collector, tmp_path, monkeypatch):
    seen = []
    real = clips.record_to

    def noting(path, *rest):
        seen.append((path.parent / ".last").read_text(encoding="utf-8").strip())
        return real(path, *rest)

    monkeypatch.setattr(clips, "record_to", noting)
    clips.run(1)
    ask(collector, type="collect", task="t", kind="record", seconds=60)
    clips.stop_recording()
    clips.run(1)
    wait(clips)
    assert seen == ["1"]


def test_a_refusal_leaves_the_kept_number_as_it_was(clips, collector, tmp_path):
    clips.run(1)
    ask(collector, type="collect", task="t", kind="capture")
    wait(clips)
    clips.save("level-up")  # a moment being saved: a task recording is refused
    (answer,) = ask(collector, type="collect", task="t", kind="record", seconds=60)
    assert answer["status"] == "refused"
    assert (tmp_path / "tasks" / "t" / ".last").read_text(encoding="utf-8").strip() == "1"
    (answer,) = ask(collector, type="collect", task="u", kind="record", seconds=60)
    assert answer["status"] == "refused" and not (tmp_path / "tasks" / "u").exists()  # nothing made for a new task
    clips.close()


def test_end_stops_a_task_recording(clips, collector, tmp_path):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="record", seconds=60)
    collector.end()
    clips.run(1)
    wait(clips)
    assert [a["status"] for a in answers] == ["started", "saved"]
    collector.end()  # with nothing recording, nothing happens


@pytest.mark.parametrize("kind", ["capture", "record"])
@pytest.mark.parametrize("amount", ["missing", 0, 51, True, "2"])
def test_an_amount_that_is_not_one_to_fifty_is_refused(clips, collector, tmp_path, kind, amount):
    clips.run(1)
    message = {"type": "collect", "task": "t", "kind": kind, "seconds": 60}
    if amount != "missing":
        message["amount"] = amount
    answers = []
    collector.ask(message, answers.append)
    wait(clips)
    assert [(a["status"], a["text"]) for a in answers] == [("refused", "amount must be a whole number from 1 to 50")]
    assert not (tmp_path / "tasks" / "t").exists()


# The events file (docs/recordings.md, "Watching for results")

def events(tmp_path):
    """The parsed lines of the events file; none when there is no file."""
    path = tmp_path / "tasks" / "events.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def capture(clips, collector, amount=2):
    answers = ask(collector, type="collect", task="t", kind="capture", amount=amount)
    wait(clips)
    return answers


def test_a_saved_capture_writes_one_result_line(clips, collector, tmp_path):
    clips.run(1)
    assert [a["status"] for a in capture(clips, collector)] == ["saved"]
    (line,) = events(tmp_path)
    assert datetime.fromisoformat(line.pop("time")).utcoffset() is not None
    assert line == {"event": "result", "task": "t", "kind": "capture", "status": "saved", "name": "t-1",
                    "folder": str(tmp_path / "tasks" / "t" / "t-1"), "text": "saved t-1", "count": 1, "amount": 2}
    assert list(json.loads((tmp_path / "tasks" / "events.jsonl").read_text(encoding="utf-8").splitlines()[0])) == [
        "time", "event", "task", "kind", "status", "name", "folder", "text", "count", "amount"]


def test_reaching_the_amount_writes_complete_once(clips, collector, tmp_path):
    clips.run(1)
    for _ in range(3):
        capture(clips, collector)
    lines = events(tmp_path)
    assert [(e["event"], e["count"]) for e in lines] == [("result", 1), ("result", 2), ("complete", 2), ("result", 3)]
    complete = lines[2]
    complete.pop("time")
    assert complete == {"event": "complete", "task": "t", "folder": str(tmp_path / "tasks" / "t"), "count": 2, "amount": 2}


@pytest.mark.parametrize(("already", "completes"), [(1, 1), (2, 0)])
def test_a_new_collector_writes_complete_only_if_the_count_had_not_reached_the_amount(clips, collector, tmp_path, already, completes):
    clips.run(1)
    for _ in range(already):
        capture(clips, collector)
    before = len(events(tmp_path))
    capture(clips, TaskCollector(clips, tmp_path / "tasks"))  # as after a restart of LeafPeek
    assert [e["event"] for e in events(tmp_path)[before:]] == ["result"] + ["complete"] * completes


def test_two_captures_in_flight_together_write_one_complete(clips, collector, tmp_path, monkeypatch):
    clips.run(1)
    capture(clips, collector)
    held, real = threading.Event(), recording.RecordingWriter.frame

    def frame(self, *args, **kwargs):
        held.wait(5)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(recording.RecordingWriter, "frame", frame)
    first = ask(collector, type="collect", task="t", kind="capture", amount=2)
    second = ask(collector, type="collect", task="t", kind="capture", amount=2)
    assert first == second == []  # neither is written yet
    held.set()
    wait(clips)
    lines = events(tmp_path)
    # Each result's count is read when it is written down, so the two held ones may both read 3; either way, one complete.
    assert [e["event"] for e in lines].count("result") == 3 and [e["event"] for e in lines].count("complete") == 1


def test_a_recording_writes_its_result_line_and_none_for_started(clips, collector, tmp_path):
    clips.run(1)
    answers = ask(collector, type="collect", task="t", kind="record", seconds=60, amount=2)
    assert [a["status"] for a in answers] == ["started"] and events(tmp_path) == []
    clips.run(1)
    ask(collector, type="collect", task="t", kind="stop")
    clips.run(1)
    wait(clips)
    (line,) = events(tmp_path)
    assert (line["kind"], line["status"], line["name"], line["count"]) == ("record", "saved", "t-1", 1)


def test_a_stop_with_nothing_recording_writes_no_line(clips, collector, tmp_path):
    clips.run(1)
    ask(collector, type="collect", task="t", kind="stop")
    assert not (tmp_path / "tasks" / "events.jsonl").exists()


def test_a_refused_capture_writes_a_refused_line_with_no_name_or_folder(collector, tmp_path):
    (answer,) = ask(collector, type="collect", task="t", kind="capture", amount=3)  # no picture yet
    assert answer["status"] == "refused"
    (line,) = events(tmp_path)
    assert (line["status"], line["name"], line["folder"], line["count"], line["amount"]) == ("refused", "", "", 0, 3)
    assert line["text"] == "there is no picture of the game to save"


def test_a_request_refused_for_its_amount_writes_amount_null(clips, collector, tmp_path):
    clips.run(1)
    ask(collector, type="collect", task="t", kind="capture", amount=0)
    (line,) = events(tmp_path)
    assert (line["status"], line["amount"]) == ("refused", None)


@pytest.mark.parametrize("message", [{"task": "../x", "kind": "capture"}, {"task": "t", "kind": "delete"}])
def test_a_request_with_a_bad_task_id_or_kind_writes_no_line(clips, collector, tmp_path, message):
    clips.run(1)
    ask(collector, type="collect", **message)
    assert not (tmp_path / "tasks").exists()


def test_a_recording_that_fails_part_way_names_its_kept_folder(clips, collector, tmp_path, monkeypatch):
    real, calls = recording.RecordingWriter.frame, []

    def frame(self, *args, **kwargs):
        calls.append(1)
        if len(calls) > 1:
            raise OSError("the disk is full")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(recording.RecordingWriter, "frame", frame)
    clips.run(1)
    ask(collector, type="collect", task="t", kind="record", seconds=60, amount=2)
    clips.run(1)
    wait(clips)
    (line,) = events(tmp_path)
    assert (line["status"], line["folder"], line["count"]) == ("failed", str(tmp_path / "tasks" / "t" / "t-1"), 1)


def test_a_failed_capture_writes_failed_with_no_folder(clips, collector, tmp_path, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    clips.run(1)
    capture(clips, collector)
    (line,) = events(tmp_path)
    assert (line["status"], line["name"], line["folder"], line["count"]) == ("failed", "t-1", "", 0)


def test_a_capture_is_saved_when_the_events_file_cannot_be_written(clips, collector, tmp_path, caplog):
    (tmp_path / "tasks" / "events.jsonl").mkdir(parents=True)
    clips.run(1)
    for _ in range(2):
        assert [a["status"] for a in capture(clips, collector)] == ["saved"]
    assert (tmp_path / "tasks" / "t" / "t-1").is_dir() and (tmp_path / "tasks" / "t" / "t-2").is_dir()
    assert [r.levelname for r in caplog.records if "task events file" in r.getMessage()] == ["WARNING"]


def test_the_events_file_is_only_appended_to(clips, collector, tmp_path):
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "events.jsonl").write_text('{"written": "first"}\n', encoding="utf-8")
    clips.run(1)
    capture(clips, collector)
    assert [e["written"] if "written" in e else e["event"] for e in events(tmp_path)] == ["first", "result"]


def test_lines_written_from_two_threads_are_all_whole(collector, tmp_path):
    def note():
        for _ in range(50):
            collector._note("t", "capture", "refused", "", "x" * 200, 1)

    threads = [threading.Thread(target=note) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert len(events(tmp_path)) == 100


def test_a_text_longer_than_three_hundred_letters_is_cut(collector, tmp_path):
    collector._note("t", "capture", "refused", "", "y" * 1000, 1)
    (line,) = events(tmp_path)
    assert len(line["text"]) == 300 and line["text"].endswith("…")

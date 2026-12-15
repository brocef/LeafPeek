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


@pytest.mark.parametrize("last", [None, "x\n"])
def test_a_discarded_result_s_number_is_not_given_again_without_last(collector, tmp_path, last):
    folder = tmp_path / "tasks" / "t"
    (folder / "t-3").mkdir(parents=True)
    (folder / "discarded" / "t-7").mkdir(parents=True)
    if last is not None:
        (folder / ".last").write_text(last, encoding="utf-8")
    assert collector.next_name("t") == "t-8"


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


# Reports (docs/recordings.md, "Reports")

class FakeEngine:
    """Hands out a kept picture as the engine's `_kept_picture` would, or None with the age of the newest picture."""

    def __init__(self, kept=None, age=None):
        self.kept, self.age = kept, age

    def _kept_picture(self):
        return self.kept

    def _newest_picture_age(self):
        return self.age


@pytest.fixture
def kept():
    from test_readings_file import kept_picture
    return kept_picture()


@pytest.fixture
def reporter(collector, kept):
    collector.read_from(FakeEngine(kept))
    yield collector
    collector.join(10)


def report(collector, about="level", readers=("level_badge",), wait=True):
    """Asks for a report and waits for it; the answers."""
    answers = []
    collector.ask({"type": "collect", "kind": "report", "about": about,
                   "readers": list(readers) if isinstance(readers, tuple) else readers}, answers.append)
    if wait:
        collector.join(10)
    return answers


def reports(tmp_path):
    folder = tmp_path / "reports"
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


def test_a_report_is_a_recording_of_the_picture_with_its_readings(reporter, kept, tmp_path):
    from leafpeek.frames import pictures
    (answer,) = report(reporter)
    (name,) = reports(tmp_path)
    assert name.startswith("report-level-") and answer["name"] == name
    assert (answer["type"], answer["task"], answer["kind"], answer["status"]) == ("collected", "", "report", "saved")
    folder = tmp_path / "reports" / name
    entries = list(recording.read_entries(folder))
    assert entries[0]["notes"] == "report level" and [e["type"] for e in entries[1:]] == ["frame"]
    assert (pictures.read(folder / entries[1]["file"]) == kept.pixels).all()
    dump = json.loads((folder / "readings.json").read_text(encoding="utf-8"))
    assert list(dump) == ["format", "about", "readers", "created", "leafpeek", "font_set", "pictures_from", "picture", "values",
                          "completed", "areas", "accepted", "withheld"]
    assert dump["values"]["level"]["value"] == kept.readings["level"].value == 41
    assert dump["areas"]["level_badge"]["x"] == kept.areas["level_badge"].x
    read = sum(v["value"] is not None for v in dump["values"].values())
    assert answer["text"] == f"saved {name}: {read} values read, {len(dump['values']) - read} not read"
    assert sorted(p.name for p in folder.iterdir()) == ["frames", "readings.json", "recording.jsonl"]


WRONG = [
    ({"about": "Level"}, "a report's kind must be lowercase letters and -, at most 20"),
    ({"about": ""}, "a report's kind must be lowercase letters and -, at most 20"),
    ({"about": "level\n"}, "a report's kind must be lowercase letters and -, at most 20"),
    ({"about": "a" * 21}, "a report's kind must be lowercase letters and -, at most 20"),
    ({"about": 7}, "a report's kind must be lowercase letters and -, at most 20"),
    ({"readers": "level_badge"}, "readers must be a list of at most 20 reader names"),
    ({"readers": ["r"] * 21}, "readers must be a list of at most 20 reader names"),
    ({"readers": ["Level_badge"]}, "readers must be a list of at most 20 reader names"),
    ({"readers": [None]}, "readers must be a list of at most 20 reader names"),
]


@pytest.mark.parametrize(("change", "text"), WRONG)
def test_wrong_report_requests_are_refused_and_make_nothing(reporter, tmp_path, change, text):
    message = {"about": "level", "readers": ["level_badge"], **change}
    assert report(reporter, **message) == [{"type": "collected", "task": "", "kind": "report", "status": "refused", "name": "",
                                            "text": text}]
    assert reports(tmp_path) == []


def test_a_report_without_an_engine_is_refused(collector, tmp_path):
    (answer,) = report(collector)
    assert (answer["status"], answer["text"]) == ("refused", "this LeafPeek keeps no picture for reports")
    assert reports(tmp_path) == []


def hold_frames(monkeypatch):
    """Holds every recording's frame write until the event is set."""
    held, real = threading.Event(), recording.RecordingWriter.frame

    def frame(self, *args, **kwargs):
        held.wait(5)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(recording.RecordingWriter, "frame", frame)
    return held


def test_a_second_report_while_one_is_saved_is_refused(reporter, tmp_path, monkeypatch):
    held = hold_frames(monkeypatch)
    assert report(reporter, wait=False) == []
    (answer,) = report(reporter, about="map", readers=["minimap"], wait=False)
    assert (answer["status"], answer["text"]) == ("refused", "a report is still being saved")
    held.set()
    reporter.join(10)
    assert len(reports(tmp_path)) == 1 and reports(tmp_path)[0].startswith("report-level-")


def test_a_hundred_waiting_reports_refuse_another(reporter, tmp_path):
    for n in range(100):
        (tmp_path / "reports" / f"report-old-{n}").mkdir(parents=True)
    (answer,) = report(reporter)
    assert (answer["status"], answer["text"]) == (
        "refused", f"100 reports are waiting in {tmp_path / 'reports'}; process or delete some first")
    assert len(reports(tmp_path)) == 100


def test_no_kept_picture_is_refused(collector, tmp_path):
    collector.read_from(FakeEngine())
    (answer,) = report(collector)
    assert (answer["status"], answer["text"]) == ("refused", "there is no picture of the game from the last 2 seconds")
    assert reports(tmp_path) == []


def test_an_old_picture_is_refused_with_its_age(collector, tmp_path):
    collector.read_from(FakeEngine(age=2.5))
    (answer,) = report(collector)
    assert (answer["status"], answer["text"]) == (
        "refused", "the newest picture of the game is 2.5 seconds old; a report needs one from the last 2 seconds")
    assert reports(tmp_path) == []


def test_a_report_that_cannot_be_written_fails_and_leaves_nothing(reporter, tmp_path, monkeypatch, caplog):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    (answer,) = report(reporter)
    assert answer["status"] == "failed" and answer["text"] == f"{answer['name']} could not be saved: the disk is full"
    assert reports(tmp_path) == []
    assert any(r.exc_info and "could not be saved" in r.getMessage() for r in caplog.records)


def test_a_folder_that_resists_removal_is_retried(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting
    tries, real = [], shutil.rmtree

    def rmtree(path, *args, **kwargs):
        tries.append(path)
        if len(tries) <= 2:
            raise PermissionError("in use")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(collecting.shutil, "rmtree", rmtree)
    monkeypatch.setattr(recording.RecordingWriter, "frame", lambda *_: (_ for _ in ()).throw(OSError("full")))
    (answer,) = report(reporter)
    assert answer["status"] == "failed" and len(tries) == 3 and reports(tmp_path) == []
    (line,) = events(tmp_path)
    assert line["folder"] == ""


def test_a_folder_never_removed_is_named_in_the_log_and_the_line(reporter, tmp_path, monkeypatch, caplog):
    from leafpeek.host import collecting

    def rmtree(path, *args, **kwargs):
        raise PermissionError("in use")

    monkeypatch.setattr(collecting.shutil, "rmtree", rmtree)
    monkeypatch.setattr(recording.RecordingWriter, "frame", lambda *_: (_ for _ in ()).throw(OSError("full")))
    (answer,) = report(reporter)
    path = tmp_path / "reports" / answer["name"]
    assert answer["status"] == "failed" and path.is_dir()
    assert any(r.levelname == "WARNING" and str(path) in r.getMessage() for r in caplog.records)
    (line,) = events(tmp_path)
    assert line["folder"] == str(path)


def test_a_folder_that_already_exists_is_refused_and_left_alone(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting
    real = collecting.os.mkdir

    def mkdir(path, *args, **kwargs):
        if not str(path).rsplit("/", 1)[-1].rsplit("\\", 1)[-1].startswith("report-"):
            return real(path, *args, **kwargs)
        real(path)
        (collecting.Path(path) / "theirs.txt").write_text("keep", encoding="utf-8")
        raise FileExistsError(f"[Errno 17] File exists: '{path}'")

    monkeypatch.setattr(collecting.os, "mkdir", mkdir)
    (answer,) = report(reporter)
    monkeypatch.undo()
    assert answer["status"] == "refused" and answer["name"] == "" and "already there" in answer["text"]
    (name,) = reports(tmp_path)
    assert [p.name for p in (tmp_path / "reports" / name).iterdir()] == ["theirs.txt"]


def test_a_header_that_cannot_be_written_fails_and_leaves_nothing(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting

    def header(*_, **__):
        raise OSError("cannot write the header")

    monkeypatch.setattr(collecting, "RecordingWriter", header)
    (answer,) = report(reporter)
    assert answer["status"] == "failed" and "cannot write the header" in answer["text"] and reports(tmp_path) == []


def test_a_rename_that_fails_once_is_retried(reporter, tmp_path, monkeypatch):
    from pathlib import Path
    real, tries = Path.replace, []

    def replace(self, target):
        tries.append(self.name)
        if len(tries) == 1:
            raise PermissionError("held by another program")
        return real(self, target)

    monkeypatch.setattr(Path, "replace", replace)
    (answer,) = report(reporter)
    assert answer["status"] == "saved" and tries == ["readings.json.new"] * 2
    assert (tmp_path / "reports" / answer["name"] / "readings.json").exists()


def test_a_slow_report_does_not_hold_the_lock(clips, reporter, tmp_path, monkeypatch):
    held = hold_frames(monkeypatch)
    clips.run(1)
    assert report(reporter, wait=False) == []
    asked = threading.Thread(target=lambda: ask(reporter, type="collect", task="t", kind="capture"))
    asked.start()
    asked.join(2)
    still = asked.is_alive()
    held.set()
    asked.join(5)
    wait(clips)
    reporter.join(10)
    assert not still


def test_each_report_adds_one_line_to_the_events_file(reporter, kept, tmp_path, monkeypatch):
    saved = report(reporter)[0]
    refused = report(reporter, readers="x")[0]
    monkeypatch.setattr(recording.RecordingWriter, "frame", lambda *_: (_ for _ in ()).throw(OSError("full")))
    failed = report(reporter, about="map", readers=["minimap"])[0]
    lines = (tmp_path / "tasks" / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    expected = [("level", saved, str(tmp_path / "reports" / saved["name"])), ("level", refused, ""), ("map", failed, "")]
    for text, (about, answer, folder) in zip(lines, expected):
        line = json.loads(text)
        assert list(line) == ["time", "event", "about", "status", "name", "folder", "text"]
        assert datetime.fromisoformat(line["time"]).utcoffset() is not None
        assert (line["event"], line["about"], line["status"], line["name"], line["folder"], line["text"]) == (
            "report", about, answer["status"], answer["name"], folder, answer["text"])
    assert [json.loads(t)["status"] for t in lines] == ["saved", "refused", "failed"]


def test_a_report_s_long_text_is_cut(clips, kept, tmp_path, monkeypatch):
    from leafpeek.host import collecting
    deep = tmp_path / ("d" * 150) / ("e" * 150)
    collector = TaskCollector(clips, deep / "tasks")
    collector.read_from(FakeEngine(kept))
    monkeypatch.setattr(collecting.shutil, "rmtree", lambda *_, **__: (_ for _ in ()).throw(PermissionError("in use")))
    monkeypatch.setattr(recording.RecordingWriter, "frame", lambda *_: (_ for _ in ()).throw(OSError("z" * 400)))
    (answer,) = report(collector)
    (line,) = [json.loads(t) for t in (deep / "tasks" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    path = deep / "reports" / answer["name"]
    assert len(line["text"]) == 300 and line["text"].endswith("…") and len(answer["text"]) > 300
    assert line["folder"] == str(path) and len(line["folder"]) > 300


def test_a_report_is_saved_when_the_events_file_cannot_be_written(reporter, tmp_path):
    (tmp_path / "tasks" / "events.jsonl").mkdir(parents=True)
    (answer,) = report(reporter)
    assert answer["status"] == "saved" and (tmp_path / "reports" / answer["name"] / "readings.json").exists()


def test_a_bad_about_writes_no_line(reporter, tmp_path):
    report(reporter, about="Level")
    assert events(tmp_path) == []


def test_a_report_never_lands_between_a_result_and_its_complete_line(clips, reporter, tmp_path):
    """A report refused at once writes its line as soon as it has the lock: while a task's result line is being written, it
    must wait until the complete line is written too."""
    clips.run(1)
    real, in_result, go = reporter._line, threading.Event(), threading.Event()

    def line(fields):
        real(fields)
        if fields["event"] == "result":
            in_result.set()
            go.wait(5)

    reporter._line = line
    ask(reporter, type="collect", task="t", kind="capture", amount=1)
    assert in_result.wait(5)
    asking = threading.Thread(target=lambda: report(reporter, readers="not a list", wait=False))
    asking.start()
    asking.join(0.3)
    waiting = asking.is_alive()  # the refusal waits for the lock that the result's lines hold
    go.set()
    asking.join(5)
    wait(clips)
    assert waiting and [(e["event"], e.get("status")) for e in events(tmp_path)] == [
        ("result", "saved"), ("complete", None), ("report", "refused")]


def test_a_report_s_name_is_numbered_within_one_second(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting

    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 13, 15, 4, 5, tzinfo=tz)

    monkeypatch.setattr(collecting, "datetime", Fixed)
    first, second = report(reporter)[0], report(reporter)[0]
    assert (first["name"], second["name"]) == ("report-level-20261213-150405", "report-level-20261213-150405-2")
    assert reports(tmp_path) == ["report-level-20261213-150405", "report-level-20261213-150405-2"]


def test_an_age_within_the_limit_says_there_is_no_picture(collector, tmp_path):
    """The refusal never says a picture is too old when its age is within the limit (one clock for both)."""
    collector.read_from(FakeEngine(age=0.6))
    (answer,) = report(collector)
    assert answer["text"] == "there is no picture of the game from the last 2 seconds"


def test_a_thread_that_cannot_start_fails_the_report_and_removes_its_folder(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting

    class Refusing(threading.Thread):
        def start(self):
            raise RuntimeError("can't start new thread")

    monkeypatch.setattr(collecting.threading, "Thread", Refusing)
    (answer,) = report(reporter)
    assert answer["status"] == "failed" and answer["text"] == f"{answer['name']} could not be saved: can't start new thread"
    assert reports(tmp_path) == [] and reporter._saving is None
    reporter.join(1)  # does not raise
    (line,) = events(tmp_path)
    assert (line["status"], line["name"], line["folder"]) == ("failed", answer["name"], "")
    monkeypatch.undo()
    assert report(reporter)[0]["status"] == "saved"  # the next one is not refused as "still being saved"


def test_a_thread_that_cannot_start_names_a_folder_it_could_not_remove(reporter, tmp_path, monkeypatch):
    from leafpeek.host import collecting

    class Refusing(threading.Thread):
        def start(self):
            raise RuntimeError("can't start new thread")

    monkeypatch.setattr(collecting.threading, "Thread", Refusing)
    monkeypatch.setattr(collecting.shutil, "rmtree", lambda *_, **__: (_ for _ in ()).throw(PermissionError("in use")))
    monkeypatch.setattr(collecting.time, "sleep", lambda seconds: None)
    (answer,) = report(reporter)
    (line,) = events(tmp_path)
    assert line["status"] == "failed" and line["folder"] == str(tmp_path / "reports" / answer["name"])


def test_removal_and_renaming_wait_longer_each_time(reporter, tmp_path, monkeypatch):
    from pathlib import Path
    from leafpeek.host import collecting
    waited = []
    monkeypatch.setattr(collecting.time, "sleep", waited.append)
    monkeypatch.setattr(collecting.shutil, "rmtree", lambda *_, **__: (_ for _ in ()).throw(PermissionError("in use")))
    monkeypatch.setattr(Path, "replace", lambda self, target: (_ for _ in ()).throw(PermissionError("held")))
    (answer,) = report(reporter)
    assert answer["status"] == "failed" and "held" in answer["text"]
    assert waited == [0.1, 0.2, 0.4, 0.8, 0.1, 0.2, 0.4, 0.8]  # the rename's tries, then the removal's
    assert sum(waited) < collecting.REPORT_WAIT


def test_an_answer_that_fails_is_logged_and_the_report_is_kept(collector, kept, tmp_path, caplog):
    collector.read_from(FakeEngine(kept))

    def broken(message):
        raise BrokenPipeError("the plugin has gone")

    collector.ask({"type": "collect", "kind": "report", "about": "level", "readers": []}, broken)
    collector.join(10)
    (name,) = reports(tmp_path)
    assert (tmp_path / "reports" / name / "readings.json").exists()
    assert [r.getMessage() for r in caplog.records if r.levelname == "WARNING"] == [
        f"the answer to the report {name} could not be passed to the Development plugin: the plugin has gone"]


def test_the_plugin_s_end_does_not_wait_for_a_report(reporter, tmp_path, monkeypatch):
    import time
    held = hold_frames(monkeypatch)
    report(reporter, wait=False)
    started = time.monotonic()
    reporter.end()
    took = time.monotonic() - started
    held.set()
    reporter.join(10)
    assert took < 0.5 and len(reports(tmp_path)) == 1


def test_a_report_asked_for_while_leafpeek_stops_is_refused(reporter, tmp_path):
    """Host.stop closes the collector before it waits: a countdown ending while the plugins are closed starts nothing."""
    reporter.close()
    (answer,) = report(reporter)
    assert (answer["status"], answer["text"]) == ("refused", "LeafPeek is shutting down, so no report can be saved")
    assert reports(tmp_path) == [] and reporter._saving is None
    (line,) = events(tmp_path)
    assert line["status"] == "refused"


# Discarding a task's newest result (docs/recordings.md, "Collection tasks")

DISCARD_FIELDS = ["time", "event", "task", "status", "name", "folder", "text", "count", "amount"]


def discard(collector, task="t", name="t-2", amount=2, wait=True, **more):
    """Asks for a discard and, with `wait`, waits for its thread; returns the answers so far."""
    answers = []
    collector.ask({"type": "collect", "kind": "discard", "task": task, "name": name, "amount": amount, **more}, answers.append)
    if wait and collector._discarding is not None:
        collector._discarding.join(5)
    return answers


def two(clips, collector):
    clips.run(1)
    capture(clips, collector)
    capture(clips, collector)


def files_of(folder):
    return sorted((str(p.relative_to(folder)), p.stat().st_size) for p in folder.rglob("*") if p.is_file())


def tree(folder):
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*"))


@pytest.fixture
def held_move(monkeypatch):
    """Holds the discard's move until the event is set."""
    from leafpeek.host import collecting
    held, real = threading.Event(), collecting.TaskCollector._move

    def move(source, target):
        held.wait(5)
        real(source, target)

    monkeypatch.setattr(collecting.TaskCollector, "_move", staticmethod(move))
    yield held
    held.set()


def test_discarding_the_newest_result_moves_it_and_writes_one_line(clips, collector, tmp_path):
    two(clips, collector)
    folder = tmp_path / "tasks" / "t"
    before, lines = files_of(folder / "t-2"), len(events(tmp_path))
    answers = discard(collector)
    assert answers == [{"type": "collected", "task": "t", "kind": "discard", "status": "discarded", "name": "t-2",
                        "text": "discarded t-2: 1 of 2 now"}]
    assert not (folder / "t-2").exists() and files_of(folder / "discarded" / "t-2") == before
    (line,) = events(tmp_path)[lines:]
    assert list(line) == DISCARD_FIELDS
    line.pop("time")
    assert line == {"event": "discard", "task": "t", "status": "discarded", "name": "t-2",
                    "folder": str(folder / "discarded" / "t-2"), "text": "discarded t-2: 1 of 2 now", "count": 1, "amount": 2}
    from leafpeek.host.collecting import count
    assert count(tmp_path / "tasks", "t") == 1
    assert capture(clips, collector)[0]["name"] == "t-3"


def test_a_discard_is_answered_from_its_own_thread(clips, collector, tmp_path, held_move):
    two(clips, collector)
    answers = discard(collector, wait=False)
    assert answers == [] and collector._discarding.is_alive()
    held_move.set()
    collector._discarding.join(5)
    assert [a["status"] for a in answers] == ["discarded"]


REFUSALS = [
    ({"name": "../x"}, "name must be a result of t, t-<number>"),
    ({"name": "t-2/.."}, "name must be a result of t, t-<number>"),
    ({"name": "u-1"}, "name must be a result of t, t-<number>"),
    ({"name": "t-"}, "name must be a result of t, t-<number>"),
    ({"name": None}, "name must be a result of t, t-<number>"),
    ({"name": "t-5"}, "t-5 is not there"),
    ({"name": "t-1"}, "only the newest result, t-2, can be discarded"),
    ({"name": "t-2", "already": True}, "discarded/t-2 is already there; move one of them by hand"),
    ({"name": "t-2", "amount": 0}, "amount must be a whole number from 1 to 50"),
]


@pytest.mark.parametrize(("change", "text"), REFUSALS)
def test_a_discard_is_refused_and_moves_nothing(clips, collector, tmp_path, change, text):
    two(clips, collector)
    change = dict(change)
    if change.pop("already", False):
        (tmp_path / "tasks" / "t" / "discarded" / "t-2").mkdir(parents=True)
    before, lines = tree(tmp_path / "tasks" / "t"), len(events(tmp_path))
    (answer,) = discard(collector, **change)
    assert (answer["status"], answer["text"]) == ("refused", text)
    assert answer["name"] == (change["name"] if isinstance(change["name"], str) else "")
    assert tree(tmp_path / "tasks" / "t") == before
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["status"], line["folder"], line["count"]) == ("discard", "refused", "", 2)
    assert line["amount"] == (None if "amount" in change else 2)


@pytest.mark.parametrize("message", [{"task": "../t"}, {"kind": "throw-away"}])
def test_a_discard_with_a_bad_task_id_or_kind_writes_no_line(clips, collector, tmp_path, message):
    two(clips, collector)
    lines = len(events(tmp_path))
    (answer,) = discard(collector, **message)
    assert answer["status"] == "refused" and len(events(tmp_path)) == lines


def test_a_discard_asked_for_while_leafpeek_stops_is_refused(clips, collector, tmp_path):
    """Host.stop closes the collector before it waits: a discard asked for after that starts no thread nobody waits for."""
    two(clips, collector)
    collector.close()
    lines = len(events(tmp_path))
    (answer,) = discard(collector)
    assert (answer["status"], answer["text"]) == ("refused", "LeafPeek is shutting down, so nothing can be discarded")
    assert collector._discarding is None and (tmp_path / "tasks" / "t" / "t-2").is_dir()
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["status"]) == ("discard", "refused")


def test_a_second_discard_while_one_runs_is_refused(clips, collector, tmp_path, held_move):
    two(clips, collector)
    first = discard(collector, wait=False)
    lines = len(events(tmp_path))
    (answer,) = discard(collector, wait=False)
    assert (answer["status"], answer["text"]) == ("refused", "a discard is still being done")
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["status"]) == ("discard", "refused")
    held_move.set()
    collector._discarding.join(5)
    assert [a["status"] for a in first] == ["discarded"]


def test_a_result_still_being_written_cannot_be_discarded(clips, collector, tmp_path, monkeypatch):
    clips.run(1)
    held = hold_frames(monkeypatch)
    ask(collector, type="collect", task="t", kind="capture", amount=2)
    (answer,) = discard(collector, name="t-1")
    assert (answer["status"], answer["text"]) == ("refused", "t-1 is still being written; discard it once it is saved")
    held.set()
    wait(clips)
    (answer,) = discard(collector, name="t-1")
    assert answer["status"] == "discarded"


def _no_waiting(monkeypatch):
    from types import SimpleNamespace
    from leafpeek.host import collecting
    waits = []
    monkeypatch.setattr(collecting, "time", SimpleNamespace(sleep=waits.append))
    return waits


def test_a_move_refused_for_a_moment_is_tried_again(clips, collector, tmp_path, monkeypatch):
    from leafpeek.host import collecting
    two(clips, collector)
    waits, tries, real = _no_waiting(monkeypatch), [], collecting.TaskCollector._move

    def move(source, target):
        tries.append(source)
        if len(tries) <= 2:
            raise PermissionError(13, "in use")
        real(source, target)

    monkeypatch.setattr(collecting.TaskCollector, "_move", staticmethod(move))
    (answer,) = discard(collector)
    assert answer["status"] == "discarded" and len(tries) == 3 and waits == list(collecting.WAITS[:2])


def test_a_move_that_keeps_failing_leaves_the_result_counted(clips, collector, tmp_path, monkeypatch):
    from leafpeek.host import collecting
    two(clips, collector)
    _no_waiting(monkeypatch)

    def move(source, target):
        raise PermissionError(13, "Permission denied", str(source), None, str(target))

    monkeypatch.setattr(collecting.TaskCollector, "_move", staticmethod(move))
    lines = len(events(tmp_path))
    (answer,) = discard(collector)
    assert (answer["status"], answer["text"]) == ("failed", "t-2 could not be moved: something has a file in it open (a viewer, "
                                                  "or a recording tool); close it and try again")
    assert (tmp_path / "tasks" / "t" / "t-2").is_dir() and collecting.count(tmp_path / "tasks", "t") == 2
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["status"], line["folder"], line["count"]) == ("discard", "failed", "", 2)


class WindowsError32(OSError):
    winerror = 32


@pytest.mark.parametrize(("error", "text"), [
    (FileNotFoundError(2, "No such file", "/a/very/long/path" * 20, None, "/b" * 200), "t-2 could not be moved: it is no longer there"),
    ("file", "t-2 could not be moved: tasks/t/discarded is not a folder; move it aside by hand"),
    (WindowsError32(13, "The process cannot access the file", "/a" * 200), "t-2 could not be moved: The process cannot access the file (Windows error 32)"),
    (RuntimeError("boom /a/b"), "t-2 could not be moved: RuntimeError"),
])
def test_each_failure_is_worded_for_its_case(clips, collector, tmp_path, monkeypatch, error, text):
    from leafpeek.host import collecting
    two(clips, collector)
    _no_waiting(monkeypatch)
    if error == "file":
        (tmp_path / "tasks" / "t" / "discarded").write_text("", encoding="utf-8")
    else:
        def move(source, target):
            raise error

        monkeypatch.setattr(collecting.TaskCollector, "_move", staticmethod(move))
    lines = len(events(tmp_path))
    (answer,) = discard(collector)
    assert (answer["status"], answer["text"]) == ("failed", text)
    assert "/a/" not in answer["text"] and "/b" not in answer["text"] and len(answer["text"]) <= 300
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["status"], line["text"]) == ("discard", "failed", text)
    assert (tmp_path / "tasks" / "t" / "t-2").is_dir()


def test_reaching_the_amount_again_after_a_discard_writes_complete_again(clips, collector, tmp_path):
    two(clips, collector)
    discard(collector)
    capture(clips, collector)
    assert [e["event"] for e in events(tmp_path)].count("complete") == 2


def test_a_capture_of_a_task_being_discarded_is_refused(clips, collector, tmp_path, held_move):
    """While a discard of `t` is being done no result of `t` is started, so none can be saved during the move and write a
    `complete` that the move's outcome makes false (spec decision 5). Another task is not affected."""
    two(clips, collector)
    folder = tmp_path / "tasks" / "t"
    discarded = discard(collector, wait=False)
    lines = len(events(tmp_path))
    (answer,) = capture(clips, collector)
    assert (answer["status"], answer["name"]) == ("refused", "")
    assert answer["text"] == "a discard of t is being done; try again when it ends"
    assert not (folder / "t-3").exists() and (folder / ".last").read_text(encoding="utf-8").strip() == "2"
    (line,) = events(tmp_path)[lines:]
    assert (line["event"], line["task"], line["status"]) == ("result", "t", "refused")
    other = ask(collector, type="collect", task="u", kind="capture")
    wait(clips)
    assert [a["status"] for a in other] == ["saved"]
    held_move.set()
    collector._discarding.join(5)
    assert [a["status"] for a in discarded] == ["discarded"]
    assert capture(clips, collector)[0]["status"] == "saved"


def test_a_capture_asked_for_as_soon_as_the_discard_answers_is_saved(clips, collector, tmp_path):
    """The discard's mark is cleared before its answer, not only afterwards: a capture of the same task asked for the moment
    `discarded` arrives is started, not refused as "a discard of t is being done"."""
    two(clips, collector)
    answers = []

    def answer(message):
        answers.append(message)
        if message["status"] == "discarded":
            collector.ask({"type": "collect", "task": "t", "kind": "capture", "amount": 2}, answers.append)

    collector.ask({"type": "collect", "kind": "discard", "task": "t", "name": "t-2", "amount": 2}, answer)
    collector._discarding.join(5)
    wait(clips)
    assert [(a["kind"], a["status"]) for a in answers] == [("discard", "discarded"), ("capture", "saved")]
    assert answers[1]["name"] == "t-3"


def test_a_discard_is_refused_while_any_result_of_its_task_is_written(clips, collector, tmp_path, monkeypatch):
    two(clips, collector)
    held = hold_frames(monkeypatch)
    ask(collector, type="collect", task="t", kind="capture", amount=2)  # t-3, being written
    (answer,) = discard(collector, name="t-2")
    assert (answer["status"], answer["text"]) == ("refused", "a result of t is still being written; discard once it is saved")
    held.set()
    wait(clips)


class CountedLock:
    """A lock that counts how often it has been taken, to tell whether two things happened while it was held once."""

    def __init__(self):
        self.lock, self.taken = threading.Lock(), 0

    def __enter__(self):
        self.lock.acquire()
        self.taken += 1

    def __exit__(self, *exc):
        self.lock.release()

    def locked(self):
        return self.lock.locked()


class SeenSet(set):
    """A set that notes how often the lock had been taken when each item left it."""

    def __init__(self, lock, left):
        super().__init__()
        self.lock, self.left = lock, left

    def discard(self, item):
        self.left.append((item, self.lock.locked(), self.lock.taken))
        super().discard(item)


def test_a_result_leaves_writing_in_the_block_that_writes_its_line(clips, collector, tmp_path, monkeypatch):
    """The capture leaves the set of results being written while the lock is held once, together with its result line, so no
    discard can pass its checks between the two (spec decision 5)."""
    from leafpeek.host import collecting
    clips.run(1)
    lock, left, written, real = CountedLock(), [], [], collecting.TaskCollector._line
    collector._lock, collector._writing = lock, SeenSet(lock, left)

    def line(self, fields):
        if fields.get("event") == "result":
            written.append(lock.taken)
        real(self, fields)

    monkeypatch.setattr(collecting.TaskCollector, "_line", line)
    assert capture(clips, collector)[0]["status"] == "saved"
    assert left == [(("t", "t-1"), True, written[0])] and len(written) == 1


def test_a_failed_move_leaves_the_count_and_writes_no_complete(clips, collector, tmp_path, monkeypatch):
    """The count is never lowered before a move, so a failed one leaves it as it was, and no `complete` follows from it."""
    from leafpeek.host import collecting
    two(clips, collector)
    _no_waiting(monkeypatch)
    monkeypatch.setattr(collecting.TaskCollector, "_move", staticmethod(lambda source, target: (_ for _ in ()).throw(PermissionError(13, "x"))))
    discard(collector)
    assert collector._counted["t"] == 2
    monkeypatch.undo()
    capture(clips, collector)
    assert [e["event"] for e in events(tmp_path)].count("complete") == 1


def test_a_slow_move_does_not_hold_the_lock(clips, collector, tmp_path, held_move):
    two(clips, collector)
    discard(collector, wait=False)
    answers = []
    asked = threading.Thread(target=lambda: answers.extend(ask(collector, type="collect", task="u", kind="capture")))
    asked.start()
    asked.join(2)
    still = asked.is_alive()
    held_move.set()
    asked.join(5)
    wait(clips)
    collector._discarding.join(5)
    assert not still


def test_join_waits_for_a_discard(clips, collector, tmp_path, held_move):
    two(clips, collector)
    discard(collector, wait=False)
    threading.Timer(0.2, held_move.set).start()
    collector.join(5)
    assert not collector._discarding.is_alive()


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="a real Windows lock")
def test_a_held_file_stops_the_move_on_windows(clips, collector, tmp_path):
    from leafpeek.host import collecting
    clips.run(1)
    capture(clips, collector)
    with open(tmp_path / "tasks" / "t" / "t-1" / "recording.jsonl", encoding="utf-8"):
        (answer,) = discard(collector, name="t-1")
        assert answer["status"] == "failed" and "has a file in it open" in answer["text"]
        assert collecting.count(tmp_path / "tasks", "t") == 1
    (answer,) = discard(collector, name="t-1")
    assert answer["status"] == "discarded"


# Each result is read again only when its files changed (work item
# 2026-12-14-development-plugin-the-panel-and-the-collector-re-read-every-result-of-a-task-on-every-answer).

@pytest.fixture
def reads(monkeypatch):
    """The results `collecting.read_entries` was called for, with the kept verdicts cleared before and after the test."""
    from leafpeek.host import collecting
    called, real = [], collecting.read_entries

    def counting(path):
        called.append(path.name)
        return real(path)

    monkeypatch.setattr(collecting, "read_entries", counting)
    collecting._verdicts.clear()
    yield called
    collecting._verdicts.clear()


def result(folder, name, notes="task t", pictures=1):
    """A result folder holding a recording with the notes and that many picture lines (the pictures themselves are not needed
    for counting)."""
    (folder / name).mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"type": "header", "format": recording.FORMAT, "notes": notes})]
    lines += [json.dumps({"type": "frame", "t": n / 3, "file": f"frames/{n + 1:06}.png"}) for n in range(pictures)]
    (folder / name / recording.ENTRIES_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")


def fresh_count(results, task="t"):
    """The count a new process would give: with nothing kept."""
    from leafpeek.host import collecting
    with collecting._verdicts_lock:
        kept = dict(collecting._verdicts)
        collecting._verdicts.clear()
    try:
        return collecting.count(results, task)
    finally:
        with collecting._verdicts_lock:
            collecting._verdicts.clear()
            collecting._verdicts.update(kept)


def test_a_second_count_reads_no_result_again(tmp_path, reads):
    from leafpeek.host.collecting import count
    for n in (1, 2, 3):
        result(tmp_path / "t", f"t-{n}")
    assert count(tmp_path, "t") == 3 and sorted(reads) == ["t-1", "t-2", "t-3"]
    reads.clear()
    assert count(tmp_path, "t") == 3 and reads == []


def test_a_new_result_is_the_only_one_read(tmp_path, reads):
    from leafpeek.host.collecting import count
    for n in (1, 2, 3):
        result(tmp_path / "t", f"t-{n}")
    count(tmp_path, "t")
    reads.clear()
    result(tmp_path / "t", "t-4")
    assert count(tmp_path, "t") == 4 and reads == ["t-4"]


def test_a_count_sees_every_change_to_a_result(tmp_path, reads):
    import os

    from leafpeek.host import collecting
    folder = tmp_path / "t"
    result(folder, "t-1")
    result(folder, "t-2", pictures=0)  # still being written: its header only
    assert collecting.count(tmp_path, "t") == 1 == fresh_count(tmp_path)
    with open(folder / "t-2" / recording.ENTRIES_FILE, "a", encoding="utf-8") as file:  # its first picture's line
        file.write(json.dumps({"type": "frame", "t": 0.0, "file": "frames/000001.png"}) + "\n")
    assert collecting.count(tmp_path, "t") == 2 == fresh_count(tmp_path)
    new = folder / "t-1" / (recording.ABOUT_FILE + ".new")  # other notes put in as `recording cut` does
    new.write_text(json.dumps({"notes": "something else"}), encoding="utf-8")
    os.replace(new, folder / "t-1" / recording.ABOUT_FILE)
    assert collecting.count(tmp_path, "t") == 1 == fresh_count(tmp_path)
    (folder / "discarded").mkdir()
    os.rename(folder / "t-2", folder / "discarded" / "t-2")
    assert collecting.count(tmp_path, "t") == 0 == fresh_count(tmp_path)
    assert "t-2" not in collecting._verdicts[(folder, "t")]
    os.rename(folder / "discarded" / "t-2", folder / "t-2")  # moved back by hand
    assert collecting.count(tmp_path, "t") == 1 == fresh_count(tmp_path)
    shutil.rmtree(folder / "t-2")
    result(folder, "t-2", pictures=0)  # made again under the same name, with no picture
    assert collecting.count(tmp_path, "t") == 0 == fresh_count(tmp_path)
    result(folder, "t-3")
    assert collecting.count(tmp_path, "t") == 1
    old = (folder / "t-3" / recording.ENTRIES_FILE).stat()
    result(folder, "t-3.new", notes="task x")  # the same size, and given the same time below: only its file number differs
    new = folder / "t-3.new" / recording.ENTRIES_FILE
    os.utime(new, ns=(old.st_atime_ns, old.st_mtime_ns))
    assert new.stat().st_size == old.st_size
    os.replace(new, folder / "t-3" / recording.ENTRIES_FILE)
    assert collecting.count(tmp_path, "t") == 0 == fresh_count(tmp_path)


def test_a_result_that_could_not_be_read_is_read_again(tmp_path, reads, monkeypatch):
    """A read that fails for a moment (a lock, too many open files) is not kept: the next count reads the result again."""
    from leafpeek.host import collecting
    result(tmp_path / "t", "t-1")
    real, failing = collecting.read_entries, [True]

    def once(path):
        if failing.pop() if failing else False:
            raise PermissionError("held for a moment")
        return real(path)

    monkeypatch.setattr(collecting, "read_entries", once)
    assert collecting.count(tmp_path, "t") == 0
    assert collecting.count(tmp_path, "t") == 1


@pytest.mark.skipif(__import__("sys").platform == "win32", reason="chmod does not remove read access on Windows")
def test_a_counted_result_made_unreadable_is_no_longer_counted(tmp_path, reads):
    import os

    from leafpeek.host.collecting import count
    result(tmp_path / "t", "t-1")
    file = tmp_path / "t" / "t-1" / recording.ENTRIES_FILE
    assert count(tmp_path, "t") == 1
    os.chmod(file, 0)
    try:
        assert count(tmp_path, "t") == 0
    finally:
        os.chmod(file, 0o644)
    assert count(tmp_path, "t") == 1

"""The collector: what the Development plugin asks for a collection task, checked, named and passed to Clips."""

import shutil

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
    assert not (tmp_path / "tasks").exists()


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
    assert clips.saving == "" and not (tmp_path / "tasks").exists()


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
        seen.append((path.parent / ".last").read_text().strip())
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
    assert (tmp_path / "tasks" / "t" / ".last").read_text().strip() == "1"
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

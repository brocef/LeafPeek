"""`leafpeek collect` against the fake platform with scripted key presses (spec acceptance criterion 8)."""

from __future__ import annotations

import io
import json
import queue

import yaml

from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.frames import data, labels, recording
from leafpeek.tools import collect

GUIDE = """
purpose: test
set: building
steps:
  - id: first
    instructions: Stand still.
    window: {width: 40, height: 30}
    settings: {ui_size: ideal, filter: true}
    duration: 3
    rate: 4
    sample: distinct
  - id: second
    instructions: Open the inventory.
    window: {width: 40, height: 30}
    settings: {ui_size: default, filter: false}
    duration: 2
    rate: 4
    sample: distinct
"""


# Simulated seconds after which a test is taken to be stuck: the fake clock never stops by itself, so a step
# waiting for a key that never comes would otherwise loop forever.
LIMIT = 120


class Stuck(Exception):
    pass


def run(tmp_path, keys_at, resize_at=5.0, set_override=None, interrupt_at=None, name="c1", script=()):
    """Runs the guide; `keys_at` is a list of (seconds after start, line typed). Keys typed before a step's
    confirmation prompt are thrown away, so each must be scheduled after the window wait it follows has ended."""
    path = tmp_path / "guide.yaml"
    path.write_text(GUIDE, encoding="utf-8")
    clock = FakeClock()
    start = clock.now
    game = FakeGame(script=script, clock=clock, seed_of=lambda grab: grab // 4)  # four identical pictures at a time
    typed = queue.Queue()
    pending = sorted(keys_at)

    def sleep(seconds):
        clock.sleep(seconds)
        elapsed = clock.now - start
        if elapsed > LIMIT:
            raise Stuck(f"still running after {LIMIT} simulated seconds; keys left: {pending}")
        if elapsed >= resize_at:
            game.size = (40, 30)
        while pending and elapsed >= pending[0][0]:
            typed.put(pending.pop(0)[1])
        if interrupt_at is not None and elapsed >= interrupt_at:
            raise KeyboardInterrupt

    out = io.StringIO()
    code = collect.collect(fake_platform(game), path, name=name, set_override=set_override, typed=typed,
                           clock=clock, sleep=sleep, out=out)
    return code, data.recording_path(name), out.getvalue(), start


def test_a_full_guide(tmp_path, data_folder):
    # Return to confirm step 1 (after the resize), then r during it to redo, Return to confirm again, let it run;
    # Return to confirm step 2 and let it run.
    code, path, out, start = run(tmp_path, [(6, ""), (7, "r"), (8, ""), (13, "")])
    assert code == 0
    assert "guide: test\n" in out
    entries = list(recording.read_entries(path))
    steps = [e for e in entries if e["type"] == "step"]
    ends = [e for e in entries if e["type"] == "step_end"]

    # No step starts before the window has the expected size.
    assert steps[0]["t"] >= 5.0
    assert all(e["drawing"] == {"width": 40, "height": 30} for e in entries if e["type"] == "frame")

    # Steps carry their settings; the redone first attempt is discarded.
    assert [s["id"] for s in steps] == ["first", "first", "second"]
    assert steps[0]["settings"] == {"ui_size": "ideal", "filter": True}
    assert [e["discarded"] for e in ends] == [True, False, False]

    # Samples: distinct frames only, from kept attempts only.
    samples = [json.loads(l) for l in (path / "samples.jsonl").read_text(encoding="utf-8").splitlines()]
    frames_by_step = {}
    current = None
    for e in entries:
        if e["type"] == "step":
            current = (e["id"], e["attempt"])
        elif e["type"] == "frame":
            frames_by_step.setdefault(current, []).append(e["file"])
    kept_first = frames_by_step[("first", 2)]
    first_samples = [s["frame"] for s in samples if s["step"] == "first"]
    assert first_samples and set(first_samples) <= set(kept_first) and len(first_samples) < len(kept_first)
    assert not set(first_samples) & set(frames_by_step[("first", 1)])

    # Sampled frames' labels carry the step's display settings.
    found = labels.read(path)
    assert set(found) == {s["frame"] for s in samples}
    assert found[first_samples[0]]["display"] == {"ui_size": "ideal", "filter": True}

    # The recording is listed in the guide's set.
    listed = yaml.safe_load((data_folder / "collection.yaml").read_text(encoding="utf-8"))
    assert listed["building"] == ["c1"]
    assert "samples" in out and "redone: first" in out

    # Review round 1, finding 7: the window's size is shown at every step, also when it is already right, and the
    # summary counts capture failures.
    assert out.count("the game window is 40 × 30") == 3  # first, first again, second
    assert "capture failures: 0" in out


def test_skipping_a_step_and_overriding_the_set(tmp_path, data_folder):
    # The window wait ends at 0.5 s (its first sleep), so the keys come after it.
    code, path, out, _ = run(tmp_path, [(1, "s"), (2, "")], resize_at=0, set_override="checking")
    entries = list(recording.read_entries(path))
    assert [e["id"] for e in entries if e["type"] == "step"] == ["second"]
    assert "skipped: first" in out
    assert yaml.safe_load((data_folder / "collection.yaml").read_text(encoding="utf-8"))["checking"] == ["c1"]


def test_ctrl_c_keeps_the_finished_steps(tmp_path, data_folder):
    # Step 1 is confirmed at 1 s and runs to 4 s; step 2 is confirmed at 5 s and Ctrl+C comes during it at 6 s.
    code, rec, out, _ = run(tmp_path, [(1, ""), (5, "")], resize_at=0, interrupt_at=6, name="c2")
    assert code == 0
    ends = [e for e in recording.read_entries(rec) if e["type"] == "step_end"]
    assert ends[0]["discarded"] is False and ends[-1]["discarded"] is True and ends[-1]["ended"] == "interrupted"
    assert {json.loads(l)["step"] for l in (rec / "samples.jsonl").read_text(encoding="utf-8").splitlines()} == {"first"}
    assert "stopped during second" in out


def test_the_summary_counts_capture_failures(tmp_path, data_folder):
    code, path, out, _ = run(tmp_path, [(1, "s"), (2, "")], resize_at=0, script=["minimized", "minimized"])
    assert "capture failures: 2" in out


def test_the_summary_counts_capture_failures_of_an_interrupted_step(tmp_path, data_folder):
    # Step 1 is confirmed at 1 s, its first two captures fail, and Ctrl+C comes during it at 3 s.
    code, path, out, _ = run(tmp_path, [(1, "")], resize_at=0, interrupt_at=3, script=["minimized", "minimized"])
    assert "stopped during first" in out
    assert "capture failures: 2" in out

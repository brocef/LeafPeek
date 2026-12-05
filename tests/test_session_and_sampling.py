"""Session files and the `distinct` sampling rule."""

import numpy as np
import pytest

from leafpeek.frames import sampling, session


def test_the_example_session_is_valid():
    found = session.load("sessions/example.yaml")
    assert found.steps and all(step.sample in ("all", "distinct") for step in found.steps)


def test_a_bad_session_gets_a_plain_message(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("purpose: x\nset: building\nsteps:\n  - id: a\n    instructions: hi\n    settings: {ui_size: huge}\n")
    with pytest.raises(session.SessionError, match="ui_size"):
        session.load(path)


def test_a_session_needs_steps(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("purpose: x\nset: none\nsteps: []\n")
    with pytest.raises(session.SessionError, match="at least one step"):
        session.load(path)


def bottom(value, height=24):
    pixels = np.zeros((height, 32, 3), dtype=np.uint8)
    pixels[-height // 8:] = value
    return pixels


def test_distinct_keeps_only_frames_whose_bottom_eighth_changed():
    sampler = sampling.Distinct(threshold=4)
    kept = [sampler.offer(name, pixels) for name, pixels in
            [("a", bottom(10)), ("b", bottom(12)), ("c", bottom(30)), ("d", bottom(31))]]
    assert kept == [True, False, True, False]


def test_all_keeps_everything():
    sampler = sampling.make("all", 4)
    assert all(sampler.offer(str(i), bottom(10)) for i in range(3))

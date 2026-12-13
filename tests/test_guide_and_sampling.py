"""Collection guides and the `distinct` sampling rule."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.frames import guide, sampling


def test_the_example_guide_is_valid():
    found = guide.load("guides/example.yaml")
    assert found.steps and all(step.sample in ("all", "distinct") for step in found.steps)


def test_a_bad_guide_gets_a_plain_message(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("purpose: x\nset: building\nsteps:\n  - id: a\n    instructions: hi\n    settings: {ui_size: huge}\n", encoding="utf-8")
    with pytest.raises(guide.GuideError, match="ui_size"):
        guide.load(path)


def test_a_guide_needs_steps(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("purpose: x\nset: none\nsteps: []\n", encoding="utf-8")
    with pytest.raises(guide.GuideError, match="at least one step"):
        guide.load(path)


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

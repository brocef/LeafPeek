"""Every collection guide in the repository can be run by `leafpeek collect`."""

from __future__ import annotations

from pathlib import Path

import pytest

from leafpeek.frames import guide

FILES = sorted((Path(__file__).parent.parent / "guides").glob("*.yaml"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_each_guide_loads_and_lasts_at_most_ten_minutes(path):
    loaded = guide.load(path)
    assert loaded.purpose
    assert sum(step.duration for step in loaded.steps) <= 600


def test_there_is_at_least_one_guide():
    assert FILES

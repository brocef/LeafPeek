"""Every session file in the repository can be run by `leafpeek collect`."""

from pathlib import Path

import pytest

from leafpeek.frames import session

FILES = sorted((Path(__file__).parent.parent / "sessions").glob("*.yaml"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_the_session_file_loads_and_lasts_at_most_ten_minutes(path):
    loaded = session.load(path)
    assert loaded.purpose
    assert sum(step.duration for step in loaded.steps) <= 600

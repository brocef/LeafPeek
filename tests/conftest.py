"""Shared test helpers."""

import time

import numpy as np
import pytest

from leafpeek.platform.base import Frame, GameWindow, Rect, Size


def make_window(width=32, height=24, id=7):
    return GameWindow(id=id, owner="wine", title="MapleStory", screen=Rect(100, 50, width, height), drawing=Size(width, height))


def make_frame(seed=0, width=32, height=24, at=None, window=None):
    """A frame of random pixels; `at` is a monotonic clock reading, as real frames carry (default: now)."""
    rng = np.random.default_rng(seed)
    pixels = rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    return Frame(pixels=pixels, time=time.monotonic() if at is None else at, window=window or make_window(width, height))


@pytest.fixture
def data_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    return tmp_path / "data"

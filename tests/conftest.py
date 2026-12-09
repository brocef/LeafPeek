"""Shared test helpers, and what keeps the tests out of the owner's data folder."""

import os
import time

import numpy as np
import pytest

from leafpeek.frames import keeping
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
    """The temporary data folder every test without the `owner_data` marker already has (see `_temporary_data_folder`)."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    return tmp_path / "data"


@pytest.fixture(autouse=True)
def _temporary_data_folder(request, tmp_path, monkeypatch):
    """Every test reads and writes a temporary data folder, unless it is marked `owner_data` (it reads the owner's recordings).
    This is for reading only: what keeps the owner's files safe is the guard below, since a test can undo this."""
    if request.node.get_closest_marker("owner_data") is None:
        monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))


class OwnerDataTouched(BaseException):
    """A change refused by the guard. Not an Exception, so that none of the code's own `except Exception` or `except OSError`
    handlers can swallow it."""


REFUSED: list[str] = []  # every change the guard refused in this session, for the checks after each test and at the end
_reported = [0]  # how many of them a test has already failed for


def _inside(path: str, base: str) -> bool:
    return os.path.commonpath([path, base]) == base


@pytest.fixture(scope="session", autouse=True)
def _guard(tmp_path_factory):
    """For the whole session, `keeping._change`, the one function the limit's code changes the disk through, refuses any path
    outside pytest's base temporary folder, whichever test or thread asks, and whatever LEAFPEEK_DATA says."""
    base = os.path.realpath(tmp_path_factory.getbasetemp())
    real = keeping._change

    def guarded(action, folder, name, new_name=None):
        paths = [os.path.realpath(os.path.join(folder, name))] + ([os.path.realpath(os.path.join(folder, new_name))] if new_name is not None else [])
        outside = [p for p in paths if not _inside(p, base)]
        if outside:
            REFUSED.append(f"{action} {' to '.join(outside)}")
            raise OwnerDataTouched(f"the tests may not {action} outside their temporary folders: {', '.join(outside)}")
        return real(action, folder, name, new_name)

    guarded.guard = True
    keeping._change = guarded
    # Never put back: session fixtures end before pytest_sessionfinish, and a thread that outlived its test would then get the
    # real function there, unguarded.
    return guarded


@pytest.fixture(autouse=True)
def _nothing_refused(_guard):
    """Fails a test after which the guard has refused something (a thread of its own included), or that left `_change` replaced."""
    yield
    replaced = keeping._change is not _guard
    new, _reported[0] = REFUSED[_reported[0]:], len(REFUSED)
    if new:
        pytest.fail("the guard refused changes outside the tests' temporary folders: " + "; ".join(new), pytrace=False)
    if replaced:
        pytest.fail("keeping._change was replaced and not put back", pytrace=False)


def pytest_sessionfinish(session, exitstatus):
    """A refusal made by a thread after its test ended fails the whole run."""
    late = REFUSED[_reported[0]:]
    if late:
        print("\nthe guard refused changes outside the tests' temporary folders after their tests ended: " + "; ".join(late))
        session.exitstatus = 1

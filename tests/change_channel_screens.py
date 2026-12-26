"""The owner's recording of two changes of channel (25 December 2026, 1366 x 768, 96 pictures, numbered from 0 here): on channel 28, then 18, then 35.
An announcement runs all the while, and the character stays in Perion."""

from __future__ import annotations

from pathlib import Path

import pytest

from leafpeek.frames import data

NAME = "change-channel-1"
DARK = frozenset({*range(43, 50), *range(67, 74)})  # fading or black, on the way to another channel


def recording() -> Path:
    """Its folder, before or after it was sorted; a test without it is skipped. Only for tests marked `owner_data`."""
    for folder in (data.recording_path(NAME), data.data_folder(make=False) / "tasks" / "change-channel" / NAME):
        if folder.exists():
            return folder
    pytest.skip("needs the project owner's recordings")


def frames() -> list[Path]:
    return sorted((recording() / "frames").glob("*.png"))

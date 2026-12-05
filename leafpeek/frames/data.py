"""Where LeafPeek keeps recordings and other collected data.

Recordings show other players' names and chat, so they live outside the repository (design section 14.5): in
the folder named by the LEAFPEEK_DATA environment variable, or ~/LeafPeekData.
"""

from __future__ import annotations

import os
from pathlib import Path


def data_folder() -> Path:
    named = os.environ.get("LEAFPEEK_DATA")
    return Path(named).expanduser() if named else Path.home() / "LeafPeekData"


def recordings_folder() -> Path:
    return data_folder() / "recordings"


def recording_path(name: str) -> Path:
    """A recording's folder: a bare name is placed in the recordings folder; a path is used as given."""
    candidate = Path(name).expanduser()
    if candidate.is_absolute() or len(candidate.parts) > 1:
        return candidate
    return recordings_folder() / name

"""Where LeafPeek keeps its settings and the data it collects.

The LeafPeek folder is the one named by the LEAFPEEK_DATA environment variable, or ~/LeafPeekData. It holds the settings
(`settings/`), the overlay's places (`overlay.json`) and the player's own plugins (`plugins/`). The data folder holds what
LeafPeek collects (recordings, debug pictures, learned items, the plugins' own files, the logs): it is the LeafPeek folder
unless the core's `data_folder` setting names another. Recordings show other players' names and chat, so they live outside
the repository (design section 14.5).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

_chosen: dict[Path, Path] = {}  # the data folder for each LeafPeek folder, read once per process


def leafpeek_folder() -> Path:
    named = os.environ.get("LEAFPEEK_DATA")
    return Path(named).expanduser() if named else Path.home() / "LeafPeekData"


def chosen_data_folder(value: Any, leafpeek: Path, make: bool = True) -> tuple[Path, str]:
    """The data folder that the `data_folder` setting's value gives, and why it cannot be used (empty when it can). Empty
    means the LeafPeek folder; a value must be an absolute folder or start with ~, and the folder must be possible to make.
    With `make` False the folder is never made: it is returned as the setting names it, whether it exists or not, and the
    caller checks (`leafpeek price`, which must change nothing)."""
    if value in (None, ""):
        return leafpeek, ""
    if not isinstance(value, str):
        return leafpeek, f"data_folder must be a folder, not {value!r}; using {leafpeek}"
    folder = Path(value).expanduser()
    if not (value.startswith("~") or folder.is_absolute()):
        return leafpeek, f"data_folder must be a whole path from the top, or start with ~, not {value!r}; using {leafpeek}"
    if not make:
        return folder, ""
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        return leafpeek, f"data_folder {value!r} cannot be made ({error}); using {leafpeek}"
    return folder, ""


def data_folder(make: bool = True) -> Path:
    """Reads `data_folder` from the core's settings once, quietly: the host reports what is wrong with it when it starts. With
    `make` False the folder is found the same way but never made, and nothing is kept for later calls. `leafpeek.held.StillHeld` when
    another program keeps the settings file open: the usual folder in its place would be a second one, and nobody would notice."""
    leafpeek = leafpeek_folder()
    if not make:
        from leafpeek.host.settings import read_values

        return chosen_data_folder(read_values(leafpeek / "settings" / "core.yaml").get("data_folder", ""), leafpeek, make=False)[0]
    if leafpeek not in _chosen:
        from leafpeek.host.settings import read_values  # here, so that loading leafpeek.frames does not load the host

        _chosen[leafpeek] = chosen_data_folder(read_values(leafpeek / "settings" / "core.yaml").get("data_folder", ""), leafpeek)[0]
    return _chosen[leafpeek]


def recordings_folder() -> Path:
    return data_folder() / "recordings"


def recording_path(name: str) -> Path:
    """A recording's folder: a bare name is placed in the recordings folder; a path is used as given."""
    candidate = Path(name).expanduser()
    if candidate.is_absolute() or len(candidate.parts) > 1:
        return candidate
    return recordings_folder() / name

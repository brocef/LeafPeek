"""Pictures of moments when reading failed, for finding out why. They show other players' names, so they stay in the data folder."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

import cv2

from leafpeek.engine.analysis import ReadArea
from leafpeek.engine.inputs import Observation
from leafpeek.frames import data


def save(seen: Observation, failed: Mapping[str, str], folder: Path | None = None) -> Path:
    """Writes the picture, and beside it what failed and why, in `folder` (default: the data folder's `debug`)."""
    now = datetime.now().astimezone()
    path = (folder or data.data_folder() / "debug") / f"{now:%Y%m%d-%H%M%S-%f}-{next(iter(failed))}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), seen.pixels):
        raise OSError(f"could not write {path}")
    height, width = seen.pixels.shape[:2]
    path.with_suffix(".json").write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "size": [width, height], "failed": dict(failed)}, indent=1), encoding="utf-8")
    return path


def save_area(seen: Observation, area: ReadArea, failed: Mapping[str, str], folder: Path | None = None) -> Path:
    """Writes only the part of the picture an area covers (with no other players' chat in it), and beside it what failed."""
    now = datetime.now().astimezone()
    path = (folder or data.data_folder() / "debug") / f"{now:%Y%m%d-%H%M%S-%f}-{next(iter(failed))}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), seen.pixels[area.y:area.y + area.height, area.x:area.x + area.width]):
        raise OSError(f"could not write {path}")
    height, width = seen.pixels.shape[:2]
    path.with_suffix(".json").write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "size": [width, height],
                                                     "area": [area.x, area.y, area.width, area.height], "failed": dict(failed)}, indent=1), encoding="utf-8")
    return path

"""Pictures of moments when reading failed, for finding out why. They show other players' names, so they stay in the data folder."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

import cv2

from leafpeek.engine.inputs import Observation
from leafpeek.frames import data


def save(seen: Observation, failed: Mapping[str, str]) -> Path:
    """Writes the picture, and beside it what failed and why."""
    now = datetime.now().astimezone()
    path = data.data_folder() / "debug" / f"{now:%Y%m%d-%H%M%S-%f}-{next(iter(failed))}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(path), seen.pixels):
        raise OSError(f"could not write {path}")
    height, width = seen.pixels.shape[:2]
    path.with_suffix(".json").write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "size": [width, height], "failed": dict(failed)}, indent=1))
    return path

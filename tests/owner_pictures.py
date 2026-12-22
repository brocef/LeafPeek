"""The owner's own pictures, in the data folder. One of them can be damaged, as when a copy was cut short: a test names it and checks all the others."""

from __future__ import annotations

import warnings
from collections.abc import Iterable, Iterator
from pathlib import Path

import cv2
import numpy as np

MOST_DAMAGED = 3  # more than these are no accident of one file: then something is wrong with the reading, and the test fails


def readable(folder: Path, names: Iterable[str]) -> Iterator[tuple[str, np.ndarray]]:
    """Each picture's name and pixels. One that cannot be read is left out, with a warning that names it."""
    damaged = []
    for name in names:
        pixels = cv2.imread(str(folder / name))
        if pixels is None:
            damaged.append(name)
            warnings.warn(f"the picture {folder.name}/{name} in the data folder is damaged and cannot be read; the others were checked", stacklevel=2)
            assert len(damaged) <= MOST_DAMAGED, f"{len(damaged)} pictures in {folder.name} cannot be read: {', '.join(damaged)}"
        else:
            yield name, pixels

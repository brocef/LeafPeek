"""Pictures sent in parts."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

Place = tuple[int, int, int, int]  # left, top, width and height, in pixels of the picture with the interface at its normal size


@dataclass(frozen=True)
class Parts:
    """How a picture that the engine is given was made: what its sender said of the interface's size, and which places of it were sent."""

    start: tuple[int, int] | None  # the row and column where the 2 x 2 blocks of a doubled interface begin; None at normal size
    exact: bool  # every other pixel was taken, and not each block's average (`ReadArea.exact`)
    places: Mapping[str, Place] | None  # where each named panel is; the rest of the picture is black. None: all of it was sent

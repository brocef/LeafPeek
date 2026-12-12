"""Where the Windows overlay's two windows lie among the others (part 3, spec decision 3), as pure functions. No Windows call, so
it is tested on any computer.

The contract (design 12.8): the overlay stays above the game when it is clicked, and lies below any other program's window that
covers it. So when nothing covers the game both windows are topmost, and when something does they lie directly above the game,
beneath the first window above it that is not ours (`R`). The game's window is only ever read, never named to a call that changes
a window: the canvas walks the windows above it upwards and reads each one's properties.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from leafpeek.platform.base import Rect

OVERLAP = 8  # pixels each way a window must overlap the game's drawing area to cover it (the Mac's 8 points)
LONGEST = 1000  # steps of the walk upwards: GetWindow's documentation warns that such a loop can run forever


@dataclass(frozen=True)
class Above:
    """A window above the game, as read from Windows: its handle, whether it is visible, minimized, cloaked, lets clicks through
    (`WS_EX_TRANSPARENT`) or is topmost (`WS_EX_TOPMOST`), and its visible rectangle (None when it could not be read)."""

    handle: int
    visible: bool = True
    minimized: bool = False
    cloaked: bool = False
    click_through: bool = False
    topmost: bool = False
    rect: Rect | None = None


@dataclass(frozen=True)
class Topmost:
    """Nothing covers the game: both windows topmost, controls above drawing."""


@dataclass(frozen=True)
class NotTopmost:
    """Something topmost covers the game, with only our windows between them: both not topmost, which puts them at the top of
    the windows that are not, directly above the game. No other window is named."""


@dataclass(frozen=True)
class Beneath:
    """Something covers the game: both windows directly beneath `handle`, the first window above the game that is not ours."""

    handle: int


Placement = Topmost | NotTopmost | Beneath


def walk(start: int, step: Callable[[int], int], limit: int = LONGEST) -> list[int]:
    """The windows above `start`, nearest first: `step` gives the window above one (GetWindow's GW_HWNDPREV), 0 at the top or
    when the window has gone meanwhile. At most `limit` of them; a window met twice ends it too."""
    found: list[int] = []
    seen = {start}
    handle = start
    while len(found) < limit:
        handle = step(handle)
        if not handle or handle in seen:
            break
        seen.add(handle)
        found.append(handle)
    return found


def _overlaps(area: Rect, other: Rect) -> bool:
    wide = min(area.x + area.width, other.x + other.width) - max(area.x, other.x)
    high = min(area.y + area.height, other.y + other.height) - max(area.y, other.y)
    return wide >= OVERLAP and high >= OVERLAP


def covers(window: Above, game_area: Rect, own: set[int]) -> bool:
    """Whether this window above the game covers it: not ours, visible, not minimized or cloaked, takes clicks, and overlaps the
    game's drawing area by at least 8 pixels each way."""
    return (window.handle not in own and window.visible and not window.minimized and not window.cloaked
            and not window.click_through and window.rect is not None and _overlaps(game_area, window.rect))


def covered(game_area: Rect, above: Iterable[Above], own: set[int]) -> bool:
    return any(covers(window, game_area, own) for window in above)


def reference(above: Iterable[Above], own: set[int], game: int) -> Above | None:
    """`R`: the first window above the game that is not ours. Never the game itself."""
    return next((window for window in above if window.handle not in own and window.handle != game), None)


def placement(is_covered: bool, ref: Above | None) -> Placement:
    if not is_covered:
        return Topmost()
    if ref is None or ref.topmost:
        return NotTopmost()  # beneath a topmost window ours would become topmost too
    return Beneath(ref.handle)


def in_place(above: list[int], drawing: int, controls: int) -> bool:
    """Whether our two windows already lie directly above the game, drawing then controls, so that nothing needs moving."""
    return above[:2] == [drawing, controls]

"""Where the Windows overlay's two windows lie among the others (part 3, spec decision 3), as pure functions. No Windows call, so
it is tested on any computer.

The contract (design 12.8): the overlay stays above the game when it is clicked, and lies below any other program's window that
covers it. So when nothing covers the game both windows are topmost, and when something does they lie directly above the game:
beneath the first visible window above it that is not ours (`R`), or, when `R` is topmost, beneath it at the top of the windows
that are not. Another LeafPeek's overlay over the same game is passed over: two overlays that took each other for a cover would each place
themselves beneath the other at every drawing (measured 2026-12-24). Hidden windows are passed over too: they cover nothing, and Windows refuses (access denied, measured 2026-12-21) to place
ours beneath the real game's own hidden text-input windows, which lie directly above it. The
game's window is only ever read, never named to a call that changes a window: the canvas walks the windows above it upwards and
reads each one's properties. A walk that did not reach the top (its limit, a window met twice, or a window gone during the
walk) changes nothing: the placement before it is kept. A game that is itself topmost (as a game may make its window) has only
topmost windows above it; ours then lie directly beneath `R`, topmost too.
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
    (`WS_EX_TRANSPARENT`), is topmost (`WS_EX_TOPMOST`) or is another LeafPeek's overlay, and its visible rectangle (None when it could not be read)."""

    handle: int
    visible: bool = True
    minimized: bool = False
    cloaked: bool = False
    click_through: bool = False
    topmost: bool = False
    rect: Rect | None = None
    overlay: bool = False


@dataclass(frozen=True)
class Topmost:
    """Nothing covers the game: both windows topmost, controls above drawing."""


@dataclass(frozen=True)
class NotTopmost:
    """Something covers the game, which is not topmost, and the first window above it that is not ours (`handle`) is topmost.
    Beneath a topmost window ours would become topmost too, so they are placed beneath it and then made not topmost, which puts
    them at the top of the windows that are not: directly above the game, which lies highest of those once it is clicked, and
    still beneath `handle`."""

    handle: int


@dataclass(frozen=True)
class Beneath:
    """Something covers the game: both windows directly beneath `handle`, the first window above the game that is not ours. They
    are then `topmost` as it is (placing a window beneath another makes it topmost or not as that one is): topmost only when
    the game itself is."""

    handle: int
    topmost: bool = False


Placement = Topmost | NotTopmost | Beneath


def walk(start: int, step: Callable[[int], int], exists: Callable[[int], bool] = lambda handle: True,
         limit: int = LONGEST) -> tuple[list[int], bool]:
    """The windows above `start`, nearest first, and whether the walk reached the top: `step` gives the window above one
    (GetWindow's GW_HWNDPREV), 0 at the top or when the window has gone meanwhile, which `exists` (IsWindow) tells apart. At
    most `limit` of them; a window met twice ends it too. Ended by any of these, it did not reach the top, and what it found
    says nothing about the windows beyond."""
    found: list[int] = []
    seen = {start}
    handle = start
    while len(found) < limit:
        last, handle = handle, step(handle)
        if not handle:
            return found, bool(exists(last))
        if handle in seen:
            return found, False
        seen.add(handle)
        found.append(handle)
    return found, False


def _overlaps(area: Rect, other: Rect) -> bool:
    wide = min(area.x + area.width, other.x + other.width) - max(area.x, other.x)
    high = min(area.y + area.height, other.y + other.height) - max(area.y, other.y)
    return wide >= OVERLAP and high >= OVERLAP


def covers(window: Above, game_area: Rect, own: set[int]) -> bool:
    """Whether this window above the game covers it: not ours or another LeafPeek's, visible, not minimized or cloaked, takes clicks, and overlaps the
    game's drawing area by at least 8 pixels each way."""
    return (window.handle not in own and not window.overlay and window.visible and not window.minimized and not window.cloaked
            and not window.click_through and window.rect is not None and _overlaps(game_area, window.rect))


def covered(game_area: Rect, above: Iterable[Above], own: set[int]) -> bool:
    return any(covers(window, game_area, own) for window in above)


def reference(above: Iterable[Above], own: set[int], game: int) -> Above | None:
    """`R`: the first visible window above the game that is not ours or another LeafPeek's. Never the game itself."""
    return next((window for window in above if window.visible and not window.overlay and window.handle not in own and window.handle != game), None)


def placement(is_covered: bool, ref: Above | None, game_topmost: bool = False) -> Placement:
    """Covered means some visible window above the game is not ours, so there is a reference then; without one, nothing covers it."""
    if not is_covered or ref is None:
        return Topmost()
    if ref.topmost and not game_topmost:
        return NotTopmost(ref.handle)
    return Beneath(ref.handle, topmost=ref.topmost)


def in_place(above: list[int], drawing: int, controls: int, controls_topmost: bool, placed: Placement) -> bool:
    """Whether our two windows already lie directly above the game, drawing then controls, and controls is topmost or not as
    the placement wants, so that nothing needs moving. `above` is without the hidden windows and another LeafPeek's, which may lie between."""
    wanted = isinstance(placed, Topmost) or (isinstance(placed, Beneath) and placed.topmost)
    return above[:2] == [drawing, controls] and controls_topmost == wanted

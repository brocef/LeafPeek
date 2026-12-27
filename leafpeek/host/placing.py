"""Where the overlay draws when a browser shares the game's window (design section 12.8, "a browser's share").

A browser's picture of a window holds its title bar, and nothing in the picture says how high that is. So the picture is laid on the window's
whole frame, as the system gives it, and only when its size is the frame's. A share of anything else says nothing of where the game is: then
nothing is drawn on the game, since a drawing in a wrong place marks the wrong thing. Nothing here asks a system or a clock."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from leafpeek.platform.base import GameWindow, Size

NEAR = 2  # pixels by which each side of the picture may differ from the frame's
# What to say of a share that cannot be placed, by its kind.
NOTICES = {
    "monitor": "Share the game's window, not the whole screen.",
    "browser": "Share the game's window, not a tab.",
}
UNKNOWN = "LeafPeek cannot tell what the browser shares. Share the game's window."
SIZE = "The shared window is not the game's, or its size has just changed."


@dataclass(frozen=True)
class Placed:
    """`window` is the game's window to draw on, with the picture's place and size. With a `notice` the picture has no place, `window` is the
    game's own, and `bare` gives what may be drawn. `settling`: it can fit in a moment, as while the window is being resized."""

    window: GameWindow
    notice: str = ""
    settling: bool = False


def place(window: GameWindow, scale: float | None, view: Mapping[str, Any]) -> Placed:
    """Where the view's picture lies on the screen. `scale` is how many pixels the screen has for one unit of `window`'s places (2 on a Retina
    screen, 1 on Windows), or None when it is not known."""
    picture, share = view.get("picture"), view.get("share")
    if not picture:  # none has come yet
        return Placed(window)
    drawing = Size(*picture)
    if share is None:  # from no browser, or an older host's
        return Placed(replace(window, drawing=drawing))
    surface = share.get("surface") if isinstance(share, Mapping) else None
    if surface != "window":
        return Placed(window, NOTICES.get(surface, UNKNOWN) if isinstance(surface, str) else UNKNOWN)
    frame = window.frame
    if frame is None or scale is None or abs(drawing.width - frame.width * scale) > NEAR or abs(drawing.height - frame.height * scale) > NEAR:
        return Placed(window, SIZE, settling=True)
    return Placed(replace(window, screen=frame, drawing=drawing))


def bare(view: Mapping[str, Any] | None, window: GameWindow, scale: float | None) -> dict[str, Any]:
    """The view without all that was read, for a picture that has no place: the overlay then draws its dock alone, on the game's own window, and
    nothing moves with what is read. `before_play` stays: the view is of the game as it is now, and without it the whole dock would come back
    for a moment while the window is resized at the login. The settings window still lists the plugins. Without a view, as before the first one, there are none."""
    if view is None:
        view = {"scale": scale or 1, "plugins": []}
    return {**view, "picture": [window.drawing.width, window.drawing.height], "areas": {}, "minimap_right": None, "minimap_bottom": None, "status_bar": None,
            "scale": max(1, round(view["scale"] / (scale or 1))),  # the view's is in pixels of the picture, and `window` is in units of the screen
            "plugins": [{**plugin, "shapes": [], "panel": []} for plugin in view["plugins"]]}

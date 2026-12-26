"""Choosing the game's window from the macOS window list (plan step 7).

The window-list entries below are the ones the probe printed on 2026-12-01 (step 6), without titles, since
titles are hidden until Screen Recording is allowed.
"""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")

from leafpeek.platform.base import Rect  # noqa: E402
from leafpeek.platform.mac import windows  # noqa: E402

OWNER = "MapleStory Classic World"


def entry(id, x, y, w, h, onscreen=None, owner=OWNER, layer=0, title=None):
    info = {"kCGWindowNumber": id, "kCGWindowOwnerName": owner, "kCGWindowLayer": layer,
            "kCGWindowBounds": {"X": x, "Y": y, "Width": w, "Height": h}}
    if onscreen is not None:
        info["kCGWindowIsOnscreen"] = onscreen
    if title is not None:
        info["kCGWindowName"] = title
    return info


PROBE_2026_12_01 = [
    entry(10898, 0, 0, 1800, 39), entry(10905, 1920, -1080, 1920, 30),
    entry(10908, 2184, -907, 1366, 796, onscreen=True), entry(10907, 0, 669, 500, 500),
    entry(10899, 0, -1080, 1920, 30),
    entry(1, 0, 0, 2000, 1200, owner="Finder"),
]


def test_the_largest_matching_window_wins_and_strips_are_ignored():
    window = windows.choose(PROBE_2026_12_01)
    assert window.id == 10908 and window.owner == OWNER


def test_while_the_game_starts_its_helper_window_is_not_taken_for_it():
    # Found live on 2026-12-02: while the game started, only the strips and the 500 × 500 off-screen window
    # existed, and the recorder followed that window for 16 seconds. No window smaller than the game's smallest
    # size, 800 × 600, can be the game.
    starting = [e for e in PROBE_2026_12_01 if e["kCGWindowNumber"] != 10908]
    assert windows.choose(starting) is None
    smallest = windows.choose([entry(3, 0, 0, 800, 628)]).drawing
    assert (smallest.width, smallest.height) == (800, 600)


def test_the_launcher_is_not_the_game():
    """The launcher belongs to the same application. Its window is 802 × 600, title bar included; the smallest game's is 800 × 628."""
    launcher = entry(20, 300, 200, 802, 600, onscreen=True)
    assert windows.choose([launcher]) is None
    assert windows.choose([launcher, *PROBE_2026_12_01]).id == 10908
    assert windows.choose([launcher, entry(3, 0, 0, 800, 628)]).id == 3


@pytest.mark.parametrize("width, height", [(801.6, 600.4), (802.4, 600.0), (802.0, 600.3)])
def test_the_launcher_s_size_is_rounded(width, height):
    """The window list gives a window's size with a fraction where it has one."""
    assert windows.choose([entry(20, 300, 200, width, height, onscreen=True)]) is None


def test_a_title_alone_never_identifies_the_game():
    # Found live on 2026-12-01: a Discord channel about the game was taken for the game.
    discord = entry(9056, 0, 0, 1800, 1169, owner="Discord", title="#maple-community | Maplestory Classic World - Discord")
    assert windows.choose([discord]) is None
    assert windows.choose([discord] + PROBE_2026_12_01).id == 10908


def test_nothing_matches_without_the_name():
    assert windows.choose([entry(1, 0, 0, 2000, 1200, owner="Finder")]) is None


def test_the_title_bar_is_left_out_of_the_drawing_area():
    window = windows.choose(PROBE_2026_12_01)
    assert (window.drawing.width, window.drawing.height) == (1366, 768)
    assert (window.screen.x, window.screen.y, window.screen.width, window.screen.height) == (2184, -907 + 28, 1366, 768)


def test_the_frame_is_the_whole_window_with_its_title_bar():
    """A browser's picture of the window holds the title bar, so the overlay needs where all of it stands."""
    assert windows.choose(PROBE_2026_12_01).frame == Rect(2184, -907, 1366, 796)
    full = windows.choose([entry(9, 0, 0, 1800, 1169)])
    assert full.frame == full.screen == Rect(0, 0, 1800, 1169)


def test_a_full_screen_window_has_no_title_bar():
    window = windows.choose([entry(9, 0, 0, 1800, 1169)])
    assert (window.drawing.width, window.drawing.height) == (1800, 1169)
    assert window.screen.y == 0


def test_the_window_layer_does_not_matter():
    # The probe saw the main window on layer 0, then on layer 26 (2026-12-01).
    found = windows.choose([entry(10907, 0, 669, 500, 500), entry(10908, 2184, -907, 1366, 796, onscreen=True, layer=26)])
    assert found.id == 10908


from leafpeek.platform.base import CaptureReason  # noqa: E402
from leafpeek.platform.mac import capture  # noqa: E402

SCREENS = [(0, 0, 1800, 1169), (0, -1080, 1920, 1080), (1920, -1080, 1920, 1080)]  # top-left origin, as CG reports


def test_a_visible_window_has_no_reason():
    assert capture.reason_without_capture(entry(10908, 2184, -907, 1366, 796, onscreen=True), SCREENS) is None


def test_a_window_not_on_screen_is_minimized():
    assert capture.reason_without_capture(entry(10908, 2184, -907, 1366, 796), SCREENS) is CaptureReason.MINIMIZED


def test_a_window_outside_every_screen_is_off_screen():
    info = entry(10908, 5000, 3000, 1366, 796, onscreen=True)
    assert capture.reason_without_capture(info, SCREENS) is CaptureReason.OFF_SCREEN


def test_a_missing_window_is_gone():
    assert capture.reason_without_capture(None, SCREENS) is CaptureReason.WINDOW_GONE


class QuartzSeenWhileMinimised:
    """A stand-in for Quartz behaving as the live check on 2026-12-02 found: asking the window list for one window
    (kCGWindowListOptionIncludingWindow) leaves out a minimised window, while describing it by its identifier still
    works and says it is not on screen."""
    kCGWindowListOptionOnScreenAboveWindow = 2

    kCGWindowListOptionAll = 1
    kCGWindowListExcludeDesktopElements = 16
    kCGWindowListOptionIncludingWindow = 8
    kCGNullWindowID = 0

    def __init__(self, entries):
        self.entries = {e["kCGWindowNumber"]: e for e in entries}

    def CGWindowListCopyWindowInfo(self, options, window_id):
        if options == self.kCGWindowListOptionIncludingWindow:
            e = self.entries.get(window_id)
            return [e] if e is not None and e.get("kCGWindowIsOnscreen") else []
        return list(self.entries.values())

    def CGWindowListCreateDescriptionFromArray(self, ids):
        return [self.entries[i] for i in ids if i in self.entries]


def test_a_minimised_window_is_still_followed_and_reported_minimized(monkeypatch):
    from leafpeek.platform.mac import capture

    monkeypatch.setitem(sys.modules, "Quartz", QuartzSeenWhileMinimised([entry(13456, 219, 178, 1366, 796, onscreen=False)]))
    info = windows.window_info(13456)
    assert info is not None  # not gone: it was flapping between found and lost
    assert windows.MacWindowFinder().refresh(windows.window_from_info(info)) is not None
    assert capture.reason_without_capture(info, [(0, 0, 1800, 1169)]) == capture.CaptureReason.MINIMIZED
    assert windows.window_info(99999) is None


def handed_out(kept):
    """An object as macOS hands them out: freed when the innermost pool closes. A reference that does not hold it is added to `kept`."""
    import AppKit
    import objc

    made = AppKit.NSObject.alloc().init()
    made.retain().autorelease()
    kept.append(objc.WeakRef(made))


@pytest.mark.parametrize("ask", [lambda: windows.window_info(5), lambda: windows.windows_above(5), lambda: windows.MacWindowFinder().find_game_window()],
                         ids=["one window", "the windows above it", "the search"])
def test_what_the_system_hands_out_for_the_window_list_is_freed_at_once(monkeypatch, ask):
    """Without a pool of its own each call left memory behind for as long as LeafPeek ran."""
    kept = []

    class HandsOut(QuartzSeenWhileMinimised):
        def CGWindowListCopyWindowInfo(self, options, window_id):  # noqa: N802  (Quartz's name)
            handed_out(kept)
            return super().CGWindowListCopyWindowInfo(options, window_id)

        def CGWindowListCreateDescriptionFromArray(self, ids):  # noqa: N802
            handed_out(kept)
            return super().CGWindowListCreateDescriptionFromArray(ids)

    monkeypatch.setitem(sys.modules, "Quartz", HandsOut([entry(5, 0, 0, 1366, 796, onscreen=True)]))
    assert ask()
    assert len(kept) == 1 and kept[0]() is None


def test_what_the_system_hands_out_for_the_screen_s_scale_is_freed_at_once(monkeypatch):
    """The same for how many of the screen's pixels a point has. The screen is a made-up one."""
    import AppKit

    kept = []

    class Screen:
        def frame(self):
            return AppKit.NSMakeRect(0, 0, 1800, 1169)

        def backingScaleFactor(self):  # noqa: N802  (AppKit's name)
            return 2

    class Screens:
        @staticmethod
        def screens():
            handed_out(kept)
            return [Screen()]

    monkeypatch.setattr(AppKit, "NSScreen", Screens)
    scale = windows.MacWindowFinder().backing_scale(windows.window_from_info(entry(5, 0, 0, 1366, 796)))
    assert type(scale) is float and scale == 2.0
    assert len(kept) == 1 and kept[0]() is None


def test_the_window_list_gives_python_s_own_values():
    """Nothing of the system's leaves the pool. The list is the real one, which macOS gives without asking the player."""
    plain = {bool, int, float, str}
    for info in windows._window_list():
        assert {type(value) for value in info.values()} <= plain | {dict}
        assert {type(value) for value in info["kCGWindowBounds"].values()} == {float}


GAME = {**entry(5, 0, 0, 1366, 796, onscreen=True), "kCGWindowOwnerPID": 50}


@pytest.mark.parametrize("other, expected", [
    ({}, True),
    ({"kCGWindowOwnerPID": 7}, False),  # the overlay's own windows
    ({"kCGWindowOwnerPID": 50}, False),  # the game's own thin strips
    ({"kCGWindowAlpha": 0.0}, False),
    ({"kCGWindowLayer": 2147483630}, False),  # the mouse pointer, and the sign that the screen is being recorded
    ({"kCGWindowLayer": 24, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1366, "Height": 30}}, False),  # the menu bar, over full screen while another program is active
    ({"kCGWindowLayer": 25, "kCGWindowBounds": {"X": 900, "Y": 0, "Width": 38, "Height": 30}}, False),  # a sign in the menu bar
    ({"kCGWindowLayer": 25}, True),
    ({"kCGWindowBounds": {"X": 1366, "Y": 0, "Width": 900, "Height": 800}}, False),  # beside the game
    ({"kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1, "Height": 1}}, False),  # Steam keeps a window of one pixel
])
def test_whether_another_window_covers_the_game(other, expected):
    above = {**entry(9, 300, 200, 900, 800, owner="Finder"), "kCGWindowOwnerPID": 60, "kCGWindowAlpha": 1.0, **other}
    assert windows.is_covered(GAME, [above], own=7) is expected
    assert not windows.is_covered(GAME, [], own=7)

"""Where the Windows overlay lies among the other windows (part 3, acceptance criterion 4). Pure, with made-up records: runs on any
computer."""

from leafpeek.platform.base import Rect
from leafpeek.platform.win import stacking
from leafpeek.platform.win.stacking import Above, Beneath, NotTopmost, Topmost

GAME = 100
GAME_AREA = Rect(0, 0, 1000, 700)
OWN = {1, 2}


def window(handle=500, **given):
    return Above(handle, **({"rect": Rect(900, 600, 300, 300)} | given))  # by default 100 x 100 over the game's corner


def test_a_visible_opaque_window_overlapping_by_8_pixels_each_way_covers_the_game():
    assert stacking.covered(GAME_AREA, [window(rect=Rect(992, 692, 300, 300))], OWN)


def test_7_pixels_either_way_does_not_cover_it():
    assert not stacking.covered(GAME_AREA, [window(rect=Rect(993, 0, 300, 300))], OWN)
    assert not stacking.covered(GAME_AREA, [window(rect=Rect(0, 693, 300, 300))], OWN)


def test_a_click_through_cloaked_minimized_invisible_unread_or_own_window_does_not_cover_it():
    for harmless in (window(click_through=True), window(cloaked=True), window(minimized=True), window(visible=False),
                     window(rect=None), window(handle=1), window(handle=2)):
        assert not stacking.covered(GAME_AREA, [harmless], OWN), harmless
    assert stacking.covered(GAME_AREA, [window(visible=False), window(501)], OWN)  # any one is enough


def test_the_walk_reaches_the_top_or_a_window_that_went():
    chain = {GAME: 1, 1: 2, 2: 7, 7: 0}
    assert stacking.walk(GAME, lambda h: chain.get(h, 0)) == ([1, 2, 7], True)
    assert stacking.walk(GAME, lambda h: 0) == ([], True)
    assert stacking.walk(GAME, lambda h: h + 1 if h < 103 else 0) == ([101, 102, 103], True)  # 103 went: GetWindow gives 0


def test_a_walk_cut_short_by_its_limit_or_a_window_met_twice_did_not_reach_the_top():
    found, complete = stacking.walk(GAME, lambda h: h + 1)
    assert len(found) == 1000 and not complete
    found, complete = stacking.walk(GAME, lambda h: h + 1, limit=5)
    assert len(found) == 5 and not complete
    assert stacking.walk(GAME, {GAME: 1, 1: 2, 2: 1}.get) == ([1, 2], False)
    assert stacking.walk(GAME, {GAME: 1, 1: GAME}.get) == ([1], False)


def test_the_reference_is_the_first_window_above_that_is_not_ours_and_never_the_game():
    above = [Above(1), Above(2), Above(300), Above(400)]
    assert stacking.reference(above, OWN, GAME).handle == 300
    assert stacking.reference([Above(1), Above(GAME), Above(400)], OWN, GAME).handle == 400
    assert stacking.reference([Above(1), Above(2)], OWN, GAME) is None


def test_not_covered_is_topmost_and_covered_is_beneath_the_reference():
    assert stacking.placement(False, Above(300)) == Topmost()
    assert stacking.placement(True, Above(300)) == Beneath(300)


def test_covered_with_a_topmost_reference_is_beneath_it_then_not_topmost():
    assert stacking.placement(True, Above(300, topmost=True)) == NotTopmost(300)
    assert stacking.placement(True, None) == NotTopmost(None)


def test_the_reference_is_never_the_game_in_any_placement():
    for is_covered in (False, True):
        for ref in (stacking.reference([Above(GAME), Above(300)], OWN, GAME), None):
            placed = stacking.placement(is_covered, ref)
            assert getattr(placed, "handle", None) != GAME


def test_our_windows_are_in_place_only_directly_above_the_game_drawing_then_controls():
    assert stacking.in_place([1, 2, 300], drawing=1, controls=2)
    assert not stacking.in_place([2, 1, 300], drawing=1, controls=2)
    assert not stacking.in_place([300, 1, 2], drawing=1, controls=2)
    assert not stacking.in_place([1], drawing=1, controls=2)

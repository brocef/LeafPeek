"""What the player is told of the item under the mouse, on the page and on the overlay (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and; "criterion" and "case" are its
spec's; and 2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks, for a row that is checked
already, further down). Every reason comes from whole hovers in made-up shops, picture by picture, and never from a reason put in by hand. Every seller is invented."""

from __future__ import annotations

from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from random import Random

import pytest

import leafpeek
from leafpeek.builtin.descriptions import LABELS, REASONS
from leafpeek.builtin.player_shop import PlayerShop
from leafpeek.engine.analysis import ReadArea, UnreadPart
from leafpeek.engine.loop import Looked
from leafpeek.engine.state import Accepted
from leafpeek.host.now import Now, sentences
from leafpeek.host.plugins import Drawing, find
from leafpeek.host.ui_parts import read
from leafpeek.plugin import Plugin, Unread, Value
from leafpeek.plugins.market_analyzer.checks import Check, needs_hover
from leafpeek.plugins.market_analyzer.hovers import STATS_UNREAD, Numbers
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.under_mouse import KEPT_NOW, LETTERS, NAME_COVERED, WORDS, Seen, UnderMouse
from leafpeek.plugins.market_analyzer.visits import GONE
from leafpeek.tables import equipment
from on_overlay import on_display
from test_market_analyzer import row
from test_overlay_layout import screen_for
from test_market_checks import ALIKE as ALIKE_ITEMS
from test_market_checks import CLEAN, DAY, HIDDEN, ME, MIDDLE, NEIGHBOURS, OTHERS, SCROLLED, THREE, TOP, Play, avenger, mouse, opal, panel, pointed, under

AVENGER = ("Blue Avenger (+6)", "DEX 9 (+3), LUK 10 (+10), MaxMP 5, Weapon Def. 83, 0 enhancements left")
IDLE = ("Hold the mouse on the right end of a row to read its item.",)
BLANK = "\N{NO-BREAK SPACE}"  # a line of the section without words
KEPT = "Kept for this row."
CHECKED, EARLIER = "This row is checked already.", "Checked on an earlier visit."
COVERED = "The shop's row at this place cannot be read now. Move the mouse off the list for a moment."
PAGE = "The shop's scroll bar could not be read, so the row is not certain. Move the mouse off the list, then hold it on the right end of the row."
UNSURE = "Not sure which of two rows this is. Move the mouse up or down within the row."
EDGE = "The screen's edge may have moved the details, so the row is not certain. Move the shop's window further up or to the left."
STILL = "Hold the mouse still for a moment."
UNREAD = "Its stats did not read, so they are not kept."
UNFIT = "Its stats, as read, fit no such item, so they are not kept."
ABOVE = "A row further up does not read: another window may lie over the list. If one does, move it off the list."
AT_ITS_END = "A row further up does not read: another window may lie over the list. Hold the mouse on the right end of the row."
OVER_A_ROW = "Something lies over the end of a row: it may be another window. If it is one, move it off the list."
UNREADABLE = "This row of the shop does not read, so nothing can be kept for it."
NO_BAR = "The shop's scroll bar does not read, so the row is not certain."
CHANGED = "The list changed under the mouse. Move the mouse off the list for a moment."
OVERLAY = {OVER_A_ROW: "Another window may lie over the list", ABOVE: "A row further up does not read: nothing is kept", AT_ITS_END: "Hold the mouse on the right end of the row", UNREADABLE: "This row does not read, so nothing is kept",
           NO_BAR: "The scroll bar does not read: row not certain", CHANGED: "The list changed: move the mouse off it", COVERED: "Move the mouse off the list to read the row", PAGE: "Leave the list, then hold the row's right end", UNSURE: "Not sure which row: move up or down within it",
           EDGE: "Near the screen's edge: move the shop away", STILL: "Hold the mouse still for a moment", UNREAD: "Blue Avenger: its stats did not read",
           UNFIT: "Blue Avenger: its stats fit no such item", KEPT: None, CHECKED: "This row is checked already",
           EARLIER: "Checked on an earlier visit"}
FIRST = [avenger(), *OTHERS[:5]]  # a full page whose first row is the piece: with the mouse on it the box covers the whole list
ALIKE = [avenger(), opal(1), avenger(), opal(2), opal(3), opal(4)]
SHIELD = {"name": "Steel Shield", "stats": (("Weapon Def.", 80, 0),), "slots": 7}
WRONG = (("DEX", 50, 1),)  # no Blue Avenger has it


class Told(Play):
    """Plays pictures at a pace, and gives what is told after each: the page's lines, and the overlay's line."""

    def __init__(self, pace):
        super().__init__()
        self.pace = pace

    def tell(self, state):
        raw = list(self.analyzer.rows(state, {}))
        parts = self.page()
        Drawing.of({"type": "draw", "shapes": [], "panel": [], "web_panel": parts, "data": None})
        assert parts[2]["title"] == "Under the mouse"
        name, stats, *said = ["".join(piece["text"] for piece in one["pieces"]) for one in parts[2]["parts"]]
        assert len(said) == 2 and "" not in (name, stats, *said)  # always four lines, so that nothing below moves; a line without a letter would have no height
        lines = tuple(line for line in (name, stats, " ".join(line for line in said if line != BLANK)) if line not in ("", BLANK))
        hidden = panel(on_display(raw, checks=False))
        said = [line for line in panel(on_display(raw)) if line not in hidden]
        assert len(said) < 2
        return lines, said[0] if said else None

    def see(self, rows, hover=None, seconds=None, **given):
        told = self.tell(replace(self.picture(rows, hover, **given), picture_time=self.now))
        self.now += self.pace if seconds is None else seconds
        return told

    def rest(self, rows, hover, pictures=2, **given):
        for _ in range(pictures):
            told = self.see(rows, hover, **given)
        return told


@pytest.fixture(params=[0.5, 1.3])
def game(request):
    return Told(request.param)


def says(told, sentence, item=AVENGER):
    """The page has this sentence under the item, and the overlay its short form."""
    assert told == ((*item, sentence), OVERLAY[sentence])


def right_end(k, **given):
    """The mouse at the right end of row k: the box begins beside the rows."""
    one = mouse(k, **given)
    return {**one, "place": [201, *one["place"][1:]]}


def beside(rows, k):
    """What reads of a full list then, as in the owner's pictures: the hand hides the two rows below."""
    return under(rows, k + 1, k + 2)


# Each reason: it comes with the second picture, and who does as it says gets the row kept (criteria 1, 3 and 4)

def test_all_is_well(game):
    assert game.see(THREE, mouse(2)) == (AVENGER, None)
    says(game.see(THREE, mouse(2)), KEPT)
    assert len(game.checks) == 1


@pytest.mark.parametrize("name, until, line", [("new.sqlite3", "", "1 shop visit, 6 listings kept"), ("folder", " until the Market Analyzer stops", "Until it stops: 1 visit, 6 listings")])
def test_without_a_database_all_three_places_say_until_when_it_is_kept(game, tmp_path, name, until, line):
    """One that cannot be opened is left alone, and the visits are only in memory."""
    (tmp_path / "folder").mkdir()
    store, notice = Store.opened(tmp_path / name)
    assert "recorded" not in notice and (not until or "nothing is saved until the Market Analyzer starts again" in notice)
    game.analyzer.open(store)
    for _ in range(3):
        told = game.see(THREE, mouse(2))
    first = panel(on_display(list(game.analyzer.rows(game.picture(THREE), {}))))[0]
    kept = next(pair["value"] for pair in game.page()[1]["pairs"] if pair["label"] == "Recorded so far")
    game.analyzer.store.close()
    assert told == ((*AVENGER, f"Kept for this row{until}."), None)
    assert first == line
    assert kept == f"1 shop visit, 6 listings{until}"


def test_a_covered_row(game):
    game.see(THREE)
    assert game.see(under(THREE, 2, 3), mouse(2)) == (AVENGER, None)
    says(game.see(under(THREE, 2, 3), mouse(2)), COVERED)
    says(game.see(THREE), KEPT)


def test_a_covered_row_that_was_never_read(game):
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)
    says(game.see(THREE), KEPT)


def test_a_covered_first_row_whose_page_is_not_known(game):
    """To hover it again fails each time, and the right end of the row works."""
    for _ in range(3):
        game.see(FIRST, bar=TOP)
        says(game.rest([None] * 6, mouse(0), bar=HIDDEN), PAGE)
    game.see(FIRST, bar=TOP)
    assert game.checks == []
    says(game.rest(beside(FIRST, 0), right_end(0), bar=HIDDEN), KEPT)


def test_alike_rows_on_a_page_that_is_not_known_are_not_said_to_be_kept(game):
    """A check is made, of no slot, and the row still asks for a hover."""
    says(game.rest(ALIKE, mouse(0), bar=HIDDEN), PAGE)
    assert len(game.checks) == 1
    game.see(ALIKE, bar=TOP)
    says(game.rest(beside(ALIKE, 0), right_end(0), bar=HIDDEN), KEPT)


def test_one_of_two_rows(game):
    rows = [avenger(), avenger(900_000), *OTHERS[:4]]
    says(game.rest(rows, mouse(0, 34)), UNSURE)
    says(game.see(rows, mouse(0, 20)), STILL)
    says(game.see(rows, mouse(0, 20)), KEPT)


def test_a_row_that_reads_beside_one_that_does_not(game):
    """The row under the mouse is read, so nothing may say that it is not."""
    rows = [opal(1), avenger(), *OTHERS[:4]]
    says(game.rest(under(rows, 0), mouse(1)), UNSURE)
    says(game.see(under(rows, 0), mouse(1, 30)), STILL)
    says(game.see(under(rows, 0), mouse(1, 30)), KEPT)


def test_a_box_at_the_edge(game):
    says(game.rest(THREE, mouse(2, at_edge=True)), EDGE)
    says(game.rest(THREE, mouse(2)), KEPT)


def test_a_mouse_that_moves(game):
    assert game.see(THREE, mouse(2, 4)) == (AVENGER, None)
    for into in (8, 12, 16):
        says(game.see(THREE, mouse(2, into)), STILL)
    says(game.see(THREE, mouse(2, 16)), KEPT)


@pytest.mark.parametrize("covered", [(), (2, 3)])
@pytest.mark.parametrize("bad, sentence", [({"stats": None}, UNREAD), ({"stats": WRONG}, UNFIT), ({"slots": 11}, UNFIT)])
def test_numbers_that_cannot_be_kept_come_before_a_covered_row(game, bad, sentence, covered):
    """Else the player would move the mouse away for nothing."""
    game.see(THREE)
    hover = mouse(2, **bad)
    lines, line = game.rest(under(THREE, *covered), hover)
    assert lines[-1] == sentence and line == OVERLAY[sentence] and lines[0] == AVENGER[0]
    assert len(lines) == (2 if sentence == UNREAD else 3)
    assert game.see(THREE)[0][-1] == sentence and game.checks == []  # nor is it kept once the mouse is off the list


@pytest.mark.parametrize("bad, sentence", [({"stats": None}, UNREAD), ({"stats": WRONG}, UNFIT)])
def test_and_before_an_edge_two_rows_and_a_page_that_is_not_known(game, bad, sentence):
    for rows, hover, given in ((THREE, mouse(2, at_edge=True, **bad), {}), ([avenger(), avenger(900_000)], mouse(0, 34, **bad), {}),
                               ([None] * 6, mouse(0, **bad), {"bar": HIDDEN})):
        assert Told(game.pace).rest(rows, hover, **given)[0][-1] == sentence


def test_a_name_that_does_not_read(game):
    """Case 6: the row that its numbers fit is kept all the same."""
    unnamed = "Name not read", AVENGER[1]
    assert game.see(THREE, mouse(2, name=None)) == (unnamed, None)
    says(game.see(THREE, mouse(2, name=None)), KEPT, unnamed)
    assert Told(game.pace).rest(THREE, mouse(2, name=None, stats=None)) == (("Name not read",), None)  # it can be a potion


def test_the_overlay_leaves_out_a_name_it_has_no_room_for(game):
    name, longest = "Bazlud", max((piece.name for piece in equipment.every() if needs_hover(piece.name)), key=len)
    for shown, line in ((name, f"{name}: its stats did not read"), (longest, "Its stats did not read")):
        told = Told(game.pace).rest([row(shown, 5, category="Equip")], mouse(0, name=shown, stats=None))
        assert told[1] == line and len(line) <= LETTERS
    assert all(short is None or len(short) <= LETTERS for _, short in WORDS.values())


@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("side", [-1, 1])
@pytest.mark.parametrize("kind", NEIGHBOURS)
def test_at_every_height_of_the_mouse_what_is_said_holds(kind, side, maker):
    """Beside each kind of row: "kept" only with the row's own price in its slot, and where two rows are in question another height of the same row works."""
    rows = [opal(501), opal(502), avenger(), opal(503), opal(504)]
    rows[2 + side] = NEIGHBOURS[kind]
    said = set()
    for into in range(36):
        game = Told(0.5)
        lines, line = game.rest(rows, mouse(2, into, maker=maker))
        assert (lines, line) in ((AVENGER, None), ((*AVENGER, KEPT), None), ((*AVENGER, UNSURE), OVERLAY[UNSURE]))
        assert ([(c.price, c.spot) for c in game.checks] == [(1_200_000, ("top", 2))]) is (lines[2:] == (KEPT,))
        said |= {*lines[2:]}
    assert KEPT in said and said == ({KEPT} if kind == "another item" else {KEPT, UNSURE})


# For each reason a shop in which it would be untrue (criterion 2)

def silent(told, item=AVENGER):
    assert told == (item, None)


SHIELD_READ = ("Steel Shield (+6)", "Weapon Def. 80, 7 enhancements left")


def test_the_player_s_own_inventory_over_a_row_that_was_another_item(game):
    """No row is asked for: to move the mouse off the list would do nothing."""
    game.see(THREE)
    silent(game.rest(under(THREE, 1, 2, 3, 4, 5), mouse(1), pictures=4))
    silent(game.rest(under(THREE, 2, 3, 4, 5), mouse(2, **SHIELD), pictures=4), SHIELD_READ)
    silent(game.rest(under(THREE, 2, 3, 4, 5), mouse(2, **{**SHIELD, "stats": None})), ("Steel Shield (+6)", "Stats not read"))
    silent(game.rest(under(THREE, 2, 3, 4, 5), mouse(2, **{**SHIELD, "stats": WRONG})), ("Steel Shield (+6)", "DEX 50 (+1), 7 enhancements left"))


def test_an_inventory_piece_at_the_edge(game):
    game.see(THREE)
    silent(game.rest(under(THREE, 3), mouse(2, at_edge=True, **SHIELD)), SHIELD_READ)
    for into in (4, 8):  # nor that the mouse should rest
        silent(game.see(under(THREE, 3), mouse(2, into, at_edge=True, **SHIELD)), SHIELD_READ)


def test_an_edge_moves_a_box_only_up_and_to_the_left(game):
    """So a piece in the inventory beside the shop, or below the only row of its name, is none of that row, though the names are the same."""
    beside_the_shop = {**mouse(2, at_edge=True), "place": [400, 282, 224, 200]}
    silent(game.rest(THREE, beside_the_shop, pictures=3))
    silent(Told(game.pace).rest(THREE, mouse(4, at_edge=True)))
    says(Told(game.pace).rest(THREE, mouse(1, at_edge=True)), EDGE)


def test_a_piece_over_rows_of_other_items_that_read(game):
    for hover in (mouse(0), mouse(0, 4), mouse(0, 8), mouse(0, at_edge=True)):
        silent(Told(game.pace).rest(OTHERS, hover))
    game.see(OTHERS, mouse(0, 4))
    silent(game.see(OTHERS, mouse(0, 8)))


@pytest.mark.parametrize("name", ["Opal", "Red Potion", "Stone Golem Hat"])
def test_an_item_that_needs_no_check(game, name):
    rows, said = [row(name, 5), *OTHERS[:5]], (NO_CHECK,) if name != "Stone Golem Hat" else ()  # which no table has, so nobody knows
    game.see(rows)
    for hover in (mouse(0, name=name, stats=None), mouse(0, name=name, stats=None, at_edge=True)):
        silent(game.rest([None] * 6, hover, bar=HIDDEN), (f"{name} (+6)", *said))
        silent(game.rest(under(rows, 0), hover), (f"{name} (+6)", *said))


def test_a_known_page_is_not_called_unknown(game):
    """The bar is hidden, and the rows above say that the page is the one before."""
    game.see(THREE, bar=TOP)
    says(game.rest(under(THREE, 2, 3, 4, 5), mouse(2), bar=HIDDEN), COVERED)
    says(game.see(THREE, bar=TOP), KEPT)


def test_a_row_that_is_checked_already(game):
    """Nothing is missing, whatever is covered, moved or at the edge."""
    game.rest(THREE, mouse(2))
    game.see(THREE, seconds=9)
    says(game.see(under(THREE, 2, 3), mouse(2)), CHECKED)
    says(game.see(under(THREE, 2, 3), mouse(2, at_edge=True)), CHECKED)
    game.see(THREE, seconds=9)
    says(game.see(THREE, mouse(2, 4)), CHECKED)
    says(game.see(THREE, mouse(2, 8)), CHECKED)  # and not "hold it still"
    says(game.see(THREE, mouse(2, stats=None)), CHECKED, AVENGER[:1])  # nor "stats not read"


def test_a_hand_found_in_one_picture_only_is_no_mouse_that_moved(game):
    game.see(THREE, mouse(2))
    silent(game.see(THREE, pointed(2, 10)))
    says(game.see(THREE, pointed(2, 10)), KEPT)


def test_a_box_at_the_edge_whose_mouse_the_hand_shows(game):
    says(game.rest(THREE, pointed(2, 10, at_edge=True)), KEPT)


def test_another_window_over_the_list(game):
    """A row well above does not read, so nobody knows what lies there, and it says so."""
    for rows, hover in ((under(THREE, 0, 2), mouse(2)), (under(THREE, 0), mouse(2)), ([None, opal(), opal(), avenger(), avenger(9)], mouse(3, 34))):
        says(Told(game.pace).rest(rows, hover), ABOVE)


CLEANED = "Blue Avenger (+6)", "DEX 6, MaxMP 5, Weapon Def. 83, 10 enhancements left"
END = (False, True, 186)  # the scroll bar at the list's end


def test_kept_is_not_said_of_another_piece_at_the_same_price(game):
    """The row has a check, of the piece that stood there before."""
    says(game.rest(THREE, mouse(2)), KEPT)
    game.see(THREE, seconds=9)
    silent(game.see(THREE, mouse(2, 4, stats=CLEAN, slots=10)), CLEANED)
    says(game.see(THREE, mouse(2, 8, stats=CLEAN, slots=10)), STILL, CLEANED)
    silent(game.see(THREE), CLEANED)
    game.see(THREE, {**mouse(2, 4), "improved": 5})
    says(game.see(THREE, {**mouse(2, 8), "improved": 5}), STILL, ("Blue Avenger (+5)", AVENGER[1]))
    assert [(c.slots, c.ended) for c in game.checks] == [(0, None)]
    says(game.rest(THREE, mouse(2, 8, stats=CLEAN, slots=10)), KEPT, CLEANED)


def test_nor_when_the_mouse_moves_over_a_piece_whose_name_does_not_read(game):
    """What did read is what the check has."""
    says(game.rest(THREE, mouse(2)), KEPT)
    game.see(THREE, seconds=9)
    for into in (4, 8):
        says(game.see(THREE, mouse(2, into, name=None)), CHECKED, ("Name not read", AVENGER[1]))


def test_kept_goes_with_its_check(game):
    """The box hid the scroll bar, and the next picture shows another page: nobody knows any more which page the row was on."""
    game.see(FIRST, bar=TOP)
    says(game.rest(beside(FIRST, 0), right_end(0), bar=HIDDEN), KEPT)
    silent(game.see([opal(n) for n in range(601, 607)], bar=END, seconds=0.1))
    assert [c.spot for c in game.checks] == [None]


def test_kept_is_not_said_when_another_hover_s_check_is_the_row_s(game):
    """Both waited for the row. The one hovered last has one picture alone, and what its first hover read was read before the other's."""
    fast = Told(0.25)
    fast.rest(under(THREE, 2, 3), mouse(2))
    fast.rest(under(THREE, 2, 3), mouse(2, stats=CLEAN, slots=10))
    fast.see(under(THREE, 2, 3), mouse(2))
    silent(fast.see(THREE))
    assert [c.slots for c in fast.checks if c.ended is None] == [10]


def test_kept_stays_when_the_piece_sells(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    says(game.see([*THREE[:2], avenger(sold=True), *THREE[3:]], seconds=0.1), KEPT)


def test_a_row_that_never_reads_is_not_said_to_read_with_the_mouse_away(game):
    game.see(under(THREE, 2))
    game.see(under(THREE, 2))
    for hover in (mouse(2), mouse(2, 14), mouse(2, 18), mouse(2, at_edge=True), mouse(2, 30)):
        silent(game.see(under(THREE, 2, 3), hover))
        silent(game.see(under(THREE, 2, 3), hover))
        silent(game.see(under(THREE, 2)))
    silent(game.rest(under(THREE, 2, 3), mouse(2, stats=None)), (AVENGER[0], "Stats not read"))
    game.see(under(THREE, 2), seconds=9)
    says(game.rest(THREE, mouse(2, stats=None)), UNREAD, AVENGER[:1])  # it reads after all
    game.see(THREE)
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)


def test_one_picture_without_the_row_says_nothing_yet(game):
    game.see(THREE)
    game.see(under(THREE, 2))
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)


def test_two_rows_of_which_one_never_reads(game):
    """The mouse can be on either, so the other one alone would make no check."""
    rows = [avenger(), avenger(900_000), *OTHERS[:4]]
    for _ in range(2):
        game.see(under(rows, 0))
    silent(game.rest(under(rows, 0, 1), mouse(0, 34)))
    says(game.rest(under(rows, 0, 1), mouse(1, 30)), COVERED)


def test_a_row_that_never_reads_beside_the_one_under_the_mouse(game):
    """The row above never reads: further down in its own row the piece is kept, also without the row above."""
    rows = [opal(1), avenger(), *OTHERS[:4]]
    for _ in range(2):
        game.see(under(rows, 0))
    says(game.rest(under(rows, 0), mouse(1)), UNSURE)
    says(game.rest(under(rows, 0), mouse(1, 30)), KEPT)


@pytest.mark.parametrize("given", [{}, {"at_edge": True}])
def test_the_inventory_over_rows_that_all_read_while_the_bar_is_hidden(game, given):
    """They are another item's on the page that was last seen, so the scroll bar has nothing to do with it."""
    game.see(OTHERS, bar=TOP)
    silent(game.rest([None] * 6, mouse(1, **given), bar=HIDDEN))
    silent(game.see([None] * 6, mouse(1, 14, **given), bar=HIDDEN))
    game.see(FIRST, bar=END)
    says(game.rest([None] * 6, mouse(0, **given), bar=HIDDEN), EDGE if given else PAGE)


def test_a_page_turned_while_the_bar_was_hidden_is_not_the_one_seen_before(game):
    """A row reads otherwise, so what stood on the page before says nothing."""
    game.see(OTHERS, bar=TOP)
    game.rest([None, None, opal(9), None, None, None], mouse(5, name="Opal", stats=None), bar=HIDDEN)
    says(game.rest([None] * 6, mouse(1), bar=HIDDEN), PAGE)
    game.see(OTHERS, bar=TOP)
    silent(game.rest([None] * 6, mouse(1), bar=HIDDEN))
    says(game.rest([None] * 3, mouse(1), bar=HIDDEN), PAGE)  # nor has it as many rows


def test_a_row_that_reads_first_while_the_bar_is_hidden(game):
    game.see(under(OTHERS, 1), bar=TOP)
    silent(game.rest(OTHERS, mouse(1, stats=None), bar=HIDDEN), (AVENGER[0], "Stats not read"))


def test_a_bar_that_never_reads_is_not_said_to_read_with_the_mouse_away(game):
    for _ in range(2):
        game.see(ALIKE, bar=HIDDEN)
    says(game.rest([None] * 6, mouse(0), bar=HIDDEN), NO_BAR)
    says(game.rest(ALIKE, mouse(0), bar=HIDDEN), NO_BAR)
    says(game.see(ALIKE, mouse(0, 14), bar=HIDDEN), NO_BAR)


def test_a_row_that_is_checked_already_while_the_bar_is_hidden(game):
    game.see(FIRST, bar=TOP)
    says(game.rest(beside(FIRST, 0), right_end(0), bar=HIDDEN), KEPT)
    game.see(FIRST, bar=TOP, seconds=9)
    silent(game.rest([None] * 6, mouse(0), bar=HIDDEN))
    says(game.rest([None] * 6, mouse(0, stats=CLEAN, slots=10), bar=HIDDEN), PAGE, CLEANED)  # another piece


def test_an_item_without_stats_that_shares_a_piece_s_name(game):
    """Hero's Gladius is a sword, or an Etc item, whose description has no stats. Only a piece has a number behind its name."""
    rows = [*OTHERS[:2], row("Hero's Gladius", 9, category=None), *OTHERS[2:5]]
    etc = {**mouse(2, name="Hero's Gladius", stats=None), "improved": 0}
    silent(game.rest(rows, etc), ("Hero's Gladius",))
    silent(game.see(rows, {**etc, "place": mouse(2, 14)["place"]}), ("Hero's Gladius",))
    silent(Told(game.pace).rest(under(rows, 2, 3), etc), ("Hero's Gladius",))
    assert Told(game.pace).rest(rows, {**etc, "improved": 1})[0] == ("Hero's Gladius (+1)", UNREAD)


# When a line comes and goes (criteria 4 and 5)

def test_what_was_said_stays_for_two_seconds(game):
    game.rest(THREE, mouse(2))
    closed = game.now
    says(game.see(THREE, seconds=1.9), KEPT)
    says(game.see(THREE, seconds=0.2), KEPT)
    assert game.now == pytest.approx(closed + 2.1) and game.see(THREE) == (IDLE, None)


def test_a_check_that_comes_late_is_told_for_two_seconds(game):
    """The row reads only 2.9 seconds after the description, when nothing was said any more."""
    game.rest(under(THREE, 2, 3), mouse(2))
    game.now += 0.25 - game.pace  # after the last picture with the box
    says(game.see(under(THREE, 2, 3), seconds=2.25), COVERED)
    assert game.see(under(THREE, 2, 3), seconds=0.4) == (IDLE, None)
    says(game.see(THREE, seconds=1.9), KEPT)
    says(game.see(THREE, seconds=0.2), KEPT)
    assert game.see(THREE) == (IDLE, None)


def test_the_advice_about_a_covered_row_goes_when_nothing_waits_any_more(game):
    """The row reads, and is another piece: to move the mouse off the list again would do nothing."""
    game.see(under(THREE, 2, 3))
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)
    says(game.see(under(THREE, 2, 3)), COVERED)
    silent(game.see([*OTHERS[:2], opal(9), *OTHERS[2:5]], seconds=0.1))


def test_hold_it_still_goes_with_the_box(game):
    game.see(THREE, mouse(2, 4))
    says(game.see(THREE, mouse(2, 8)), STILL)
    silent(game.see(THREE))


def test_the_mouse_leaves_before_the_check_is_made(game):
    assert game.see(THREE, mouse(2)) == (AVENGER, None)
    silent(game.see(THREE, seconds=2.1))
    assert game.see(THREE) == (IDLE, None) and game.checks == []


BAZLUD = {"name": "Bazlud", "stats": (("Weapon Attack", 62, 0),), "slots": 7}
BAZLUD_READ = ("Bazlud (+6)", "Weapon Attack 62, 7 enhancements left")


@pytest.mark.parametrize("sentence, rows, hover, given", [
    (KEPT, THREE, mouse(2), {}), (COVERED, under(THREE, 2, 3), mouse(2), {}), (PAGE, [None] * 6, mouse(0), {"bar": HIDDEN}),
    (UNSURE, [avenger(), avenger(9), *OTHERS[:4]], mouse(0, 34), {}), (EDGE, THREE, mouse(2, at_edge=True), {}), (UNREAD, THREE, mouse(2, stats=None), {}),
    (UNFIT, THREE, mouse(2, stats=WRONG), {})])
def test_a_line_goes_at_once_with_its_item(game, sentence, rows, hover, given):
    for other, read in ((mouse(3, **BAZLUD), BAZLUD_READ), (mouse(3, name="Opal", stats=None), ("Opal (+6)", NO_CHECK)), (mouse(2, stats=CLEAN, slots=10), None)):
        play = Told(game.pace)
        assert play.rest(rows, hover, **given)[0][-1] == sentence
        lines, line = play.see(rows, other, **given)
        assert line is None and (lines == read if read else sentence not in lines)


def test_an_alike_piece_in_the_next_row_does_not_get_the_line_of_the_one_before(game):
    """Their numbers are the same, and only the rows differ."""
    rows = [avenger(1_000_000 + n) for n in range(6)]
    says(game.rest(rows, pointed(1, 10)), KEPT)
    says(game.see(rows, pointed(2, 10)), STILL)
    says(game.see(rows, pointed(2, 10)), KEPT)
    game.see(rows, seconds=9)
    says(game.rest(under(rows, 4), pointed(4, 10)), COVERED)
    says(game.see(under(rows, 4), pointed(5, 10)), STILL)


@pytest.mark.parametrize("pictures", [1, 2])
@pytest.mark.parametrize("read", [True, False])
def test_ten_items_quickly(game, pictures, read):
    """No sentence ever stands under another item's name; one that has two pictures gets its own with the second."""
    five = [({}, AVENGER), (BAZLUD, BAZLUD_READ), (SHIELD, SHIELD_READ), ({"stats": CLEAN, "slots": 10}, None), (BAZLUD, BAZLUD_READ)]
    pieces = [(mouse(k, **piece), said) for k, (piece, said) in enumerate(five)]
    rows = [row(one["name"], 1000 + n, category="Equip") for n, (one, _) in enumerate(pieces)]
    game.see(rows)
    for turn, (k, (hover, item)) in enumerate([*enumerate(pieces)] * 2):
        checked = turn > 4 and pictures == 2 and (read or k == 0 or bool(game.checks))
        shown = rows if read else under(rows, *range(k, 5))
        for n in range(pictures):
            lines, line = game.see(shown, hover)
            assert lines[0] == f"{hover['name']} (+6)" and (item is None or lines[:2] == item)
            if n == 0 and not (checked and lines[2:] == (CHECKED,)):
                assert len(lines) == 2 and line is None and not (checked and read)  # one that is checked says so at once
        if pictures == 2:
            assert lines[2:] in ((KEPT,), (COVERED,), (CHECKED,), ()) and (lines[2:] == ((CHECKED if checked else KEPT),)) >= read


def test_a_check_made_as_the_mouse_leaves_is_told_of_its_own_piece_only(game):
    """The last item was seen in one picture, so the check is the one before's."""
    rows = [*OTHERS[:2], avenger(), avenger(900_000), row("Bazlud", 9, category="Equip"), OTHERS[2]]
    for first, last, read in ((pointed(2, 10), pointed(3, 10), AVENGER), (mouse(2, 30), mouse(4, 30, **BAZLUD), BAZLUD_READ), (pointed(2, 10), pointed(2, 10, slots=1), None)):
        play = Told(game.pace)
        play.rest(under(rows, 2, 3, 4), first)
        play.see(under(rows, 2, 3, 4), last)
        lines, line = play.see(rows, seconds=0.1)
        assert len(play.checks) == 1 and line is None and len(lines) == 2 and (read is None or lines == read)


def test_kept_stays_while_the_row_is_covered_again_and_goes_when_another_piece_is_there(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    for into in (12, 12, 14):
        says(game.see(under(THREE, 2, 3), mouse(2, into)), KEPT)
    silent(game.see([*THREE[:2], avenger(900_000), *THREE[3:]], mouse(2, 14)))


def test_the_edge_is_told_of_two_pictures_at_it_and_not_of_the_inventory_beside(game):
    game.see(THREE, mouse(2, 4))
    silent(game.see(THREE, mouse(1, at_edge=True)))
    says(game.see(THREE, mouse(1, at_edge=True)), EDGE)
    silent(game.see(THREE, {**mouse(1, at_edge=True), "place": [400, 282, 224, 200]}))


def test_while_the_mouse_looks_for_the_right_place_the_advice_stays(game):
    """To move within the row is what it says, so "hold it still" would speak against it."""
    rows = [avenger(), avenger(900_000), *OTHERS[:4]]
    says(game.rest(rows, mouse(0, 33)), UNSURE)
    says(game.see(rows, mouse(0, 34)), UNSURE)
    says(game.rest(under(rows, 0, 1), mouse(0, 10)), COVERED)
    says(game.see(under(rows, 0, 1), mouse(0, 12)), COVERED)  # the hover before still waits for this row


def test_a_picture_sent_again_changes_nothing(game):
    """A browser sends its last one while the game stands still."""
    game.see(THREE)
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)
    newest = game.now - game.pace
    for _ in range(12):
        says(game.tell(replace(game.picture(under(THREE, 2, 3), mouse(2)), picture_time=game.now, new_picture_time=newest)), COVERED)
        game.now += 0.5


def test_when_no_picture_comes_any_more_the_overlay_s_line_goes(game):
    game.see(THREE)
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)
    state = game.picture(under(THREE, 2, 3), mouse(2))
    said = [game.tell(replace(state, time=game.now + after, new_picture_time=game.now - game.pace)) for after in (0.0, 1.9, 2.1)]
    assert [line for _, line in said] == [OVERLAY[COVERED]] * 2 + [None]
    assert {lines for lines, _ in said} == {("No player shop in sight.",)}


def test_a_description_that_is_only_not_seen_is_told_as_closed(game):
    says(game.rest(THREE, mouse(2, stats=None)), UNREAD, AVENGER[:1])
    state = replace(game.picture(THREE, mouse(2)), picture_time=game.now)
    state.values["equipment_numbers"] = Value((), game.now, False)
    says(game.tell(state), UNREAD, AVENGER[:1])


@pytest.mark.parametrize("sentence, rows, hover", [
    (COVERED, under(THREE, 2, 3), mouse(2)), (UNSURE, [avenger(), avenger(9), *OTHERS[:4]], mouse(0, 34)), (EDGE, THREE, mouse(2, at_edge=True))])
def test_a_box_that_one_picture_missed_keeps_its_line(game, sentence, rows, hover):
    says(game.rest(rows, hover), sentence)
    for given in (None, hover, hover):
        says(game.see(rows, given), sentence)


# The section, and where the line stands (criterion 6)

def test_the_section_says_why_it_is_empty(game):
    assert game.tell(replace(game.state(None), picture_time=game.now)) == (("No player shop in sight.",), None)
    assert game.see(THREE, seller=None) == (("The seller's name is not read, so nothing is kept.",), None)
    assert game.see(THREE) == (IDLE, None)
    game.rest(THREE, mouse(2))
    game.now += 9
    game.tell(replace(game.state(None), picture_time=game.now))
    assert game.see(THREE) == (IDLE, None)


def test_after_a_while_without_the_seller_s_name_nothing_old_is_told(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    for _ in range(5):  # for a short while the shop is still taken for the seller's
        told = game.see(THREE, mouse(2), seller=None, seconds=1.3)
    assert told == (("The seller's name is not read, so nothing is kept.",), None)
    assert game.see(THREE) == (IDLE, None)


def test_the_sections_keep_their_places():
    """The web page closes what the player opened when a part changes its place."""
    game = Told(0.5)
    titles = []
    for state in (game.state(None), game.picture(THREE), game.picture(THREE, mouse(2))):
        game.tell(replace(state, picture_time=game.now))
        titles.append([part.get("title", part["type"]).split("'")[0] for part in game.page()])
        game.now += 0.5
    assert titles[0] == ["input", "pairs", "Under the mouse", "Shop open now", "Items recorded", "Newest listings"]
    assert titles[1] == titles[2] == [*titles[0][:3], "Seller D", *titles[0][4:]]


def test_it_is_told_in_the_player_s_own_shop_too(game):
    game.see(THREE, seller=ME)
    says(game.rest(under(THREE, 2, 3), mouse(2), seller=ME), COVERED)
    says(game.see(THREE, seller=ME), KEPT)


def test_another_shop_does_not_get_what_was_said_in_the_one_before(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    assert game.see(OTHERS, seller="Seller E", title="Other wares", seconds=0.1) == (IDLE, None)


# Which part does not read, from what the reader says of it

def part(kind, code, box=1, **facts):
    return Unread("descriptions", kind, code, {"box": box, **facts}, (1, 2, 3, 4))


KNOCKBACK = part("stat", "value_unread", line=4, stat="Knockback Chance", lines=5, read=4)
LEVEL, JOBS = part("requirement", "unread", need="level"), part("jobs", "unread")
LAST, WORD = part("stats", "no_last_line", lines=4, read=4), part("stat", "word_unread", line=1, stat="Type", lines=5, read=5)
LABEL = part("stat", "label_unread", line=3, lines=5, read=4)
SUM = part("stat", "sum_differs", line=2, stat="STR", lines=5, read=4)  # it reads, and its numbers do not add up
ON_NAME = part("name", "covered")
POINTER = "The mouse pointer lies on its name, which does not read. Move the mouse a little up or down."
NO_STATS = mouse(2, stats=None)


def with_parts(game, rows, hover, *unread, seconds=None, **given):
    told = game.tell(replace(game.picture(rows, hover, **given), picture_time=game.now, unread=unread))
    game.now += game.pace if seconds is None else seconds
    return told


@pytest.mark.parametrize("unread, sentence, line", [
    ([KNOCKBACK], "“Knockback Chance” does not read, so its stats are not kept.", "Blue Avenger: “Knockback Chance” does not read"),
    ([LABEL], "Line 3 of its stats does not read, so they are not kept.", "Blue Avenger: line 3 of its stats does not read"),
    ([LEVEL], "The level it needs does not read, so its stats are not kept.", "Blue Avenger: the level it needs does not read"),
    ([part("requirement", "unread", need="str")], "The STR it needs does not read, so its stats are not kept.", "Blue Avenger: the STR it needs does not read"),
    ([JOBS], "The row of its jobs does not read, so its stats are not kept.", "Blue Avenger: the row of its jobs does not read"),
    ([LAST], "Not all lines of its stats read, so they are not kept.", "Blue Avenger: not all lines of its stats read"),
    ([LEVEL, LAST], "The level it needs and 1 more do not read, so none are kept.", "The level it needs and 1 more do not read"),
    ([part("requirement", "unread", need="dex")], "The DEX it needs does not read, so its stats are not kept.", "Blue Avenger: the DEX it needs does not read"),
    ([part("requirement", "unread", need="int")], "The INT it needs does not read, so its stats are not kept.", "Blue Avenger: the INT it needs does not read"),
    ([part("stats", "no_type", lines=4, read=4)], "“Type” does not read, so its stats are not kept.", "Blue Avenger: “Type” does not read"),
    ([LEVEL, JOBS, WORD, KNOCKBACK], "“Knockback Chance” and 2 more do not read, so none are kept.", "“Knockback Chance” and 2 more do not read"),
    ([SUM], "The numbers of “STR” do not add up, so none are kept.", "Blue Avenger: “STR” does not add up"),
    ([replace(SUM, facts={"box": 1, "line": 2})], "The numbers of line 2 of its stats do not add up, so none are kept.", "Line 2 of its stats does not add up"),
    ([SUM, replace(SUM, facts={**SUM.facts, "line": 3, "stat": "DEX"})], "“STR” and 1 more do not add up, so none are kept.", "2 lines of its stats do not add up"),  # one letter too long with the name
    ([SUM, KNOCKBACK, LEVEL], "3 of its lines do not read or add up, so none are kept.", "3 of its lines do not read or add up"),
    ([], UNREAD, OVERLAY[UNREAD]), ([WORD], UNREAD, OVERLAY[UNREAD]),  # an older host, and a word that the numbers do without
    ([replace(KNOCKBACK, facts={**KNOCKBACK.facts, "box": 2})], UNREAD, OVERLAY[UNREAD]),  # the worn item's, beside it
])
def test_the_part_that_does_not_read_is_named(game, unread, sentence, line):
    """With the second picture, and for 2 seconds after the box has closed (case 5)."""
    game.see(THREE)
    assert with_parts(game, THREE, NO_STATS, *unread) == ((AVENGER[0], "Stats not read"), None)
    assert with_parts(game, THREE, NO_STATS, *unread, seconds=0.1) == ((AVENGER[0], sentence), line)
    for seconds in (1.9, 0.2):
        assert game.see(THREE, seconds=seconds) == ((AVENGER[0], sentence), line)
    assert game.see(THREE) == (IDLE, None)
    assert game.checks == []


def test_every_sentence_has_room():
    longest = max(LABELS, key=len)
    codes = [tuple(("descriptions", "stat", code) for code in some) for some in ((), ("sum_differs",), ("sum_differs", "value_unread"))]
    for parts, its in product(((f"“{longest}”",), (f"“{longest}”",) * 9, ("Line 12 of its stats",), ("Line 12 of its stats",) * 9), codes):
        under_mouse = UnderMouse()
        given = Numbers("Heckler", 0, None, None, None, None)
        under_mouse.see(1.0, Seen(given, (frozenset(), None), STATS_UNREAD, True, None, False, parts, its), False)
        assert len(under_mouse.lines(1.0)[2]) <= 72 and len(under_mouse.line(1.0)) <= LETTERS
    assert all(len(one) <= 72 for page, _ in WORDS.values() for one in page)


def test_a_part_never_stands_under_another_item(game):
    game.see(THREE)
    with_parts(game, THREE, NO_STATS, KNOCKBACK)
    assert "“Knockback Chance”" in with_parts(game, THREE, NO_STATS, KNOCKBACK)[0][1]
    other = mouse(3, name="Bazlud", stats=None)
    rows = [*THREE[:3], row("Bazlud", 5, category="Equip"), *THREE[4:]]
    assert with_parts(game, rows, other, LEVEL) == (("Bazlud (+6)", "Stats not read"), None)
    assert with_parts(game, rows, other, LEVEL) == (("Bazlud (+6)", "The level it needs does not read, so its stats are not kept."), "Bazlud: the level it needs does not read")
    assert with_parts(game, rows, mouse(2), LEVEL)[0] == AVENGER  # it reads, whatever else is said


def test_what_is_said_follows_the_newest_picture(game):
    game.see(THREE)
    game.rest(THREE, NO_STATS)
    assert with_parts(game, THREE, NO_STATS, KNOCKBACK)[0][1].startswith("“Knockback Chance” does")
    assert with_parts(game, THREE, NO_STATS, JOBS)[0][1].startswith("The row of its jobs")
    assert with_parts(game, THREE, NO_STATS)[0][1] == UNREAD


def test_no_part_is_named_where_the_item_can_be_the_player_s_own(game):
    game.see(OTHERS)
    with_parts(game, OTHERS, mouse(1, stats=None), KNOCKBACK)
    assert with_parts(game, OTHERS, mouse(1, stats=None), KNOCKBACK) == ((AVENGER[0], "Stats not read"), None)


def test_a_pointer_on_the_name(game):
    """Case 6: a potion's too, whose name alone would say what it is. It goes with the box, and as soon as the name reads."""
    nameless = mouse(2, name=None, stats=None, at_edge=True)
    game.see(THREE)
    assert with_parts(game, THREE, nameless, ON_NAME) == (("Name not read",), None)
    said = ("Name not read", POINTER), "The pointer hides the name: move up or down"
    assert with_parts(game, THREE, nameless, ON_NAME, seconds=0.1) == said
    assert with_parts(game, THREE, mouse(2, name="Opal", stats=None)) == (("Opal (+6)", NO_CHECK), None)
    with_parts(game, THREE, nameless, ON_NAME)
    assert with_parts(game, THREE, nameless, ON_NAME, seconds=0.1) == said
    assert game.see(THREE) == (("Name not read",), None)


def test_a_name_that_does_not_read_for_another_reason_says_no_more(game):
    game.see(THREE)
    nameless = mouse(2, name=None, stats=None)
    for said in (part("name", "letters_unread"), replace(ON_NAME, facts={"box": 2})):
        with_parts(game, THREE, nameless, said)
        assert with_parts(game, THREE, nameless, said) == (("Name not read",), None)


def test_a_kept_piece_does_without_its_name(game):
    nameless = mouse(2, name=None)
    with_parts(game, THREE, nameless, ON_NAME)
    assert with_parts(game, THREE, nameless, ON_NAME) == (("Name not read", AVENGER[1], KEPT), KEPT_NOW)


def box(code, **facts):
    return Unread("descriptions", "box", code, facts, None)


BOXES = {"no_dot": (("Name not read", "LeafPeek does not find where its name begins, so it reads nothing of it."), "Its name was not found"),
         "covered": (("Name not read", POINTER), "The pointer hides the name: move up or down"),
         "normal_size": (("Name not read", "Item details do not read in a shared picture of the game at this size. They read from a window at least 1,440 pixels tall, with UI Size Ideal."), "Item details do not read at this picture size")}


@pytest.mark.parametrize("code", BOXES)
def test_a_box_of_which_nothing_reads(game, code):
    """It takes the place of the item before, comes with the second picture and goes with the box."""
    says(game.rest(THREE, mouse(2)), KEPT)
    assert with_parts(game, THREE, None, box(code)) == (IDLE, None)
    assert with_parts(game, THREE, None, box(code, box=1)) == BOXES[code]
    assert game.see(THREE) == (IDLE, None)
    with_parts(game, THREE, None, box(code))
    with_parts(game, THREE, None, box(code))
    says(game.see(THREE, mouse(2)), CHECKED)


def test_a_box_is_said_to_be_open_only_by_two_looks_in_a_row(game):
    """Where a browser sends parts, the pictures between two whole ones do not look for it. Nothing comes and goes then."""
    for _ in range(4):
        assert with_parts(game, THREE, None, box("no_dot", box=1)) == (IDLE, None)
        assert game.see(THREE) == (IDLE, None)
    with_parts(game, THREE, None, box("covered", box=1))
    assert with_parts(game, THREE, None, box("no_dot", box=1)) == (IDLE, None)  # another reason begins anew
    assert with_parts(game, THREE, None, box("no_dot", box=1)) == BOXES["no_dot"]


def test_what_is_said_of_a_box_goes_with_the_pictures_and_with_the_shop(game):
    def said():
        with_parts(game, THREE, None, box("covered"))
        assert with_parts(game, THREE, None, box("covered"), seconds=0.1) == BOXES["covered"]

    game.see(THREE)
    said()
    assert "mouse pointer" not in str(game.tell(replace(game.state(None), picture_time=game.now)))
    said()
    assert "mouse pointer" not in str(game.see(OTHERS, seller="Seller E", title="Other wares"))


@pytest.mark.parametrize("ends", [UnderMouse.forget, lambda one: one.pause(1.6), lambda one: one.miss(1.6, None, False, False)])
def test_a_box_s_sentence_ends_at_once(ends):
    under_mouse = UnderMouse()
    for _ in range(2):
        under_mouse.see_box("no_name")
    assert under_mouse.lines(1.5)[0] == "Name not read"
    ends(under_mouse)
    assert under_mouse.lines(1.6) == () and under_mouse.line(1.6) is None


def test_the_worn_item_s_box_says_nothing_of_the_hovered_one(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    for _ in range(3):
        assert "Name not read" not in with_parts(game, THREE, None, box("covered", box=2), seconds=0.1)[0]


def test_a_check_made_after_one_picture_with_a_covered_box_is_told(game):
    """The box moved under the hand for a moment, and then the mouse left the list."""
    game.see(THREE)
    says(game.rest(under(THREE, 2, 3), mouse(2)), COVERED)
    assert with_parts(game, under(THREE, 2, 3), None, box("covered", box=1)) == (IDLE, None)
    says(game.see(THREE), KEPT)
    assert len(game.checks) == 1


def test_a_check_made_after_a_box_that_stayed_covered_is_not_told(game):
    """It can have been another item's."""
    game.see(THREE)
    game.rest(under(THREE, 2, 3), mouse(2))
    for _ in range(2):
        with_parts(game, under(THREE, 2, 3), None, box("covered", box=1))
    assert game.see(THREE) == (IDLE, None)


def test_a_pointer_that_was_on_the_name_is_not_named_once_the_name_reads(game):
    under_mouse, rows = UnderMouse(), (frozenset({1}), "p")
    nameless = Numbers(None, 0, None, None, None, None)
    under_mouse.see(1.0, Seen(nameless, rows, NAME_COVERED, True, None, False), False)
    under_mouse.see(1.5, Seen(nameless, rows, None, False, None, False), False)  # one picture alone, of the same numbers
    assert "pointer" not in str(under_mouse.lines(1.5))


def test_a_search_that_gave_up_says_nothing(game):
    """Nobody knows whether a box is open."""
    for _ in range(3):
        assert with_parts(game, THREE, None, box("gave_up")) == (IDLE, None)


def test_what_other_readers_say_is_not_the_item_s(game):
    others = Unread("somebody.else", "box", "covered", {"box": 1}, None), Unread("player_shop", "row", "covered", {"row": 1}, None), replace(KNOCKBACK, reader="somebody.else")
    for _ in range(3):
        assert with_parts(game, THREE, None, *others) == (IDLE, None)
        assert with_parts(game, THREE, NO_STATS, *others)[0][-1] == "Stats not read"
        assert with_parts(game, THREE, NO_STATS, *others)[0][-1] == UNREAD
        game.see(THREE, seconds=9)


# What LeafPeek's own line on the overlay leaves to the plugin (leafpeek/host/now.py)

MANIFEST = next(one for one in find([Path(leafpeek.__file__).parent / "plugins"]) if one.name == "market_analyzer")


class Both(Told):
    """The real drawing on a real overlay, beside the line of the host about the same pictures: what each of them says of what does not read."""

    def __init__(self, pace=0.5):
        super().__init__(pace)
        self.now_said = Now({"descriptions": "descriptions", "player_shop": "player_shop"})
        self.screen, self.clock = screen_for([])

    def both(self, rows, hover, *unread, hidden=(), **given):
        """The plugin's line about the item under the mouse, and the host's line."""
        state = replace(self.picture(rows, hover, **given), picture_time=self.now, unread=unread)
        plugin = Plugin()
        plugin.draw(lambda _: list(self.analyzer.rows(state, {})))
        drawing = Drawing.of(plugin.drawing(state), MANIFEST.groups)
        parts = tuple(UnreadPart(one.reader, one.part, one.code, tuple(one.facts.items()), one.place) for one in unread)
        self.now_said.see(Looked({name: ReadArea(0, 0, 9, 9, "") for name in state.areas}, (1920, 1080), None, parts, self.now),
                          {"player_shop": Accepted(PlayerShop("Made-up wares", given.get("seller", "Seller D"), ()), self.now, True)})
        self.screen.view = {**self.screen.view, "now": self.now_said.entries({"market_analyzer": drawing.explains}), "plugins": [
            {"name": "market_analyzer", "title": "Market Analyzer", "on": True, "problem": "", "groups": [asdict(one) for one in MANIFEST.groups], **drawing.to_json()}]}
        self.screen._own.groups["market_analyzer"] = dict.fromkeys(hidden, False)
        self.screen.now(picture=(1920, 1080))
        self.now += self.pace
        line = self.screen._unread_now(self.screen.view)
        shown = ["".join(piece["text"] for piece in one["pieces"]) for one in read(self.screen.view["plugins"][0], dict.fromkeys(hidden, False))["panel"]]
        return [one for one in shown[1:] if not one.startswith("Seller D")], line

    def hold(self, *given, **more):
        for _ in range(5):
            said = self.both(*given, **more)
        return said


NAMELESS = mouse(2, name=None, stats=None)
FACTS = {"stat": {"line": 4, "stat": "Knockback Chance", "lines": 5, "read": 4}, "stats": {"lines": 4, "read": 4}, "requirement": {"need": "level"}}
OF_THE_PLUGIN = {  # what the Market Analyzer says of each part and code while an item of the shop is under the mouse. Of the others it says nothing, so the host does
    ("box", "covered"): "The pointer hides the name: move up or down", ("box", "no_dot"): "Its name was not found", ("box", "normal_size"): "Item details do not read at this picture size",
    ("name", "covered"): "The pointer hides the name: move up or down", ("stats", "no_type"): "Blue Avenger: “Type” does not read", ("stats", "no_last_line"): "Blue Avenger: not all lines of its stats read",
    ("requirement", "unread"): "Blue Avenger: the level it needs does not read", ("jobs", "unread"): "Blue Avenger: the row of its jobs does not read",
    **{("stat", code): "Blue Avenger: “Knockback Chance” does not read" for code in ("value_unread", "change_unread")},
    ("stat", "sum_differs"): "“Knockback Chance” does not add up",  # one letter too long with the name
    **{("stat", code): "Blue Avenger: line 4 of its stats does not read" for code in ("label_unread", "no_value")}}
CODES = [(kind, code) for kind, codes in REASONS.parts.items() for code in codes]


@pytest.mark.parametrize("kind, code", CODES)
def test_of_each_part_that_does_not_read_the_plugin_or_the_host_says_it(kind, code):
    """Never nobody, and never both."""
    facts = {name: fact for name, fact in FACTS.get(kind, {}).items() if name != "stat" or code not in ("label_unread", "no_value")}
    game, one = Both(), part(kind, code, **facts)
    game.see(THREE)
    plugins, hosts = game.hold(THREE, {"box": None, "name": NAMELESS}.get(kind, NO_STATS), one)
    (told,) = sentences("descriptions", [UnreadPart("descriptions", kind, code, tuple(one.facts.items()))])
    if (kind, code) in OF_THE_PLUGIN:
        assert (plugins, hosts) == ([OF_THE_PLUGIN[kind, code]], "")
        assert game.hold(THREE, {"box": None, "name": NAMELESS}.get(kind, NO_STATS), one, hidden=["checks"]) == ([], told.short)
    else:
        assert hosts == told.short and (hosts or code == "word_unread")  # the word after Type is no fault: it has no short form
        assert not [line for line in plugins if line != OVERLAY[UNREAD]]


@pytest.mark.parametrize("one", [KNOCKBACK, LEVEL, JOBS, LAST], ids=lambda one: one.part)
def test_of_a_piece_in_the_player_s_own_inventory_beside_a_shop_the_host_says_it(one):
    game = Both()
    game.see(OTHERS)
    plugins, hosts = game.hold(OTHERS, mouse(1, stats=None), one)
    assert plugins == [] and hosts


def test_while_the_plugin_says_something_else_of_the_item_the_host_says_what_does_not_read():
    """The row is what the player can do something about, and the line about it says nothing of the name."""
    game, unread = Both(), part("name", "letters_unread")
    game.see(OTHERS)
    assert game.hold(under(THREE, 2, 3), mouse(2, name=None), unread) == (["Move the mouse off the list to read the row"], "The item's name does not read")


def test_what_the_plugin_s_line_does_not_count_is_said_by_the_host():
    game = Both()
    game.see(THREE)
    assert game.hold(THREE, NO_STATS, LAST, LEVEL) == (["Blue Avenger: not all lines of its stats read"], "The level the item needs does not read")
    assert game.hold(THREE, NO_STATS, LEVEL, KNOCKBACK) == (["“Knockback Chance” and 1 more do not read"], "")


@pytest.mark.parametrize("pace", [0.25, 0.5])
def test_a_seller_that_no_longer_reads_is_said_by_the_host_until_the_plugin_says_it(pace):
    """For 2 seconds the plugin goes by the visit, which knows the seller, and says nothing of it. The host says it from the first second on, and then gives way."""
    game = Both(pace)
    for _ in range(4):
        assert game.both(THREE, None) == ([], "")
    said = [game.both(THREE, None, seller=None) for _ in range(int(4 / pace))]
    held, gone = int(1 / pace), next(n for n, (plugins, _) in enumerate(said) if plugins)
    assert held < gone and said[:held] == [([], "")] * held  # not said by anybody yet: it has to hold for a second
    assert said[held:gone] == [([], "The seller's name does not read")] * (gone - held)
    assert said[gone:] == [(["Seller's name not read, so nothing is recorded"], "")] * (len(said) - gone)
    assert game.both(THREE, None) == ([], "")


def test_the_seller_is_said_once():
    game = Both()
    assert game.hold(THREE, None, seller=None) == (["Seller's name not read, so nothing is recorded"], "")
    assert game.hold(THREE, None, seller=None, hidden=["checks"]) == (["Seller's name not read, so nothing is recorded"], "")


# A row that is checked already (the spec of 2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks;
# "criterion" and "section" are its own from here on)

ONE_SHOP = [avenger(), *OTHERS[:5]]
NO_CHECK = "This item needs no check."
LATER = {"same visit": 9.0, "a day later": DAY}


def leave(game, seconds=DAY):
    """The shop closes, and is opened again so much later."""
    game.show(None, GONE + 1)
    game.show(None, seconds)


@pytest.fixture(params=LATER)
def wait(request):
    """Between the hover that made the check and the next one."""
    def waits(game, *pages):
        if request.param == "a day later":
            leave(game)
        else:
            game.now += LATER[request.param]
        for rows, bar in pages:
            game.see(rows, bar=bar)
    return waits


def checked(game, rows, hover, **given):
    """A first hover that makes the check."""
    game.see(rows, **given)
    says(game.rest(rows, hover, **given), KEPT)
    game.see(rows, **given)
    return game


WHOLE = (True, True, 0)


@pytest.mark.parametrize("hidden", [(), (2, 3)])
@pytest.mark.parametrize("hover", [mouse(2), mouse(2, name=None), mouse(2, at_edge=True), pointed(2, 20)])
def test_a_hover_on_a_checked_row_says_so_with_the_first_picture(game, wait, hover, hidden):
    """Criteria 1, 2, 5 and 6: and it never becomes "kept"."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    item = AVENGER if hover["name"] else ("Name not read", AVENGER[1])
    for _ in range(4):
        says(game.see(under(THREE, *hidden), hover), CHECKED, item)
    assert len([c for c in game.checks if c.ended is None]) == 1


@pytest.mark.parametrize("hidden", [(), (2, 3)])
@pytest.mark.parametrize("one", [KNOCKBACK, LEVEL, JOBS, LAST, SUM], ids=lambda one: one.code)
@pytest.mark.parametrize("later", LATER)
@pytest.mark.parametrize("pace", [0.5, 1.3])
def test_a_part_that_does_not_read_over_a_checked_row_is_said_by_nobody(pace, later, one, hidden):
    """Criterion 3."""
    game = checked(Both(pace), THREE, mouse(2))
    leave(game) if later == "a day later" else None
    game.now += 9
    game.see(THREE)
    said = [game.both(under(THREE, *hidden), NO_STATS, one) for _ in range(5)]
    assert said == [([], "")] + [(["This row is checked already"], "")] * 4
    game.see(THREE, seconds=9)
    shown = [game.both(THREE, NO_STATS, one, hidden=["checks"]) for _ in range(5)][-1]
    assert shown[0] == [] and shown[1]  # who hides the group sees LeafPeek's own line


@pytest.mark.parametrize("hidden", [(), (2, 3)])
@pytest.mark.parametrize("later", LATER)
@pytest.mark.parametrize("pace", [0.5, 1.3])
def test_a_check_made_while_the_name_did_not_read_counts_too(pace, later, hidden):
    """Criteria 1 to 3: such a check does not know the (+N), so that speaks for no other piece."""
    def again():
        game = Both(pace)
        game.see(THREE)
        assert game.rest(THREE, mouse(2, name=None))[0][-1] == KEPT
        game.see(THREE)
        assert [c.improved for c in game.checks] == [None]
        leave(game) if later == "a day later" else None
        game.now += 9
        game.see(THREE)
        return game

    game = again()
    for _ in range(4):
        says(game.see(under(THREE, *hidden), mouse(2)), CHECKED)
    game = again()
    assert [game.both(under(THREE, *hidden), NO_STATS, KNOCKBACK) for _ in range(5)] == [([], "")] + [(["This row is checked already"], "")] * 4
    game = again()
    for _ in range(3):  # what the check does know still speaks
        assert CHECKED not in game.see(under(THREE, *hidden), mouse(2, slots=1))[0]


@pytest.mark.parametrize("pace", [0.25, 0.5, 1.3])
def test_after_another_item_with_the_same_unread_part_leafpeek_s_own_line_has_one_picture_at_most(pace):
    """Criterion 3: the host times a part without regard to the item."""
    rows = [*THREE[:3], row("Bazlud", 5, category="Equip"), *THREE[4:]]
    game = checked(Both(pace), rows, mouse(2))
    game.now += 9
    game.see(rows)
    for _ in range(6):
        before = game.both(rows, mouse(3, name="Bazlud", stats=None), KNOCKBACK)
    assert before == (["Bazlud: “Knockback Chance” does not read"], "")
    first, *others = [game.both(rows, NO_STATS, KNOCKBACK) for _ in range(5)]
    assert first[0] == [] and others == [(["This row is checked already"], "")] * 4


def test_with_the_bar_hidden_it_is_said_where_the_page_is_certain_enough(game, wait):
    """Criterion 4."""
    checked(game, ONE_SHOP, pointed(0, 10))
    wait(game, (ONE_SHOP, WHOLE))
    says(game.see(beside(ONE_SHOP, 0), right_end(0), bar=HIDDEN), CHECKED)
    game.see(ONE_SHOP, seconds=9)
    says(game.see([None] * 6, mouse(0), bar=HIDDEN), CHECKED)


@pytest.mark.parametrize("pages, said", [
    ([(ONE_SHOP, TOP)], False), ([(ONE_SHOP, TOP), ([opal(701), opal(702)], END)], False),  # the last page is seen, but not how many there are
    ([(ONE_SHOP, TOP), ([opal(n) for n in range(601, 607)], MIDDLE), ([opal(701), opal(702)], END), (ONE_SHOP, TOP)], True),
    ([(ONE_SHOP, TOP), ([avenger(9), *(opal(n) for n in range(601, 606))], MIDDLE), ([opal(701), opal(702)], END), (ONE_SHOP, TOP)], False)])
def test_with_all_rows_and_the_bar_covered_another_page_can_have_the_item(game, pages, said):
    """Criterion 4."""
    checked(game, ONE_SHOP, pointed(0, 10), bar=TOP)
    for rows, bar in pages:
        game.see(rows, bar=bar)
    game.see(ONE_SHOP, bar=TOP, seconds=9)
    lines, line = game.rest([None] * 6, mouse(0), bar=HIDDEN)
    assert (lines[-1] == CHECKED) is said and (line == OVERLAY[CHECKED]) is said


NOTHING = [None] * 6
BAR_CHANGES = {"it goes": "BHHHH", "it comes": "HBBBB", "it comes and goes": "BHBHHB", "it goes and comes": "HBHBBH"}


@pytest.mark.parametrize("bars", BAR_CHANGES.values(), ids=BAR_CHANGES)
@pytest.mark.parametrize("pages", [1, 3])
@pytest.mark.parametrize("pace", [0.5, 1.3])
def test_a_bar_that_goes_or_comes_during_the_hover_takes_nothing_back(pace, pages, bars):
    """Criterion 4: the rows are all covered, every slot was seen, and one row alone has the name."""
    for hover, unread in ((mouse(0), ()), (mouse(0, stats=None), (KNOCKBACK,))):
        game, bar = Both(pace), WHOLE if pages == 1 else TOP
        checked(game, ONE_SHOP, pointed(0, 10), bar=bar)
        for rows, at in [] if pages == 1 else [([opal(n) for n in range(601, 607)], MIDDLE), ([opal(701), opal(702)], END)]:
            game.see(rows, bar=at)
        game.see(ONE_SHOP, bar=bar, seconds=9)
        first, *others = [game.both(NOTHING, hover, *unread, bar=bar if one == "B" else HIDDEN) for one in bars]
        assert others == [(["This row is checked already"], "")] * len(others)
        assert first == (([], "") if unread else others[0])


def test_a_bar_that_changes_while_another_page_can_have_the_item(game):
    """Criterion 4: said only where the page is known, and again once it is known to be the one before."""
    checked(game, ONE_SHOP, pointed(0, 10), bar=TOP)
    game.see(ONE_SHOP, bar=TOP, seconds=9)
    for bar in (TOP, HIDDEN, HIDDEN, TOP, TOP, HIDDEN, TOP):
        lines, line = game.see(NOTHING, mouse(0), bar=bar)
        assert (lines[-1] == CHECKED) is (line == OVERLAY[CHECKED]) is (bar == TOP)


def test_at_the_edge_two_pieces_of_the_name_leave_it_open(game):
    """Criterion 5."""
    rows = [avenger(), avenger(900_000), *OTHERS[:4]]
    checked(game, rows, pointed(0, 10))
    game.now += 9
    says(game.rest(rows, mouse(0, at_edge=True)), EDGE)


def test_a_pointer_on_the_name_of_a_checked_piece_asks_for_nothing(wait):
    """Criterion 6."""
    game = checked(Both(), THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    for hover in (pointed(2, 10, name=None, stats=None), pointed(2, 10, name=None)):
        assert [game.both(THREE, hover, ON_NAME) for _ in range(4)][1:] == [(["This row is checked already"], "")] * 3
        game.see(THREE, seconds=9)


def test_the_mouse_moves_within_a_checked_row(game, wait):
    """Criterion 7."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    for into in (4, 8, 30, 12, 20):
        says(game.see(THREE, mouse(2, into)), CHECKED)


def test_the_mouse_moves_within_a_checked_row_that_is_covered(game, wait):
    """Criterion 7."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    for into in (4, 8, 30, 12, 20):
        says(game.see(under(THREE, 2, 3), mouse(2, into)), CHECKED)
    game.see(THREE, seconds=9)
    silent(game.see(under(THREE, 2, 3), mouse(2, 4, stats=None)), (AVENGER[0], "Stats not read"))  # one picture without the stats is not enough
    for into in (8, 30, 12, 20):
        says(game.see(under(THREE, 2, 3), mouse(2, into, stats=None)), CHECKED, AVENGER[:1])


@pytest.mark.parametrize("hidden", [(), (2, 3)])
@pytest.mark.parametrize("other", [{"stats": CLEAN, "slots": 10}, {"slots": 1}, {"improved": 5}, {"stats": CLEAN, "slots": 10, "name": None}, {"gender": "Male"}])
def test_other_numbers_than_the_check_s_are_never_called_checked(game, wait, other, hidden):
    """Criterion 8."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    other = dict(other)
    more = {key: other.pop(key) for key in ("improved", "gender") if key in other}
    made = False
    for _ in range(4):
        said = " ".join(game.see(under(THREE, *hidden), {**mouse(2, **other), **more})[0])
        assert CHECKED not in said and EARLIER not in said
        made = made or KEPT in said
    assert made is not (bool(hidden) or "gender" in more)  # no Blue Avenger is for men only


# What a hover read of another piece counts until the hover ends (review round 2)

OTHER = mouse(2, stats=CLEAN, slots=10)
FAILS = {"a stat": (NO_STATS, KNOCKBACK), "the name": (NAMELESS, ON_NAME), "all but the slots": ({**NO_STATS, "enhancements": 0}, KNOCKBACK)}


def nameless_check(game, rows):
    """The check was made while the name did not read."""
    game.see(rows)
    assert game.rest(rows, mouse(2, name=None))[0][-1] == KEPT
    game.see(rows)
    return game


@pytest.mark.parametrize("hover, unread", FAILS.values(), ids=FAILS)
@pytest.mark.parametrize("named", [True, False])
@pytest.mark.parametrize("pace", [0.5, 1.3])
def test_numbers_of_another_piece_count_while_the_hover_lasts(pace, named, wait, hover, unread):
    """The row is covered. Then its stats do not read any more, and LeafPeek's own line says so."""
    game = checked(Both(pace), THREE, mouse(2)) if named else nameless_check(Both(pace), THREE)
    wait(game, (THREE, WHOLE))
    covered = under(THREE, 2, 3)
    assert [game.both(covered, OTHER) for _ in range(2)] == [([], ""), ([OVERLAY[COVERED]], "")]  # the check is not of this piece
    said = [game.both(covered, hover, unread) for _ in range(5)]
    assert not any(OVERLAY[CHECKED] in lines for lines, _ in said)
    assert [bool(lines or line) for lines, line in said[-3:]] == [True] * 3  # it waits a second
    with_parts(game, covered, None, box("covered", box=1))  # the box was under the hand for two pictures
    with_parts(game, covered, None, box("covered", box=1))
    assert not any(OVERLAY[CHECKED] in game.both(covered, hover, unread)[0] for _ in range(3))
    assert not any(OVERLAY[CHECKED] in game.both(covered, mouse(2, 14, stats=None), KNOCKBACK)[0] for _ in range(3))  # it moves within the row
    assert len(game.checks) == 1


@pytest.mark.parametrize("named", [True, False])
def test_so_do_they_where_the_row_reads_in_one_picture_only(game, wait, named):
    checked(game, THREE, mouse(2)) if named else nameless_check(game, THREE)
    wait(game, (THREE, WHOLE))
    game.see(THREE, OTHER)
    for _ in range(4):
        assert CHECKED not in game.see(THREE, mouse(2, stats=None))[0]
    says(game.rest(THREE, OTHER), KEPT, CLEANED)  # the check is this hover's own now
    for _ in range(3):
        assert game.see(THREE, mouse(2, stats=None))[0][-1] == KEPT


def test_a_misread_picture_silences_the_sentence_for_that_hover_only(game, wait):
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    covered = under(THREE, 2, 3)
    for between in ("another item", "another row", "nothing"):
        assert CHECKED not in game.see(covered, mouse(2, slots=1))[0]
        for hover in (mouse(2), mouse(2), mouse(2, 14), mouse(2, stats=None)):
            assert CHECKED not in game.see(covered, hover)[0]
        if between == "nothing":
            game.see(covered, seconds=2.1)
        else:
            game.see(covered, pointed(0, 10, name="Opal", stats=None) if between == "another item" else pointed(3, 10, name=None, stats=None))
        says(game.see(covered, mouse(2)), CHECKED)
        game.see(THREE, seconds=9)


def test_a_misread_picture_does_not_stop_kept(game, wait):
    """Two pictures that agree with the check, with the row read, are a hover that would have made it."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    game.see(THREE, mouse(2, slots=1))
    says(game.rest(THREE, mouse(2)), KEPT)
    assert game.see(THREE, mouse(2, stats=None))[0][-1] == KEPT
    assert len([c for c in game.checks if c.ended is None]) == 1


def test_a_check_confirmed_as_the_mouse_leaves_is_kept_and_not_checked_before(game, wait):
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    game.see(under(THREE, 2, 3), mouse(2, slots=1))
    game.rest(under(THREE, 2, 3), mouse(2))
    says(game.see(THREE, seconds=0.1), KEPT)
    game.see(THREE, mouse(2, stats=None))
    assert game.see(THREE, mouse(2, stats=None))[0][-1] == KEPT
    assert len(game.checks) == 1


@pytest.mark.parametrize("before", [True, False])
def test_a_check_made_once_the_row_reads_and_the_stats_do_not_is_kept(game, before):
    """The hover waited for its row. `before`: whether the row had the check of another piece."""
    if before:
        checked(game, THREE, mouse(2)).now += 9
    game.see(THREE)
    game.rest(under(THREE, 2, 3), OTHER)
    game.see(THREE, mouse(2, stats=None))
    for _ in range(3):
        assert game.see(THREE, mouse(2, stats=None))[0][-1] == KEPT
    assert [c.slots for c in game.holding] == [10]
    game.see(THREE, pointed(0, 10, name="Opal", stats=None))
    says(game.see(THREE, OTHER), CHECKED, CLEANED)


def test_so_is_one_that_is_confirmed_then_after_a_misread_picture(game):
    checked(game, THREE, mouse(2)).now += 9
    game.see(THREE)
    game.see(under(THREE, 2, 3), mouse(2, slots=1))
    game.rest(under(THREE, 2, 3), mouse(2))
    game.see(THREE, mouse(2, stats=None))
    assert game.see(THREE, mouse(2, stats=None))[0][-1] == KEPT
    assert len(game.checks) == 1


def test_what_spoke_against_one_check_says_nothing_of_another():
    under_mouse, numbers = UnderMouse(), Numbers("Blue Avenger", 6, None, None, CLEAN, 10)
    one = Check("Blue Avenger", None, 1_200_000, 1, SCROLLED, 0, 6, None, None, 1.0)
    under_mouse.speaks_against(numbers, ("top", 2), one)
    assert under_mouse.spoke_against(replace(one, sold=True)) and not under_mouse.spoke_against(replace(one, read=2.0))


def test_nor_is_it_kept_to_a_hover_that_came_after(game):
    """The mouse is on another item when the row reads and the check is made."""
    game.see(THREE)
    game.rest(under(THREE, 2, 3), OTHER)
    game.see(THREE, pointed(0, 10, name="Opal", stats=None))
    says(game.see(THREE, OTHER), CHECKED, CLEANED)


@pytest.mark.parametrize("between", ["another item over the same row", "nameless, between two rows", "between two other rows"])
def test_what_spoke_against_a_check_goes_with_the_item_and_the_row(game, between):
    rows = [*OTHERS[:2], avenger(), avenger(900_000), avenger(800_000), OTHERS[2]]
    if between == "nameless, between two rows":
        rows[3:5] = row("Bazlud", 5, category="Equip"), OTHERS[3]
    hover = {"another item over the same row": mouse(2, name="Opal", stats=None), "between two other rows": mouse(3, 34),
             "nameless, between two rows": mouse(2, 34, **{**BAZLUD, "name": None})}[between]
    checked(game, rows, pointed(2, 10))
    game.see(rows, seconds=9)
    named = {"name": None} if between == "nameless, between two rows" else {}
    game.see(under(rows, 2), pointed(2, 10, slots=1, **named))
    assert CHECKED not in game.see(under(rows, 2), pointed(2, 10, **named))[0]
    game.see(rows, hover)
    assert game.see(rows, pointed(2, 10, **named))[0][-1] == CHECKED


def test_a_misread_picture_counts_too_in_a_shop_opened_again_within_a_minute(game):
    on_page_2(game)
    leave(game, 5)
    game.see(OTHERS, bar=TOP)
    for hover in (pointed(2, 10, slots=1), pointed(2, 10)):
        assert CHECKED not in game.see(UNREAD_2, hover, bar=END)[0]


def test_a_window_over_the_list_does_not_speak_against_a_check(game):
    checked(game, THREE, mouse(2)).now += 9
    game.see(THREE)
    game.see(under(THREE, 0), pointed(2, 10, name=None, stats=WRONG))
    game.see(THREE, pointed(2, 10, name=None, stats=None))
    assert game.see(THREE, pointed(2, 10, name=None, stats=None))[0][-1] == CHECKED


def test_numbers_that_fit_no_such_piece_count_too_where_the_name_does_not_read(game, wait):
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    for hover in (pointed(2, 10, name=None, stats=WRONG), *[pointed(2, 10, name=None, stats=None)] * 3):
        assert CHECKED not in game.see(under(THREE, 2, 3), hover)[0]


@pytest.mark.parametrize("old", [pointed(0, 10, stats=CLEAN, slots=10), pointed(0, 10, name=None, stats=WRONG)])
@pytest.mark.parametrize("hides", [True, False])
def test_an_old_description_does_not_speak_against_the_new_page_s_check(game, old, hides):
    """The page turned under it. `hides`: while the bar was hidden."""
    first, second = [avenger(), *OTHERS[:5]], [avenger(900_000), *(opal(n) for n in range(601, 606))]
    checked(game, second, pointed(0, 10), bar=END)
    game.see(first, bar=TOP, seconds=9)
    game.see(under(first, 0), old, bar=TOP)
    if hides:
        game.see(NOTHING, old, bar=HIDDEN)
    game.rest(NOTHING, old, bar=END)
    game.see(second, bar=END, seconds=0.1)
    says(game.see(second, pointed(0, 10), bar=END), CHECKED)


def test_numbers_against_an_earlier_visit_s_check_count_once_the_row_reads(game):
    on_page_2(game)
    leave(game)
    game.see(OTHERS, bar=TOP)
    for hover in (pointed(2, 10, slots=1), pointed(2, 10)):  # one picture was misread, or the other
        assert EARLIER not in game.see(UNREAD_2, hover, bar=END)[0]
    for _ in range(4):
        said = game.see(PAGE_2, pointed(2, 10, stats=None), bar=END)[0]
        assert CHECKED not in said and EARLIER not in said
    game.see(PAGE_2, bar=END, seconds=2.1)
    says(game.see(PAGE_2, pointed(2, 10), bar=END), CHECKED)


NEXT = {"alike": avenger(), "another price": avenger(900_000), "never read": None}


@pytest.mark.parametrize("hand", [False, True])
@pytest.mark.parametrize("read", ["all", "covered", "covered from the first picture on"])
@pytest.mark.parametrize("stats", [SCROLLED, None])
@pytest.mark.parametrize("side", [-1, 1])
@pytest.mark.parametrize("other", NEXT)
def test_at_every_height_it_is_never_said_of_the_piece_beside(other, side, stats, read, hand):
    """Criterion 9: that piece has the very same numbers, and no check. `maker` puts the box lower, so that both places of the mouse are tried."""
    rows = [opal(501), opal(502), avenger(), opal(503), opal(504), opal(505)]
    rows[2 + side] = NEXT[other]
    said = 0

    def see(rows, hover=None):
        """What is told, without drawing it, which takes ten times as long."""
        list(game.analyzer.rows(replace(game.picture(rows, hover), picture_time=game.now), {}))
        game.now += 0.5
        return game.analyzer._under_lines or ("",), game.analyzer._under.line(game.now)

    for later, maker, into, on in product(LATER, (False,) if hand else (False, True), range(0, 36, 5 if hand else 1), (0, side)):  # the hand gives the place itself
        game = Told(0.5)
        for hover in (None, pointed(2, 10), pointed(2, 10)):
            see(rows, hover)
        assert len(game.checks) == 1
        leave(game) if later == "a day later" else None
        game.now += 9
        hidden = under(rows, *range(2 + min(0, side), 6))
        see(hidden if read == "covered from the first picture on" else rows)
        for _ in range(3):
            lines, line = see(rows if read == "all" else hidden, (pointed if hand else mouse)(2 + on, into, maker=maker, stats=stats))
            speaks = lines[-1] in (CHECKED, EARLIER) or line in (OVERLAY[CHECKED], OVERLAY[EARLIER])
            assert not (speaks and on), (later, maker, into, lines)
            said += speaks
    assert said or (stats is None and read == "covered from the first picture on")


def test_an_old_description_over_a_turned_page_is_not_called_checked(game):
    """Criterion 10: the same row of the other page has such a piece too, which is checked."""
    first, second = [*OTHERS[:2], avenger(), *OTHERS[2:5]], [opal(601), opal(602), avenger(900_000), opal(603)]
    checked(game, first, pointed(2, 10), bar=TOP)
    game.see(second, bar=END)
    game.rest(second, pointed(2, 10), bar=END)
    game.see(second, bar=END, seconds=9)
    game.see(first, bar=TOP)
    says(game.see(first, pointed(2, 10), bar=TOP), CHECKED)
    for _ in range(3):
        silent(game.see(second, pointed(2, 10), bar=END))


@pytest.mark.parametrize("between", ["the new page's rows", "nothing"])
def test_nor_when_the_bar_was_hidden_while_the_page_turned(game, between):
    """Criterion 10: the bar comes back with another page than the one before."""
    first, second = [avenger(), *OTHERS[:5]], [avenger(900_000), *(opal(n) for n in range(601, 606))]
    checked(game, second, pointed(0, 10), bar=END)
    checked(game, first, pointed(0, 10), bar=TOP)
    game.now += 9
    game.see(first, bar=TOP)
    says(game.see(first, pointed(0, 10), bar=TOP), CHECKED)
    for _ in range(2):
        silent(game.see(second if between != "nothing" else NOTHING, pointed(0, 10), bar=HIDDEN))
    told = game.see(second if between != "nothing" else NOTHING, pointed(0, 10), bar=HIDDEN)
    says(told, CHANGED) if between != "nothing" else silent(told)
    for _ in range(3):
        silent(game.see(second, pointed(0, 10), bar=END))
    for _ in range(3):  # it is still the same old description
        assert game.see(NOTHING, pointed(0, 10), bar=HIDDEN)[1] is None
    game.see(second, bar=END)
    says(game.see(second, pointed(0, 10), bar=END), CHECKED)  # and this is a new one


def test_an_earlier_visit_is_named_again_once_the_bar_reads_again(game):
    on_page_2(game)
    leave(game)
    game.see(OTHERS, bar=TOP)
    for bar in (END, HIDDEN, END, END):
        lines, line = game.see([None] * 4 if bar == HIDDEN else UNREAD_2, pointed(2, 10), bar=bar)
        assert (lines[-1] == EARLIER) is (line == OVERLAY[EARLIER]) is (bar == END)


def test_kept_does_not_become_checked_while_the_hover_lasts(game):
    """Criterion 11: the slot counts, and not the numbers or the rows in question."""
    rows = [*THREE[:3], avenger(900_000), *THREE[4:]]
    game.see(rows)
    says(game.rest(rows, mouse(2, 10)), KEPT)
    for into in (14, 6, 18, 6, 10):
        assert CHECKED not in " ".join(game.see(rows, mouse(2, into))[0])
    says(game.see(rows, mouse(2, 10)), KEPT)
    for stats in (None, SCROLLED, None, None, SCROLLED):
        lines, line = game.see(rows, mouse(2, 10, stats=stats))
        assert lines == ((*AVENGER, KEPT) if stats else (AVENGER[0], KEPT)) and line is None
    says(game.see(rows, mouse(2, 12)), KEPT)
    with_parts(game, rows, None, box("covered", box=1))  # the box was under the hand for one picture
    says(game.see(rows, mouse(2, 12)), KEPT)


@pytest.mark.parametrize("between", ["another item", "another row", "nothing"])
def test_a_new_hover_on_the_piece_says_checked(game, between):
    """Criterion 11: the hover that made the check ends with another item or row, or 2 seconds after its box has closed."""
    rows = [*THREE[:3], avenger(900_000), *THREE[4:]]
    game.see(rows)
    says(game.rest(rows, pointed(2, 10)), KEPT)
    if between == "nothing":
        game.see(rows)
        game.now += 2.1
    else:
        game.see(rows, pointed(0, 10, name="Opal", stats=None) if between == "another item" else pointed(3, 10))
    says(game.see(rows, pointed(2, 10)), CHECKED)


@pytest.mark.parametrize("pace", [0.5, 1.3])
def test_while_kept_is_said_leafpeek_does_not_say_that_a_part_does_not_read(pace):
    """Section 1 and criterion 11: only then has the overlay a line for it, which then stays while the hover lasts."""
    game = Both(pace)
    game.see(THREE)
    assert game.hold(THREE, mouse(2)) == ([], "")
    for into in (10, 10, 14):  # a stat reads in some pictures only, and the mouse moves
        for _ in range(3):
            assert game.both(THREE, mouse(2, into, stats=None), KNOCKBACK) == ([KEPT_NOW], "")
            assert game.both(THREE, mouse(2, into)) == ([KEPT_NOW], "")
    with_parts(game, THREE, None, box("covered", box=1))  # the box was under the hand for one picture
    assert game.both(THREE, mouse(2, 14)) == ([KEPT_NOW], "")
    game.both(THREE, None)
    game.now += 2
    assert game.both(THREE, mouse(2)) == (["This row is checked already"], "")


def test_the_overlay_s_kept_goes_with_its_item_and_its_check():
    for end in ("another item", "another piece", "the box closes"):
        game = Both()
        game.see(THREE)
        game.hold(THREE, mouse(2))
        assert game.both(THREE, NO_STATS, KNOCKBACK) == ([KEPT_NOW], "")
        if end == "another item":
            assert game.both(THREE, mouse(0, name="Opal", stats=None)) == ([], "")
        elif end == "another piece":
            changed = [*THREE[:2], avenger(900_000), *THREE[3:]]
            assert KEPT_NOW not in game.both(changed, mouse(2))[0]
        else:
            assert game.both(THREE, None) == ([KEPT_NOW], "")
            game.now += 2.1
            assert game.both(THREE, None) == ([], "")


@pytest.mark.parametrize("comes", [True, False])
def test_nor_does_it_go_on_to_another_piece_after_a_box_of_which_nothing_read(comes):
    """`comes`: whether a picture shows the box closed, or none comes for a moment."""
    game = Both()
    rows = [*THREE[:3], row("Bazlud", 5, category="Equip"), *THREE[4:]]
    game.see(rows)
    game.hold(rows, mouse(2))
    assert game.both(rows, NO_STATS, KNOCKBACK) == ([KEPT_NOW], "")
    with_parts(game, rows, None, box("covered", box=1))
    game.see(rows) if comes else game.tell(replace(game.picture(rows), picture_time=None))
    assert game.hold(rows, mouse(3, **BAZLUD)) == ([], "")
    says(game.see(rows, mouse(3, **BAZLUD)), KEPT, BAZLUD_READ)


def test_a_new_check_in_the_same_row_begins_without_the_overlay_s_kept():
    game = Both()
    game.see(THREE)
    game.hold(THREE, mouse(2))
    assert game.both(THREE, NO_STATS, KNOCKBACK) == ([KEPT_NOW], "")
    assert game.hold(THREE, mouse(2, stats=CLEAN, slots=10)) == ([], "")
    assert game.see(THREE, mouse(2, stats=CLEAN, slots=10))[0][-1] == KEPT


@pytest.mark.parametrize("kind, code", [(kind, code) for kind, code in CODES if kind != "box"])
def test_the_overlay_says_kept_only_for_a_part_that_leafpeek_has_a_short_line_for(kind, code):
    facts = {name: fact for name, fact in FACTS.get(kind, {}).items() if name != "stat" or code not in ("label_unread", "no_value")}
    game, one = Both(), part(kind, code, **facts)
    game.see(THREE)
    game.hold(THREE, mouse(2))
    (told,) = sentences("descriptions", [UnreadPart("descriptions", kind, code, tuple(one.facts.items()))])
    assert game.hold(THREE, mouse(2), one) == ([KEPT_NOW] if told.short else [], "")


def test_without_a_database_the_overlay_says_too_until_when_it_is_kept(tmp_path):
    (tmp_path / "folder").mkdir()
    game = Both()
    game.analyzer.open(Store.opened(tmp_path / "folder")[0])
    game.see(THREE)
    game.hold(THREE, mouse(2))
    (line,), host = game.both(THREE, NO_STATS, KNOCKBACK)
    page = game.see(THREE, NO_STATS)[0][-1]
    game.analyzer.store.close()
    assert (line, host, page) == ("Kept until the Market Analyzer stops", "", "Kept for this row until the Market Analyzer stops.") and len(line) <= LETTERS


def test_checked_goes_with_another_item_with_its_check_and_after_two_seconds(game, wait):
    """Criterion 12."""
    checked(game, THREE, mouse(2))
    wait(game, (THREE, WHOLE))
    says(game.see(THREE, mouse(2)), CHECKED)
    assert game.see(THREE, mouse(3, **BAZLUD)) == (BAZLUD_READ, None)
    says(game.see(THREE, mouse(2)), CHECKED)
    for seconds in (1.9, 0.2):
        says(game.see(THREE, seconds=seconds), CHECKED)
    assert game.see(THREE) == (IDLE, None)
    says(game.see(THREE, mouse(2)), CHECKED)
    silent(game.see([*THREE[:2], avenger(900_000), *THREE[3:]], mouse(2)))  # another piece


def test_checked_goes_when_the_row_beside_it_becomes_an_alike_one(game):
    """The mouse can be on either, and the box says the same as before."""
    checked(game, THREE, pointed(2, 10))
    game.now += 9
    says(game.see(THREE, mouse(2, 34)), CHECKED)
    for _ in range(2):
        assert CHECKED not in game.see([*THREE[:3], avenger(), *THREE[4:]], mouse(2, 34))[0]


def test_checked_goes_once_another_window_can_lie_over_the_row(game):
    """The mouse moved, so two pictures speak, and a row well above does not read any more."""
    checked(game, THREE, mouse(2, 10))
    game.now += 9
    says(game.see(THREE, mouse(2, 10)), CHECKED)
    silent(game.see(under(THREE, 0), mouse(2, 14)))


def test_kept_stays_when_the_mouse_leaves_after_it_moved_over_the_covered_row(game):
    says(game.rest(THREE, mouse(2)), KEPT)
    says(game.rest(under(THREE, 2, 3), mouse(2, 14)), KEPT)
    says(game.see(THREE), KEPT)
    says(game.see(THREE, mouse(2, 14)), KEPT)


def test_the_words_of_a_checked_row_have_room_and_no_name():
    """Criterion 15."""
    assert all(len(line) <= LETTERS and "Blue" not in line for line in (OVERLAY[CHECKED], OVERLAY[EARLIER], KEPT_NOW))


# A row that has not read in this visit (section 2a)

PAGE_2 = [opal(601), opal(602), avenger(), opal(603)]
UNREAD_2 = under(PAGE_2, 2, 3)


def on_page_2(game, first=OTHERS, rows=PAGE_2):
    """The piece of the last page is checked."""
    game.see(first, bar=TOP)
    return checked(game, rows, pointed(2, 10), bar=END)


@pytest.mark.parametrize("hover", [mouse(2, 30), pointed(2, 10), pointed(2, 30)])
def test_a_row_covered_since_the_first_picture_says_that_an_earlier_visit_checked_it(game, hover):
    """Criteria 16 and 18."""
    on_page_2(game)
    for day in range(2):  # the second time, the visit in between only looked
        leave(game)
        game.see(OTHERS, bar=TOP)
        for _ in range(4):
            says(game.see(UNREAD_2, hover, bar=END), EARLIER)
        assert [c for c in game.checks if c.ended is None] == []
        says(game.see(PAGE_2, bar=END), CHECKED)
        says(game.see(PAGE_2, hover, bar=END), CHECKED)
        assert len(game.checks) == 1 and game.analyzer.visits.open.checks.own == []


def test_it_becomes_checked_also_after_one_picture_and_goes_where_another_price_reads(game):
    """Criterion 18."""
    for price, said in ((1_200_000, CHECKED), (900_000, None)):
        play = Told(game.pace)
        on_page_2(play)
        leave(play)
        play.see(OTHERS, bar=TOP)
        says(play.see(UNREAD_2, pointed(2, 10), bar=END), EARLIER)
        now = [*PAGE_2[:2], avenger(price), PAGE_2[3]]
        told = play.see(now, bar=END, seconds=0.1)
        says(told, said) if said else silent(told)
    says(play.rest(now, pointed(2, 10), bar=END), KEPT)
    assert [c.price for c in play.checks if c.ended is None] == [900_000]


def test_a_piece_that_moved_up_with_its_page_was_checked_too(game):
    """Criterion 16."""
    on_page_2(game, rows=[opal(601), opal(602), avenger(), opal(603), opal(604), opal(605)])
    leave(game)
    game.see([*OTHERS[1:], opal(601)], bar=TOP)
    says(game.see([opal(602), None, opal(603), opal(604), opal(605)], pointed(1, 10), bar=END), EARLIER)


NOT_EARLIER = {
    "other numbers": (PAGE_2, pointed(2, 10, slots=1), {}), "its stats do not read": (PAGE_2, pointed(2, 10, stats=None), {}),
    "its name does not read": (PAGE_2, pointed(2, 10, name=None), {}), "two rows in question": (PAGE_2, mouse(2, 34), {}),
    "the page is not known": (PAGE_2, pointed(2, 10), {"bar": HIDDEN}), "another price since": ([*PAGE_2[:2], avenger(900_000), PAGE_2[3]], pointed(2, 10), {}),
    "sold since": ([*PAGE_2[:2], avenger(sold=True), PAGE_2[3]], pointed(2, 10), {}), "taken out since": ([*PAGE_2[:2], PAGE_2[3]], pointed(2, 10), {}),
    "another title": (PAGE_2, pointed(2, 10), {"title": "Other wares"}),
}


@pytest.mark.parametrize("why", NOT_EARLIER)
def test_an_earlier_visit_is_not_named_where_anything_speaks_against_it(game, why):
    """Criterion 17: `between` is what a visit in between saw."""
    between, hover, given = NOT_EARLIER[why]
    on_page_2(game)
    leave(game)
    game.see(OTHERS, bar=TOP)
    game.see(between, bar=END)
    leave(game)
    game.see(OTHERS, bar=TOP, **{k: v for k, v in given.items() if k == "title"})
    for _ in range(3):
        lines, line = game.see(UNREAD_2, hover, **{"bar": END, **given})
        assert EARLIER not in lines and CHECKED not in lines and line not in (OVERLAY[EARLIER], OVERLAY[CHECKED])


def test_another_item_with_the_very_same_numbers_was_not_checked(game):
    """Criterion 17: two items whose clean pieces are alike."""
    numbers = {"stats": (("Weapon Def.", 6, 0),), "slots": 5}
    rows = [opal(601), row(ALIKE_ITEMS[0], 5, category="Equip")]
    game.see(OTHERS, bar=TOP)
    game.rest(rows, pointed(1, 10, name=ALIKE_ITEMS[0], **numbers), bar=END)
    leave(game)
    game.see(OTHERS, bar=TOP)
    for name, line in zip(ALIKE_ITEMS, (OVERLAY[EARLIER], None)):
        assert game.see(under(rows, 1), pointed(1, 10, name=name, **numbers), bar=END)[1] == line


def test_a_shop_opened_again_within_a_minute_still_has_its_check(game):
    """Section 2a: it is the same visit, which knows the row and its check, though the row has not read since."""
    on_page_2(game)
    leave(game, 5)
    game.see(OTHERS, bar=TOP)
    says(game.see(UNREAD_2, pointed(2, 10), bar=END), CHECKED)
    silent(game.see(UNREAD_2, pointed(2, 10, slots=1), bar=END), (AVENGER[0], AVENGER[1].replace("0 enhancements", "1 enhancement")))
    assert len(game.checks) == 1


def test_an_earlier_visit_s_check_over_a_part_that_failed_before_leaves_nothing_to_leafpeek():
    game = Both()
    on_page_2(game)
    leave(game)
    game.see(OTHERS, bar=TOP)
    assert [game.both(UNREAD_2, pointed(2, 10), WORD, bar=END) for _ in range(4)] == [(["Checked on an earlier visit"], "")] * 4


# What is told changes nothing (criterion 14)

def random_hovers(monkeypatch, seed, told):
    """The database after the same made-up pictures, with what is told or without it, and which reasons came."""
    if not told:
        monkeypatch.setattr(Analyzer, "_checked_already", lambda self, now: None)
    random, game, reasons = Random(seed), Told(0.5), set()
    pages = [([opal(501), avenger(), avenger(), opal(502), avenger(900_000), opal(503)], TOP), ([opal(601), avenger(), avenger(900_000), opal(602)], END)]
    for _ in range(12):
        order = random.sample(pages, 2)
        for rows, bar in order:
            covered_first = random.random() < 0.5
            for _ in range(random.randint(1, 4)):
                k, stats, slots = random.randrange(len(rows)), *random.choice([(SCROLLED, 0), (SCROLLED, 0), (CLEAN, 10), (None, None)])
                hover = random.choice((mouse, pointed))(k, random.randrange(36), stats=stats, slots=slots, name=random.choice(["Blue Avenger"] * 4 + [None]), at_edge=random.random() < 0.1)
                shown = under(rows, *range(k, len(rows))) if covered_first or random.random() < 0.5 else rows
                for _ in range(random.randint(1, 3)):
                    game.see(shown, hover, bar=HIDDEN if random.random() < 0.2 else bar)
                    reasons.add(game.analyzer._under.why)
                if random.random() < 0.5:
                    game.see(rows, bar=bar)
                    covered_first = False
        leave(game, random.choice([5, DAY]))
    monkeypatch.undo()
    return list(game.store._db.iterdump()), reasons


def test_no_check_slot_or_visit_differs_by_what_is_told(monkeypatch):
    seen = set()
    for seed in range(8):
        with_it, reasons = random_hovers(monkeypatch, seed, True)
        without, before = random_hovers(monkeypatch, seed, False)
        assert with_it == without and any("INSERT INTO" in line and "checks" in line for line in with_it)
        assert not {"checked", "checked_earlier"} & before
        seen |= reasons
    assert {"kept", "checked", "checked_earlier"} <= seen


# An item that needs no check (criterion 13)

@pytest.mark.parametrize("name, stats, said", [
    ("Opal", None, True), ("Red Potion", None, True), ("No Such Thing", None, False), ("Hero's Gladius", None, False), ("Blue Avenger", None, False), (None, None, False)])
def test_only_an_item_in_the_table_that_no_piece_is_called_is_said_to_need_no_check(game, name, stats, said):
    """Hero's Gladius is an Etc item and a sword."""
    rows = [*OTHERS[:2], row(name or "Opal", 9, category=None), *OTHERS[2:5]]
    for _ in range(3):
        lines, line = game.see(rows, {**mouse(2, name=name, stats=stats), "improved": 0})
        assert (lines[-1] == NO_CHECK) is said and line in (None, "Its stats did not read", OVERLAY[UNREAD])
    if said:
        assert game.see(rows)[0][-1] == NO_CHECK and line is None

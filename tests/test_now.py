"""The host's line for each panel: what is read of it, or which part does not read and why (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, step 4 of its plan). That a reader gives a code only where it is true is
tested in test_unread.py, with a picture for each; here is what is said of it."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest

import leafpeek
from debugger_on import debugger_on
from leafpeek.builtin.descriptions import LABELS, REASONS, EquipmentNumbers, Stat
from leafpeek.builtin.player_shop import PlayerShop
from leafpeek.engine.analysis import ReadArea, UnreadPart
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS, Looked
from leafpeek.engine.reading_status import ReadingStatus
from leafpeek.engine.state import Accepted
from leafpeek.extend import Extension, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread, AreaSpec
from leafpeek.host import now as hosts
from leafpeek.host.now import HOLDS, SHORT, Now, sentences
from leafpeek.host.plugins import ONLY_IN_RUST, Drawing
from leafpeek.host.settings import Group
from leafpeek.host.ui_parts import Wrong
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size
from leafpeek.plugin import NAMED, Button, Explains, Plugin, Row, Text, When
from leafpeek.plugin import Unread as Failed

PANEL_OF = {reader.name: reader.panel for extension in BUILT_IN_EXTENSIONS for reader in extension.readers}
SELLER, TITLE, ITEM = "Secretseller", "Secret title", "Green Napoleon"


def area(reason=""):
    return ReadArea(0, 0, 10, 10, reason)


def part(name, code, **facts):
    return UnreadPart("descriptions", name, code, tuple(facts.items()), (0, 0, 1, 1))


def row(number, code="covered"):
    return UnreadPart("player_shop", "row", code, (("row", number), ("name", "not_read"), ("price", "not_read")), (0, 0, 1, 1))


POINTER = part("name", "covered", box=1)
KNOCKBACK = part("stat", "value_unread", box=1, line=4, stat="Knockback Chance", lines=5, read=4)


def shop(seller=SELLER):
    return PlayerShop(TITLE, seller, ())


def item(name=ITEM, stats=(Stat("DEX", 4, 1),)):
    return (EquipmentNumbers(stats, 5, "Hat", name, 0, None, (0, 0, 10, 10), False),)


class Player:
    """What is said after each picture. `see` gives the panels' places, the parts that do not read, and the values."""

    def __init__(self, panel_of=PANEL_OF):
        self.now, self.time = Now(panel_of), 100.0

    def see(self, areas, *unread, seconds=0.5, visible=True, telling=None, **values):
        self.time += seconds
        areas = areas if isinstance(areas, dict) else dict.fromkeys(areas, area())
        self.now.see(Looked(areas, (100, 100), None, unread, self.time), {name: Accepted(value, self.time, visible) for name, value in values.items()})
        return self.says(telling)

    def rest(self, *given, **more):
        """The same for as long as a sentence has to hold."""
        for _ in range(4):
            said = self.see(*given, **more)
        return said

    def says(self, telling=None):
        return {entry["panel"]: entry["reads"] if entry["reads"] else [" ".join(filter(None, (one["text"], one["do"]))) for one in entry["unread"]] for entry in self.now.entries(telling or {})}


# --- the words -----------------------------------------------------------------------------------------------------------------------


SENTENCES = [
    ([part("box", "covered", box=1)], "The mouse pointer lies where the name of the item begins, so no item details are read.", "Move the mouse a little up or down.",
     "The pointer is where the name begins: move it"),
    ([part("box", "covered", box=2)], "The mouse pointer lies where the name of the worn item begins, so no item details are read.", "Move the mouse a little up or down.",
     "The pointer is where the name begins: move it"),
    ([part("box", "no_dot", box=1)], "LeafPeek does not find where the name of the item begins, so no item details are read.", "", "The beginning of the name was not found"),
    ([part("box", "gave_up")], "Too many places look like item details, so none are read.", "", "Too many places look like item details"),
    ([part("box", "normal_size")], "Item details do not read in a shared picture of the game at this size.", "They read from a window at least 1,440 pixels tall, with UI Size Ideal.",
     "Item details do not read at this picture size"),
    ([POINTER], "The mouse pointer lies on the line of the name of the item, which does not read.", "Move the mouse a little up or down.", "The pointer is on the item's name: move it"),
    ([part("name", "no_ink", box=1)], "The name of the item does not read.", "", "The item's name does not read"),
    ([part("name", "letters_unread", box=1)], "The name of the item does not read.", "", "The item's name does not read"),
    ([part("name", "letters_unread", box=2)], "The name of the worn item does not read.", "", ""),
    ([part("name", "several_texts", box=1)], "The name of the item does not read for certain.", "", "The item's name does not read for certain"),
    ([part("name", "wrong_colour", box=1)], "The name of the item does not read for certain.", "", "The item's name does not read for certain"),
    ([part("name", "end_hidden", box=1)], "Something right after the name of the item may hide more of it, so the name is not taken.", "", "More of the item's name may be hidden"),
    ([part("name", "no_such_item", box=1)], "The name of the item, as read, is not in LeafPeek's list.", "", "The item's name is not in LeafPeek's list"),
    ([KNOCKBACK], "“Knockback Chance” of the item does not read.", "", "“Knockback Chance” does not read"),
    ([KNOCKBACK, part("stat", "change_unread", box=1, line=1, stat="STR")], "“Knockback Chance” and “STR” of the item do not read.", "", "2 lines of the item's stats do not read"),
    ([part("stat", "sum_differs", box=1, line=1, stat="STR")], "“STR” of the item reads, but its numbers do not add up.", "", "“STR” does not add up"),
    ([part("stat", "word_unread", box=1, line=1, stat="Type")], "LeafPeek finds no word it knows after “Type” of the item.", "", ""),
    ([part("stat", "label_unread", box=1, line=3)], "A line of the stats of the item does not read.", "", "A line of the item's stats does not read"),
    ([part("stat", "no_value", box=1, line=3), part("stat", "label_unread", box=1, line=4)], "2 lines of the stats of the item do not read.", "", "2 lines of the item's stats do not read"),
    ([part("stats", "no_last_line", box=1, lines=4, read=4)], "The last line of the stats of the item was not found.", "", "The last line of its stats was not found"),
    ([part("stats", "no_type", box=1, lines=4, read=4)], "None of the lines found says the type of the item.", "", "The item's type was not found"),
    ([part("requirement", "unread", box=1, need="level")], "The level that the item needs does not read.", "", "The level the item needs does not read"),
    ([part("requirement", "unread", box=1, need="level"), part("requirement", "unread", box=1, need="str")], "The level and STR that the item needs do not read.", "", "2 of the item's needs do not read"),
    ([part("jobs", "unread", box=1)], "The row with the jobs of the item does not read.", "", "The row of the item's jobs does not read"),
    ([row(3)], "Something covers some of the list.", "", ""),
    ([row(2), row(3), row(4)], "Something covers some of the list.", "", ""),
    ([row(3, "in_view")], "Row 3 from the top does not read, though nothing covers it.", "", "Row 3 of the shop does not read"),
    ([row(1, "in_view"), row(3, "in_view")], "Rows 1 and 3 from the top do not read, though nothing covers them.", "", "2 rows of the shop do not read"),
    ([row(5, "perhaps_covered")], "Some of the list does not read.", "", ""),
    ([row(5, "perhaps_covered"), row(6, "perhaps_covered")], "Some of the list does not read.", "", ""),
    ([UnreadPart("player_shop", "seller", "unread")], "The seller's name does not read.", "", "The seller's name does not read"),
    ([UnreadPart("level_badge", "bar", "another_scale")], "LeafPeek cannot read the game at this UI Size.", "Try setting UI Size to Ideal in the game's options.",
     "This UI Size does not read: try Ideal"),
    ([UnreadPart("minimap", "map", "unreadable")], "The map's name does not read.", "", ""),
    ([UnreadPart("minimap", "map", "not_in_table")], "The map's name, as read, is not in LeafPeek's list.", "", ""),
]


@pytest.mark.parametrize("parts, text, do, short", SENTENCES, ids=lambda one: one if isinstance(one, str) else None)
def test_the_words(parts, text, do, short):
    (said,) = sentences(PANEL_OF.get(parts[0].reader), parts)
    assert (said.text, said.do, said.short) == (text, do, short)


def test_the_words_about_the_ui_size_are_for_leafpeek_s_own_reader_alone():
    """The words name their reader (`reader`), which has not the panel's name. By the same part and code another reader can mean something else."""
    own, *others = (sentences("status_bar", [UnreadPart(reader, "bar", "another_scale")])[0] for reader in ("level_badge", "status_bar", "somebody_s"))
    assert "UI Size" in own.text and own.do
    assert not [one for one in others if "UI Size" in one.text + one.do + one.short]
    assert "seller" not in sentences("player_shop", [UnreadPart("level_badge", "seller", "unread")])[0].text  # and a panel without `reader` keeps to its own name


def test_every_code_that_a_built_in_reader_declares_has_a_sentence_here():
    """Whoever adds a code must say what a player is told of it."""
    declared = {(extension.name, name, code) for extension in BUILT_IN_EXTENSIONS for name, codes in extension.reasons.parts.items() for code in codes}
    assert declared <= {(PANEL_OF[one.reader], one.part, one.code) for parts, *_ in SENTENCES for one in parts} | {("descriptions", "stat", "value_unread")}
    assert not [said.text for parts, *_ in SENTENCES for said in sentences(PANEL_OF[parts[0].reader], parts) if "part" in said.text.split()]


def test_no_short_form_is_longer_than_the_overlay_has_room_for():
    """With any stat of the list, and any of the needs."""
    stats = [[part("stat", code, box=1, line=1, stat=label)] for label in LABELS for code in REASONS.parts["stat"]]
    stats += [[part("stat", "value_unread", box=1, line=n, stat=label) for n, label in enumerate(LABELS)]]
    needs = [[part("requirement", "unread", box=1, need=need) for need in some] for n in range(1, 7) for some in combinations(REASONS.facts["need"], n)]
    for parts in [*stats, *needs, *(given for given, *_ in SENTENCES)]:
        for said in sentences(PANEL_OF[parts[0].reader], parts):
            assert len(said.short) <= SHORT and not re.search(r"[{}]", said.text + said.do + said.short)


def test_the_panels_are_called_as_the_web_library_calls_them():
    listed = json.loads((Path(__file__).parents[1] / "web/library/src/read/panels.json").read_text(encoding="utf-8"))
    assert {one["panel"]: one["shown_as"] for one in listed if one["panel"] not in ONLY_IN_RUST} == {panel: hosts.title_of(panel) for panel in set(PANEL_OF.values())}


# --- what is said, and when ---------------------------------------------------------------------------------------------------------


def test_what_is_read_is_said_of_the_panels_that_can_tell():
    said = Player().rest(["exp_text", "minimap", "inventory", "player_shop", "descriptions"], player_shop=shop(), equipment_numbers=item())
    assert said == {"descriptions": "The item's name and stats are read.", "player_shop": "The seller's name and every row in sight are read.", "minimap": "The map's name is read.",
                    "status_bar": [], "inventory": []}


def test_an_item_without_stats_is_not_said_to_have_them():
    assert Player().rest(["descriptions"], equipment_numbers=item(stats=None)) == {"descriptions": "The item's name is read."}


def test_a_small_minimap_that_shows_no_name_is_no_fault():
    assert Player().rest({"minimap": area("no_name_shown")}) == {"minimap": []}
    assert Player().rest({"minimap": area("not_in_table")}) == {"minimap": ["The map's name, as read, is not in LeafPeek's list."]}


def test_a_panel_that_is_not_open_has_no_entry():
    assert Player().rest([]) == {}
    player = Player()
    player.rest(["player_shop"], player_shop=shop(None))
    assert player.see(["exp_text"]) == {"status_bar": []}


def test_nothing_is_said_to_be_read_beside_a_part_that_does_not():
    player = Player()
    assert player.rest(["player_shop"], row(2), player_shop=shop()) == {"player_shop": []}  # covered, which is said later
    assert player.rest(["player_shop"], row(6, "in_view"), player_shop=shop()) == {"player_shop": ["Row 6 from the top does not read, though nothing covers it."]}
    assert player.rest(["descriptions"], KNOCKBACK, equipment_numbers=item(stats=None)) == {"descriptions": ["“Knockback Chance” of the item does not read."]}


def test_a_box_of_which_nothing_reads_has_an_entry_though_its_panel_has_no_place():
    assert Player().rest(["exp_text"], part("box", "no_dot", box=1)) == {
        "descriptions": ["LeafPeek does not find where the name of the item begins, so no item details are read."], "status_bar": []}


def test_a_box_that_is_open_has_an_entry_from_the_first_picture_and_one_that_may_be_open_has_none():
    """Too many places looked like item details, so nobody knows whether they are open. Once that has held it is said, and the panel is said to be nowhere until then."""
    for code in ("covered", "no_dot", "normal_size"):
        assert Player().see(["exp_text"], part("box", code, box=1)) == {"status_bar": [], "descriptions": []}
    player = Player()
    assert [player.see(["exp_text"], part("box", "gave_up")) for _ in range(3)] == [
        {"status_bar": []}, {"status_bar": []}, {"status_bar": [], "descriptions": ["Too many places look like item details, so none are read."]}]
    assert player.see(["exp_text", "descriptions"], part("box", "gave_up"))["descriptions"]
    assert Player().see(["descriptions"], part("box", "gave_up")) == {"descriptions": []}  # it has a place, so it is open


def test_the_values_of_an_identity_check_say_nothing():
    """The last values are kept then, and are not of this picture."""
    assert Player().rest(["player_shop", "descriptions"], visible=False, player_shop=shop(None), equipment_numbers=item()) == {"descriptions": [], "player_shop": []}


def test_the_hovered_item_comes_before_the_worn_one_and_what_can_be_done_first():
    said = Player().rest(["descriptions", "player_shop"], part("name", "letters_unread", box=2), KNOCKBACK, POINTER, row(1, "in_view"), player_shop=shop(None))
    assert said == {"descriptions": ["The mouse pointer lies on the line of the name of the item, which does not read. Move the mouse a little up or down.",
                                     "“Knockback Chance” of the item does not read.", "The name of the worn item does not read."],
                    "player_shop": ["The seller's name does not read.", "Row 1 from the top does not read, though nothing covers it."]}


@pytest.mark.parametrize("pace", [0.2, 0.5, 1.3])
def test_a_sentence_comes_once_it_has_held_and_goes_at_once(pace):
    player, held = Player(), 0.0
    assert player.see(["descriptions"], POINTER, seconds=pace) == {"descriptions": []}
    while (held := held + pace) < HOLDS - 1e-6:
        assert player.see(["descriptions"], POINTER, seconds=pace) == {"descriptions": []}
    assert player.see(["descriptions"], POINTER, seconds=pace)["descriptions"][0].startswith("The mouse pointer")
    assert player.see(["descriptions"], seconds=pace, equipment_numbers=item()) == {"descriptions": []}  # not said to be read either, yet


def test_no_sentence_comes_while_the_fault_changes_with_every_picture():
    player = Player()
    for n in range(12):
        assert player.see(["player_shop"], row(1 + n % 5), player_shop=shop()) == {"player_shop": []}
        assert player.see(["player_shop"], player_shop=shop()) == {"player_shop": []}


def test_one_sentence_stays_while_another_comes_and_goes():
    player = Player()
    player.rest(["player_shop"], row(6, "in_view"), player_shop=shop())
    for n in range(6):
        assert player.see(["player_shop"], row(6, "in_view"), *([row(1)] if n % 2 else []), player_shop=shop()) == {"player_shop": ["Row 6 from the top does not read, though nothing covers it."]}


SIX = "Row 6 from the top does not read, though nothing covers it."


def test_what_always_fails_is_said_though_something_else_fails_in_every_second_picture():
    """Both are of one kind, and would be one sentence. The one that comes and goes is never named, and the sentence of the other does not change."""
    player = Player()
    said = [player.see(["player_shop"], *([row(3, "in_view")] if n % 2 else []), row(6, "in_view"), player_shop=shop())["player_shop"] for n in range(9)]
    assert said == [[], [], *[[SIX]] * 7]
    said = [player.see(["player_shop"], row(3, "in_view"), row(6, "in_view"), player_shop=shop())["player_shop"] for _ in range(4)]
    assert said == [[SIX], [SIX], *[["Rows 3 and 6 from the top do not read, though nothing covers them."]] * 2]  # n = 8 read it
    assert player.see(["player_shop"], row(6, "in_view"), player_shop=shop()) == {"player_shop": [SIX]}  # at once: row 3 reads
    assert player.see(["player_shop"], row(3, "in_view"), player_shop=shop()) == {"player_shop": []}


COVERED = "Something covers some of the list."


@pytest.mark.parametrize("code, sentence", [("covered", COVERED), ("perhaps_covered", "Some of the list does not read.")])
@pytest.mark.parametrize("pace", [0.25, 0.5, 1.5])
def test_covered_rows_are_said_only_where_some_stay_covered_and_the_same_whichever_they_are(pace, code, sentence):
    """The item details and the mouse cover other rows with every movement, which is no fault. In 676 seconds of real shopping the card changed three times as often with a second and the rows' numbers."""
    player, moves = Player(), [(5, 6), (6,), (6, 7), (3, 4, 5, 6)]
    said = [player.see(["player_shop"], *(row(k, code) for k in moves[n % 4]), player_shop=shop(), seconds=pace)["player_shop"] for n in range(40)]
    quiet = next(n for n in range(40) if n * pace >= 5)
    assert said == [[]] * quiet + [[sentence]] * (40 - quiet)
    assert player.see(["player_shop"], player_shop=shop(), seconds=pace) == {"player_shop": []}  # at once: nothing covers it any more
    for n in range(40):  # one short look at an item after the other
        assert player.see(["player_shop"], *([row(1 + n % 6, code)] if n % 3 else []), player_shop=shop(), seconds=pace) != {"player_shop": [sentence]}


def test_a_fault_beside_covered_rows_is_said_as_soon_as_ever():
    player = Player()
    said = [player.see(["player_shop"], row(1 + n % 5), row(6, "in_view"), player_shop=shop())["player_shop"] for n in range(12)]
    assert said == [[]] * 2 + [[SIX]] * 8 + [[SIX, COVERED]] * 2


def test_a_line_without_a_name_is_said_though_it_is_another_line_each_time():
    """The sentence names no line, so it is true all the time. How many fail is said as far as that many have failed all the time."""
    player, lines = Player(), [part("stat", "label_unread", box=1, line=n, lines=5) for n in (2, 3, 4)]
    said = [player.see(["descriptions"], *(lines[:1] if n % 2 else lines[1:]))["descriptions"] for n in range(6)]
    assert said == [[], [], *[["A line of the stats of the item does not read."]] * 4]
    assert player.rest(["descriptions"], *lines[1:]) == {"descriptions": ["2 lines of the stats of the item do not read."]}


def test_a_fault_with_another_reason_each_time_is_not_said_with_either():
    player = Player()
    for n in range(8):
        assert player.see(["player_shop"], row(5, "covered" if n % 2 else "in_view"), player_shop=shop()) == {"player_shop": []}


def test_what_reads_of_the_stats_meanwhile_changes_nothing():
    """How far the reading came is another in each picture, and is not in the sentence."""
    player = Player()
    for n in range(6):
        said = player.see(["descriptions"], part("stat", "value_unread", box=1, line=4 + n % 2, stat="STR", lines=5 + n % 2, read=n))
    assert said == {"descriptions": ["“STR” of the item does not read."]}


def test_the_same_fault_of_the_worn_item_is_another_one():
    player = Player()
    for n in range(8):
        assert player.see(["descriptions"], part("name", "no_ink", box=1 + n % 2)) == {"descriptions": []}


def test_nothing_stays_when_the_pictures_stop_or_the_clock_goes_back():
    player = Player()
    player.rest(["descriptions"], POINTER)
    assert player.see([]) == {} and player.see(["descriptions"], POINTER) == {"descriptions": []}
    player.rest(["descriptions"], POINTER)
    player.time = 5.0
    assert player.see(["descriptions"], POINTER) == {"descriptions": []}
    player.rest(["descriptions"], POINTER)
    assert player.says()["descriptions"]  # it holds anew from there, and does not wait until the clock is where it was


def missed(player, over=False):
    """What is said once a picture could not be taken, as the engine then says where it looked."""
    player.now.see(replace(player.now._looked, areas={}, unread=(), perhaps=(), taken=False, over=over), {})
    return player.says()


def test_one_picture_that_could_not_be_taken_takes_nothing_back():
    """It says nothing itself. What held before it is said again with the second picture after it, also what must hold for 5 seconds."""
    player = Player()
    given = lambda: player.see(["player_shop"], row(2), row(6, "in_view"), player_shop=shop())["player_shop"]  # noqa: E731
    for _ in range(12):
        said = given()
    assert said == [SIX, COVERED]
    for times in (1, 3):
        assert [missed(player) for _ in range(times)] == [{}] * times
        assert [given(), given()] == [[], said]


def test_what_a_picture_after_a_missed_one_reads_is_not_said():
    player = Player()
    player.rest(["descriptions"], POINTER)
    missed(player)
    assert player.see(["descriptions"]) == player.see(["descriptions"], POINTER) == player.see(["descriptions"], POINTER) == {"descriptions": []}


def test_after_a_time_without_pictures_all_begins_anew():
    """As long as LeafPeek still says that it reads, a sentence goes on after it; from then on it has to hold again."""
    for seconds, goes_on in ((hosts.FAILING - 0.5, True), (hosts.FAILING, False)):
        player = Player()
        player.rest(["descriptions"], POINTER)
        missed(player)
        assert player.see(["descriptions"], POINTER, seconds=seconds) == {"descriptions": []}
        assert bool(player.see(["descriptions"], POINTER)["descriptions"]) == goes_on


def test_after_a_minimised_game_all_begins_anew_however_short_it_was():
    """LeafPeek says at once that no picture comes, and not only after some seconds."""
    player = Player()
    player.rest(["descriptions"], POINTER)
    missed(player, over=True), missed(player)
    assert [player.see(["descriptions"], POINTER)["descriptions"] != [] for _ in range(4)] == [False, False, True, True]


@pytest.mark.parametrize("reason, over", [(CaptureReason.MINIMIZED, True), (CaptureReason.WINDOW_GONE, True), (CaptureReason.TIMED_OUT, False), (CaptureReason.FAILED, False)])
def test_the_engine_says_whether_it_no_longer_reads(reason, over):
    engine, window, blank = leafpeek.Engine(frames=PushInput()), GameWindow(1, "", "", Rect(0, 0, 64, 48), Size(64, 48)), np.zeros((48, 64, 3), np.uint8)
    engine.process(Observation(1.0, window, blank, None))
    assert not engine.state._looked.over
    engine.process(Observation(1.5, None, None, reason))
    assert (engine.state._looked.over, engine.state.reading.state) == (over, "no_picture" if over else "reading")
    engine.process(Observation(1.5 + hosts.FAILING, None, None, reason))
    assert (engine.state._looked.over, engine.state.reading.state) == (True, "no_picture")
    engine.process(Observation(5.0, window, blank, None))
    assert not engine.state._looked.over


def test_it_is_told_while_what_was_said_before_a_missed_picture_still_holds():
    """Until something is said again: also with the first picture after it. Not once all begins anew."""
    player = Player()
    given = lambda **more: player.see(["descriptions"], POINTER, **more) and player.now.missed  # noqa: E731
    assert not player.now.missed and not any(given() for _ in range(3))
    missed(player)
    assert [player.now.missed, given(), given()] == [True, True, False]
    missed(player), missed(player)
    assert player.now.missed and not given(seconds=hosts.FAILING)
    missed(player, over=True)
    assert not player.now.missed and not given()


def test_an_answer_whose_values_are_of_a_newer_picture_takes_nothing_back():
    """The engine puts the values in place just before the rest, and between the two nothing unread is given (`StateView._of_one_picture`)."""
    player = Player()
    said = player.rest(["descriptions"], POINTER)
    assert said["descriptions"]
    player.now.see(Looked({"descriptions": area()}, (100, 100), None, (), player.time), {"hp": Accepted(5, player.time + 0.5, True)})
    assert player.says() == said == player.see(["descriptions"], POINTER)


def test_the_same_picture_asked_twice_counts_once():
    player = Player()
    looked = Looked({"descriptions": area()}, (9, 9), None, (POINTER,), 1.0)
    for _ in range(9):
        player.now.see(looked, {})
    assert player.says() == {"descriptions": []}


# --- readers of others --------------------------------------------------------------------------------------------------------------


class Whole(PanelDefinition):
    name, areas = "quest_log", {"all": AreaSpec(0, 0, 8, 8)}

    def locate(self, pixels):
        return PanelPlace(0, 0)


class Quests(Reader):
    name, panel, area, produces = "somebody.quests", "quest_log", "all", ("somebody.quest",)
    parts = (Unread("step", "torn", (("step", 2),)),)

    def read(self, area):
        return {"somebody.quest": Reading.of("Find " + SELLER, self.parts)}


def with_quests(monkeypatch, folder, parts=Quests.parts):
    """A host whose engine has somebody's own reader, after as many pictures as a sentence needs; and its view."""
    from leafpeek.engine import loop
    monkeypatch.setattr(Quests, "parts", parts)
    monkeypatch.setattr(loop, "BUILT_IN_EXTENSIONS", [*BUILT_IN_EXTENSIONS, Extension("somebody", panels=[Whole()], readers=[Quests()], reasons=Reasons({"step": ("torn",)}, {"step": None}))])
    clock = [0.0]
    debugger_on(folder)
    host = leafpeek.Host(frames := PushInput(clock=lambda: clock[0]), folder)
    for _ in range(3):
        clock[0] += 0.6
        frames.submit(np.zeros((48, 64, 3), np.uint8))
        host.engine.process(frames.poll())
        host._now.see(*reversed(host.engine.state._of_one_picture()))
    return host, host.view()


def test_a_code_without_words_from_a_reader_of_others(monkeypatch, tmp_path):
    """Criterion 11, from the reader to the view. The page is tested in web/library/test/pages/now.test.tsx, and the overlay in test_overlay_layout.py."""
    _, view = with_quests(monkeypatch, tmp_path)
    assert view["now"] == [{"panel": "quest_log", "title": "Quest log", "reads": None,
                            "unread": [{"text": "This part does not read.", "do": "", "short": "Quest log: This part does not read.", "told_by": []}]}]


def test_several_parts_without_words_are_one_sentence_and_a_long_title_is_cut():
    many = [UnreadPart("somebody.quests", "step", "torn", (("step", n),)) for n in range(3)]
    (said,) = sentences("the_log_of_all_the_quests_of_the_game", many)
    assert said.text == "3 parts do not read." and said.short.endswith("…: 3 parts do not read.") and len(said.short) == SHORT


@pytest.mark.parametrize("box", ["left", None, (1, 2), [3], {"a": 1}, True, 1.5, 10 ** 5000], ids=lambda one: type(one).__name__)
def test_leafpeek_s_words_are_for_its_own_readers_alone(box):
    """Somebody's own reader of the item details means something else by the same words, and its facts can be anything."""
    theirs = UnreadPart("somebody.names", "name", "covered", (("box", box), ("stat", box)))
    (said,) = sentences("descriptions", [theirs])
    assert (said.text, said.do, said.short) == ("This part does not read.", "", "Item descriptions: This part does not read.")
    assert [one.text for one in sentences("descriptions", [theirs, UnreadPart("somebody.names", "name", "covered", (("box", 2),))])] == ["2 parts do not read."]  # it is no worn item there
    player = Player({**PANEL_OF, "somebody.names": "descriptions"})
    assert player.rest(["descriptions"], theirs, POINTER) == {"descriptions": [
        "The mouse pointer lies on the line of the name of the item, which does not read. Move the mouse a little up or down.", "This part does not read."]}


# --- who else says it --------------------------------------------------------------------------------------------------------------


def told(player, **telling):
    """By the sentence, the plugins that tell it, each with the parts of its panel that do. `telling`: for each plugin what the parts of its panel tell, by their numbers."""
    return {one["text"]: [(by["plugin"], by["at"]) for by in one["told_by"]] for entry in player.now.entries(telling) for one in entry["unread"]}


STAT, NAME = ("descriptions", "stat", "value_unread"), ("descriptions", "name", "covered")


def test_a_sentence_names_the_plugins_that_tell_all_of_it_now():
    player = Player()
    player.rest(["descriptions"], KNOCKBACK, POINTER)
    knockback, pointer = "“Knockback Chance” of the item does not read.", "The mouse pointer lies on the line of the name of the item, which does not read."
    assert told(player) == {pointer: [], knockback: []} == told(player, one={}) == told(player, one={0: {("descriptions", "stat", "no_value"), ("shop", "stat", "value_unread")}})
    assert told(player, one={3: {STAT}}, two={1: {NAME, STAT}, 4: {STAT}}) == {pointer: [("two", [[1]])], knockback: [("one", [[3]]), ("two", [[1, 4]])]}


def test_a_sentence_of_several_reasons_is_told_only_where_each_of_them_is():
    player = Player()
    player.rest(["descriptions"], part("stat", "no_value", box=1, line=3), part("stat", "label_unread", box=1, line=4))
    first, second = {("descriptions", "stat", "no_value")}, {("descriptions", "stat", "label_unread")}
    said = lambda **its: list(told(player, **its).values())  # noqa: E731
    assert said(one={0: first}) == said(one={0: second}) == said(one={0: first}, two={0: second}) == [[]]
    assert said(one={2: first | second}) == [[("one", [[2], [2]])]] and said(one={0: first, 1: second, 5: first}) == [[("one", [[1], [0, 5]])]]


def marks(*parts):
    """What a row tells that is marked with these parts, as the host takes it."""
    made = drawing(Explains(Row("x"), [Failed(one.reader, one.part, one.code, dict(one.facts), None) for one in parts]))
    return Drawing.of(made, []).explains[0]


def test_a_part_that_is_marked_tells_only_of_itself():
    """Each stat and each row that the sentence names must be told, though all have one code."""
    player, dex = Player(), part("stat", "value_unread", box=1, line=2, stat="DEX", lines=5, read=4)
    player.rest(["descriptions"], KNOCKBACK, dex)
    said = lambda **its: list(told(player, **its).values())  # noqa: E731
    assert said(one={0: marks(KNOCKBACK)}) == said(one={0: marks(dex)}) == said(one={0: marks(KNOCKBACK)}, two={0: marks(dex)}) == [[]]
    assert said(one={0: marks(KNOCKBACK, dex)}) == [[("one", [[0], [0]])]] == said(one={0: {STAT}})  # a code alone stands for all with it
    assert said(one={0: marks(KNOCKBACK), 3: marks(dex)}) == [[("one", [[3], [0]])]]  # DEX comes first, by its letters
    how_far = part("stat", "value_unread", box=1, line=3, stat="DEX", lines=6, read=2)
    assert said(one={0: marks(KNOCKBACK, how_far)}) == [[("one", [[0], [0]])]]  # a mark can be of the picture before
    assert said(one={0: marks(KNOCKBACK, part("stat", "value_unread", box=2, line=2, stat="DEX"))}) == [[]]  # the worn item's
    assert said(one={0: marks(KNOCKBACK, part("stat", "change_unread", box=1, line=2, stat="DEX"))}) == [[]]  # another reason


def test_two_rows_of_a_shop_with_one_code_are_told_each_by_itself():
    player = Player()
    player.rest(["player_shop"], row(2, "in_view"), row(5, "in_view"), player_shop=shop())
    assert list(told(player, one={0: marks(row(2, "in_view"))}).values()) == [[]]
    assert list(told(player, one={0: marks(row(2, "in_view")), 1: marks(row(5, "in_view"))}).values()) == [[("one", [[0], [1]])]]


def test_no_plugin_speaks_for_the_worn_item():
    """What it tells is a reader's part and code, which can be of the hovered item."""
    player = Player()
    player.rest(["descriptions"], part("box", "covered", box=2))
    assert list(told(player, one={0: {("descriptions", "box", "covered")}}).values()) == [[]]


def drawing(*items):
    """The message of a plugin that draws these."""
    plugin = Plugin()
    plugin.draw(lambda state: items)
    return plugin.drawing(None)


def test_a_plugin_marks_the_part_of_its_panel_that_tells_it():
    one = Failed("descriptions", "stat", "value_unread", {"box": 1, "line": 4}, None)
    marked = drawing(Row("Title"), Text(1, 2, "a label"), Explains(Row("STR does not read"), [one, one, ("descriptions", "name", "covered")]),
                     When([Explains(Row("no seller"), [("player_shop", "seller", "unread")])], checks=True), Explains(Row("nothing"), []))
    assert marked["explains"] == [{"at": 1, "of": [[*STAT, {"box": 1}], list(NAME)]}, {"at": 2, "of": [["player_shop", "seller", "unread"]]}]
    made = Drawing.of(marked, [Group("checks", "x")])
    assert made.explains == {1: {(*STAT, (("box", 1),)), NAME}, 2: {("player_shop", "seller", "unread")}} and made.to_json()["explains"] == [1, 2]


def test_a_mark_sends_the_facts_by_which_a_sentence_tells_parts_apart_and_no_others():
    """Else two stats would be one, or a drawing with hundreds of parts of somebody's own reader would be too large."""
    only_in_rust = {"player_shop": {"covered", "in_view"}}  # how the seller's name does not read: one part all the same, so no mark needs it
    for panel, its in hosts._words()["panels"].items():
        named = {name for words in its.get("parts", ()) for name in [*re.findall("{(.*?)}", words["say"]), *([words["with"]] if "with" in words else [])]} - {"count"} - only_in_rust.get(panel, set())
        assert {"box" if name == "item" else name for name in named} == set(NAMED.get(panel, ())), panel
    facts = {"box": 1, "stat": "STR", "line": 4, "read": 3}
    assert Explains(Row("x"), [Failed(*STAT, facts, None), Failed("somebody.names", "name", "torn", facts, None)]).of == ((*STAT, (("box", 1), ("stat", "STR"))), ("somebody.names", "name", "torn"))


def test_an_older_host_draws_a_marked_part_as_before():
    """It refuses a part with a field that it does not know, and takes no notice of one beside the panel. Without a mark nothing is sent."""
    marked, plain = drawing(Explains(Row("x"), [STAT])), drawing(Row("x"))
    assert marked["panel"] == plain["panel"] and marked.keys() - plain.keys() == {"explains"}


def test_only_a_part_of_the_panel_can_tell_it():
    for wrong in (Text(1, 2, "x"), When([Row("x")], checks=True), "x"):
        with pytest.raises(TypeError):
            Explains(wrong, [])


def test_buttons_in_a_marked_part_work():
    pressed, plugin = [], Plugin()
    plugin.draw(lambda state: [Explains(Row(Button("Do", lambda: pressed.append(1), "do")), [STAT])])
    plugin.drawing(None)
    plugin._actions["click"]["do"]()
    assert pressed == [1]


def test_a_drawing_that_fails_tells_nothing():
    plugin = Plugin()
    plugin.draw(lambda state: [Explains(Row("x"), [STAT]), 3])
    assert "explains" not in plugin.drawing(None)


@pytest.mark.parametrize("wrong", ["Garnet", {"at": 0}, [3], [{"at": 0}], [{"of": []}], [{"at": 1, "of": []}], [{"at": -1, "of": []}], [{"at": True, "of": []}], [{"at": 0, "of": "abc"}],
                                   [{"at": 0, "of": ["abc"]}], [{"at": 0, "of": [["Garnet", "b"]]}], [{"at": 0, "of": [["a", "b", 3]]}], *([{"at": 0, "of": [["a", "b", "c", facts]]}] for facts in ("Garnet", None, ["Garnet"], {"Garnet": None}, {"Garnet": True}, {"x": 1.5}, {"x": "y" * 9999})),
                                   [{"at": 0, "of": [["a", "b", "c", {}, "Garnet"]]}], [{"at": 0, "of": [], "Garnet": 1}],
                                   [{"at": 0, "of": [["a", "b", "c"]] * 1600}]])
def test_the_host_refuses_a_mark_that_is_wrong_and_never_quotes_it(wrong):
    with pytest.raises(Wrong) as refused:
        Drawing.of({"shapes": [], "panel": [{"type": "row", "pieces": []}], "explains": wrong})
    assert "Garnet" not in str(refused.value)


# --- the view ----------------------------------------------------------------------------------------------------------------------


def test_the_view_has_it_while_pictures_come_and_names_only_plugins_that_run(monkeypatch, tmp_path):
    host, view = with_quests(monkeypatch, tmp_path)
    first, second, *others = [one for one in host._plugins.all if one.on]
    assert all(one.on for one in host._plugins.all)
    second.on = False
    host._now.entries, asked = lambda telling: asked.append(telling) or [], []
    assert host.view()["now"] == [] and asked[0].keys() == {one.manifest.name for one in (first, *others)}
    first.problem = "It stopped"
    host.view()
    assert asked[1].keys() == {one.manifest.name for one in others}
    host.engine.state.reading = ReadingStatus("no_picture", None, None)
    assert host.view()["now"] == [] and len(asked) == 2


def test_the_view_says_that_the_last_picture_could_not_be_taken(monkeypatch, tmp_path):
    host, view = with_quests(monkeypatch, tmp_path)
    assert view["reading"]["missed"] is False

    def after(time, reason):
        host.engine.process(Observation(time, None, None, reason))
        host._now.see(*reversed(host.engine.state._of_one_picture()))
        return host.view()["reading"]

    said = after(2.0, CaptureReason.TIMED_OUT)
    assert (said["state"], said["missed"]) == ("reading", True)
    said = after(2.5, CaptureReason.MINIMIZED)
    assert (said["state"], said["missed"]) == ("no_picture", False)


def test_the_view_names_the_plugin_that_tells_it_in_what_it_draws_now(monkeypatch, tmp_path):
    host, view = with_quests(monkeypatch, tmp_path)
    one = host._plugins.all[0]
    monkeypatch.setattr(type(one), "drawing", property(lambda self: drawings.get(self.manifest.name, Drawing())))
    drawings = {one.manifest.name: Drawing.of({"shapes": [], "panel": [{"type": "row", "pieces": []}, {"type": "row", "pieces": []}],
                                               "explains": [{"at": 1, "of": [["somebody.quests", "step", "torn"]]}]})}
    view = host.view()
    assert view["now"][0]["unread"][0]["told_by"] == [{"plugin": one.manifest.name, "at": [[1]]}]
    assert {entry["name"]: entry["explains"] for entry in view["plugins"]}[one.manifest.name] == [1]
    drawings.clear()
    assert host.view()["now"][0]["unread"][0]["told_by"] == []


def test_nothing_read_from_the_game_is_in_it(monkeypatch, tmp_path):
    """Criterion 14: no seller, title, item or other text."""
    player = Player()
    for seller in (SELLER, None):
        player.rest(["descriptions", "player_shop", "minimap", "name_folded_text"], *([] if seller else [POINTER, KNOCKBACK, row(1)]), player_shop=shop(seller), equipment_numbers=item(), character_name=SELLER)
        written = json.dumps(player.now.entries({}))
        assert "is read" in written or "not read" in written
        assert not [secret for secret in (SELLER, TITLE, ITEM, "Secret") if secret in written]
    assert SELLER not in json.dumps(with_quests(monkeypatch, tmp_path)[1]["now"])

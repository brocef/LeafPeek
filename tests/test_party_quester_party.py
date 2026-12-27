"""Party Quester with a party that a page handed it: the table, the total, what ends it, and what others can send."""

from __future__ import annotations

import json

import pytest

from leafpeek import platform
from leafpeek.host import overlay_layout as layout
from leafpeek.host.overlay_settings import SIZES
from leafpeek.host.plugins import Drawing
from leafpeek.host.ui_parts import check_panel, read
from leafpeek.overlay import Text
from leafpeek.plugin import Plugin, Row, Section, Table
from leafpeek.plugins.party_quester import main
from leafpeek.plugins.party_quester.main import COUPON, DUST, PASS
from test_party_quester import DIMLIT, FIRST, TOWN, Game

CANVAS = platform.drawing_in_memory()


def count(item, number, age=0, how="read", at_least=False):
    return {"item": item, "count": number, "age": age, "how": how, "at_least": at_least}


def member(name, *counts, you=False):
    return {"name": name, "you": you, "counts": list(counts)}


def handed(*members, ends_in=5000, note=None):
    return {"party": {"members": list(members), "ends_in": ends_in}, "note": note}


def shown(parts):
    """The table's rows as lists of texts, and the texts of the rows around it."""
    parts = [one for part in parts for one in (part.parts if isinstance(part, Section) else [part])]
    tables = [[list(part.columns), *(list(row.cells) for row in part.rows)] for part in parts if isinstance(part, Table)]
    return (tables[0] if len(tables) < 2 and tables else tables or None), ["".join(str(getattr(one, "text", one)) for one in part.parts) for part in parts if isinstance(part, Row)]


def text(parts):
    return json.dumps([part.message() for part in parts], ensure_ascii=False)


def game_with(*members, where=DIMLIT, own=12, **more):
    """Ann, who holds 12 as LeafPeek reads it, in a party with these."""
    game = Game(where)
    game.new = game.time
    if own is not None:
        game.pointed(own)
    else:
        game.draw()
    game.quester.handed(handed(member("Ann", you=True), *members, **more))
    return game


def total(game):
    return next(line for line in shown(game.rows())[1] if line.startswith("Total Glowing Dust: ")).removeprefix("Total Glowing Dust: ")


def test_the_card_has_every_member_and_a_total_with_all_that_speaks_against_it():
    game = game_with(member("Ben", count(DUST, 9, 125)), member("Cem", count(DUST, 0)), member("Dan", count(DUST, 4, 30, "typed", True)))
    table, lines = shown(game.rows())
    assert table == [["Member", "Glowing Dust"], ["Ann", "12"], ["Ben", "9, 2 min ago"], ["Cem", "0"], ["Dan", "at least 4, typed 30 s ago"]]
    assert lines == ["Total Glowing Dust: at least 25, not all of it new", main.TWICE]  # Ann's own number needs no line of its own


def test_that_dust_can_count_twice_is_said_while_two_members_have_some():
    """Ben has given his 12 to Ann, whose 24 are read already, and his page has not said so yet."""
    game = game_with(member("Ben", count(DUST, 12, 50)), own=24)
    assert shown(game.rows())[1] == ["Total Glowing Dust: 36", "Just handed over? Then it can count twice for a while"]
    game.quester.handed(handed(member("Ann", you=True), member("Ben", count(DUST, 0))))
    assert shown(game.rows())[1] == ["Total Glowing Dust: 24"]
    game.quester.handed(handed(member("Ann", you=True), member("Ben")))
    assert shown(game.rows())[1] == ["Total Glowing Dust: 24, no number from Ben"]


def test_the_total_is_plain_only_when_each_number_is_new_and_certain():
    assert total(game_with(member("Ben", count(DUST, 9, 60)))) == "21"
    assert total(game_with(member("Ben", count(DUST, 9, 61)))) == "21, not all of it new"
    assert total(game_with(member("Ben", count(DUST, 9, at_least=True)))) == "at least 21"
    assert total(game_with(member("Ben"))) == "12, no number from Ben"
    assert total(game_with(member("Ben"), member("Cem"), member("Dan", count(DUST, 1, 61)))) == "13, not all of it new, no number from Ben and Cem"
    assert total(game_with(member("Ben"), own=None)) == "no number yet"
    game = game_with(member("Ben", count(DUST, 9)))
    assert total(game.close(59)) == "21" and total(game.close(3)) == "21, not all of it new"  # both grow old also when the page hands over nothing more
    assert shown(game.rows())[0][2] == ["Ben", "9, 1 min ago"]


def test_the_player_s_own_number_is_the_one_of_this_moment():
    game = game_with(member("Ben", count(DUST, 9)))
    game.quester.handed(handed(member("Ann", count(DUST, 1), you=True), member("Ben", count(DUST, 9))))
    assert shown(game.rows())[0][1] == ["Ann", "12"]
    game.quester.typed(DUST, "3")
    game.draw()
    assert shown(game.rows())[0][1] == ["Ann", "3, typed just now"] and total(game) == "12"


def test_a_number_that_was_handed_over_goes_from_the_table_or_becomes_0():
    game = game_with(member("Ben", count(DUST, 12)))
    game.quester.handed(handed(member("Ann", you=True), member("Ben")))
    assert shown(game.rows())[0][2] == ["Ben", "no number yet"] and total(game) == "12, no number from Ben"
    game.quester.handed(handed(member("Ann", you=True), member("Ben", count(DUST, 0, 5, "typed"))))
    assert shown(game.rows())[0][2] == ["Ben", "0, typed 5 s ago"] and total(game) == "12"


def test_in_kerning_city_the_passes_have_a_total_and_the_coupons_none():
    game = game_with(member("Ben", count(COUPON, 15), count(PASS, 1), count(DUST, 9)), where=FIRST, own=None)
    (coupons, passes), lines = shown(game.rows())  # on the game one below the other, so that nothing is cut
    assert (coupons, passes) == ([["Member", "Coupon"], ["Ann", "no number yet"], ["Ben", "15"]], [["Member", "Pass"], ["Ann", "no number yet"], ["Ben", "1"]])
    assert shown(game.quester.page())[0] == [["Member", "Coupon", "Pass"], ["Ann", "no number yet", "no number yet"], ["Ben", "15", "1"]]
    assert [line for line in lines if line.startswith("Total")] == ["Total Pass: 1, no number from Ann"]


def test_outside_the_stages_nothing_stands_on_the_game_and_the_page_has_the_party():
    for where in (TOWN, None):
        game = game_with(member("Ben", count(COUPON, 15)), own=None)
        game.quester.asked = () if where else None  # None: no map reads, as with the game at its normal size
        assert game.quester.card() == []
        table, lines = shown(game.quester.page())
        assert table[0] == ["Member", "Glowing Dust", "Coupon", "Pass"] and table[2] == ["Ben", "no number yet", "15", "no number yet"]
        assert any("as each player's LeafPeek says" in line for line in lines)
        inputs = [part for section in game.quester.page() if isinstance(section, Section) for part in section.parts if type(part).__name__ == "Input"]
        assert len(inputs) == (0 if where else 3)


def test_after_its_end_nothing_of_it_is_shown_and_what_the_page_says_is():
    game = game_with(member("Ben", count(DUST, 9)), ends_in=30)
    assert shown(game.close(29).rows())[0] is not None
    game.close(2)
    for parts in (game.rows(), game.quester.page(), game.quester.overview()):
        assert shown(parts)[0] is None and "Ben" not in text(parts)
    said = "This party is over. Make a new one for the next run"
    game.quester.handed({"party": None, "note": said})
    assert said in shown(game.rows())[1]
    game.quester.handed({"party": None, "note": None})
    assert said not in text(game.rows())
    game.quester.handed({"party": None, "note": said})
    game.go(TOWN).look()
    assert game.rows() == [] and said in text(game.quester.page())


def test_a_name_is_plain_text_without_what_turns_or_hides():
    names = ["<b>x</b>", "\u202eevil\u200b\n", "http://a.example", ""]
    game = game_with(*[member(name, count(DUST, 1)) for name in names[:3]])
    assert [row[0] for row in shown(game.quester.page())[0][1:]] == ["Ann", "<b>x</b>", "evil", "http://a.example"]
    assert [row[0] for row in shown(game.rows())[0][1:]] == ["Ann", "<b>x</b>", "evil", "http://a.exa…"]  # on the game a long one is cut, so that the numbers have room
    game.quester.handed(handed(member("\u200b", count(DUST, 1)), member("\ud800x" * 30, count(DUST, 1))))
    assert [row[0] for row in shown(game.rows())[0][1:]] == ["?", "x" * 12 + "…"]
    check_panel([part.message() for part in game.rows()])


@pytest.mark.parametrize("data", [
    None, 1, "x", [], {}, {"party": 1}, {"party": {}}, {"party": {"members": 1, "ends_in": 5}}, {"party": {"members": [], "ends_in": 5}}, {"party": {"members": [1, None, {}, {"counts": 1}], "ends_in": 5}},
    handed(member("Ben"), ends_in=-1), handed(member("Ben"), ends_in=None), handed(member("Ben"), ends_in=True), handed(member("Ben"), ends_in=10 ** 9), handed(member("Ben"), ends_in=1.5), {"note": 5}, {"note": {"a": 1}}])
def test_what_is_no_party_shows_none_and_raises_nothing(data):
    game = Game().pointed()
    game.quester.handed(data)
    assert game.lines() == ["Glowing Dust: 12"]


@pytest.mark.parametrize("wrong", [1, None, {}, count(DUST, -1), count(DUST, 10_000), count(DUST, 1.5), count(DUST, "5"), count(DUST, True), count("x", 5), count(DUST, 5, -1), count(DUST, 5, None), count([], 5)])
def test_a_number_that_cannot_be_one_is_none(wrong):
    assert shown(game_with(member("Ben", wrong)).rows())[0][2] == ["Ben", "no number yet"]


def test_at_most_four_members_are_shown():
    assert len(shown(game_with(*[member(f"n{n}", count(DUST, 1)) for n in range(9)]).rows())[0]) == 5


def test_no_part_of_a_party_is_in_the_plugin_s_data_nor_printed(capsys):
    game = game_with(member("MARKER", count(DUST, 9)), note="MARKER")
    assert "MARKER" in text(game.rows())
    given = game.quester.data()
    game.quester.give()
    assert "MARKER" not in json.dumps(given) and capsys.readouterr() == ("", "")


def test_leafpeek_run_says_where_the_party_is_and_a_page_does_not(monkeypatch):
    game = Game().pointed()
    said = "The party's counts are on leafpeek.app, which passes them between players."
    for where in (DIMLIT, TOWN):
        assert said in text(game.go(where).look().quester.page()) and said not in text(game.rows())
    monkeypatch.setattr(main, "in_a_web_page", lambda: True)
    assert said not in text(game.quester.page())


# On the game nothing that counts is cut or left out


def on_the_overlay(game, scale=1, size=1.0):
    """The texts of the card as the overlay draws it, closed, and how many lines stand behind "N more"."""
    plugin, sizes = Plugin(), layout.Sizes(scale, size)
    plugin.draw(lambda state: game.rows())
    drawing = {"groups": [], **Drawing.of(plugin.drawing(None), []).to_json()}

    def measure(text, size, *, face, weight):
        return CANVAS.text_widths([(text, face, weight, size)])[0]

    card = layout.make_card("party_quester", "Party", read(drawing)["panel"], layout.Cards(sizes, measure, 0), lambda id: lambda: None)
    where = layout.Rect(0, 0, card.width, layout.card_height(card, sizes, layout.MOST_LINES, False, False))
    shapes, _ = layout.card_shapes(card, sizes, measure, where, layout.MOST_LINES, False, False, 0, lambda: None, lambda: None, None)
    return [shape.text for shape in shapes if isinstance(shape, Text)], layout.shown_lines(card, layout.MOST_LINES)[1]


measured = pytest.mark.skipif(CANVAS is None, reason="measures with the Mac's or Windows' font")


@measured
@pytest.mark.parametrize("scale", [1, 1.5, 2])
@pytest.mark.parametrize("where, items", [(DIMLIT, (DUST,)), (FIRST, (COUPON, PASS))])
def test_no_number_is_cut_on_the_overlay(scale, where, items):
    longest = [count(item, 999, 14 * 60, "typed", True) for item in items]
    game = game_with(*[member("W" * 20, *longest) for _ in range(3)], where=where, own=None)
    for item in items:
        game.quester.typed(item, "999")
    texts, _ = on_the_overlay(game, scale)
    assert texts.count("at least 999, typed 14 min ago") == 3 * len(items), texts


@measured
@pytest.mark.parametrize("in_a_page", [True, False])
@pytest.mark.parametrize("size", [SIZES[0], 1.0])
@pytest.mark.parametrize("known", range(4))
@pytest.mark.parametrize("where, items", [(DIMLIT, (DUST,)), (FIRST, (COUPON, PASS))])
def test_the_party_its_total_and_the_page_s_note_are_in_sight_before_the_player_has_a_number(monkeypatch, where, items, known, size, in_a_page):
    """A card shows 14 lines. With four members of the longest names and none of the player's own numbers known, what the player is asked to do stands behind "N more", and nothing of the party."""
    monkeypatch.setattr(main, "in_a_web_page", lambda: in_a_page)
    note = "You were taken out of the party after 15 silent minutes"  # the longest that a page of ours says
    others = [member("W" * 20, *[count(item, 999, 14 * 60, "typed", True) for item in items if at < known]) for at in range(3)]
    game = game_with(*others, where=where, own=None, note=note)
    game.quester.handed(handed(member("W" * 20, you=True), *others, note=note))
    texts, hidden = on_the_overlay(game, size=size)
    said = " ".join(texts)
    assert texts.count("W" * 12 + "…") >= 4 * len(items), texts
    assert sum(text.startswith("at least 999, typed 14 min") for text in texts) == known * len(items) and texts.count("no number yet") >= (4 - known) * len(items) - 1, texts
    total = next(row for row in shown(game.rows())[1] if row.startswith("Total "))
    assert total in said and note in said, texts
    assert (main.TWICE in said) == (where == DIMLIT and known > 1)
    if where == DIMLIT:
        assert hidden == 0, texts


@measured
def test_a_note_without_a_party_is_in_sight_too():
    game = game_with(where=FIRST, own=None)
    game.quester.handed({"party": None, "note": "This party is over"})
    assert "This party is over" in on_the_overlay(game)[0]

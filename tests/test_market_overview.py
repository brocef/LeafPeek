"""The Market Analyzer's card on the web pages' Overview (criteria 6 to 9 and 16 of the item "The web page's Overview shows each plugin's key facts"): the rows of the open shop, over
the made-up shops that tests/test_market_remembered.py and tests/test_market_unread_seller.py play. Every seller and title here is invented, never a real player's. `drawn` gives the
states that are kept in tests/data/overview-cards.json."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from types import SimpleNamespace

import pytest

from leafpeek.host.plugins import Drawing
from leafpeek.plugin import Plugin
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.page import deal
from on_overlay import on_display
from test_market_analyzer import row
from test_market_checks import ME, avenger, mouse, opal, panel, under
from test_market_deals import market
from test_market_remembered import FIRST, NONE, SECOND, TOP, VIOLET, Watched, cells, evening
from test_market_unread_seller import Refusing
from test_progression_overview import failed_drawing, words

HOVER = {"text": "hover", "tone": "unknown", "mark": "none", "hint": "hold the mouse on it in the game"}
SOLD = {"text": "SOLD", "tone": "info", "chip": True}
NOT_READ = [{"text": "Not read", "tone": "unknown"}, "–", "–"]
EMPTY = "Open a player's shop in the game, and its rows show here."
GOOD, BAD = {"tone": "good", "mark": "down", "strength": 3, "chip": True}, {"tone": "bad", "mark": "up", "strength": 3, "chip": True}


class Carded(Watched):
    """The card after each picture, beside the page's section "Shop open now"."""

    def __init__(self, **given):
        super().__init__(**given)
        self.settings = {}

    def card(self):
        parts = [part.message() for part in self.analyzer.overview(self.settings)]
        Drawing.of({"type": "draw", "shapes": [], "panel": [], "overview": parts})
        first, table, last = parts
        assert table["columns"] == ["Item", "Deal", "Price, each"] and table["empty"] == EMPTY
        return SimpleNamespace(top=words(first), rows=[one["cells"] for one in table["rows"]], last=words(last), tone=last["tone"], parts=parts)

    def look(self, rows, *given, **more):
        self.section = self.see(rows, *given, **more)
        return self.card()


def text(cell):
    return cell if isinstance(cell, str) else cell.get("text")


# The states (criterion 6)

def test_without_a_shop():
    card = Carded().look(None)
    assert (card.top, card.rows) == ("No player shop in sight", []) and re.fullmatch(r"3 shop visits, 3 listings recorded", card.last)


def test_the_rows_stand_in_the_shop_s_order_whatever_is_known_of_them():
    game = Carded()
    market(game.store, "Garnet", 1000)
    rows = [opal(501), avenger(1_200_001), row("Garnet", 970), row("Topaz", 900, 0, sold=True), None, row("Mokbi Throwing Stars", 299_999, per_bundle=700)]
    card = game.look(rows)
    assert card.top == "Seller D's shop · Made-up wares" and card.last.endswith(" listings recorded") and card.tone == "neutral"
    names = [{"text": name} for name in ("Opal", "Blue Avenger", "Garnet", "Topaz", "Mokbi Throwing Stars")]
    assert card.rows == [[names[0], {"text": "-17%", **GOOD}, {"price": 501}], [names[1], HOVER, {"price": 1_200_001}], [names[2], "-3%", {"price": 970}],
                         [names[3], SOLD, {"price": 900}], NOT_READ, [names[4], "–", {"price": 299_999 / 700}]]
    game.look(rows, mouse(1))
    assert game.look(rows, mouse(1)).rows[1][1] == "–"  # checked, and no other piece like it was


def test_the_player_s_own_shop():
    card = Carded().look([opal(100), opal(600), opal(9000), row("Topaz", 5, 0, sold=True), avenger()], seller=ME)
    assert (card.top, card.last) == ("Your shop · Made-up wares", "No deal is marked in your own shop")
    assert [one[1] for one in card.rows] == ["-83%", "0%", "+1400%", SOLD, HOVER]


def test_a_shop_whose_seller_is_not_read_shows_only_what_reads_now():
    game = Carded()
    card = game.look(FIRST, seller=None)
    assert (card.top, card.last) == ("A player's shop", "Its seller is not known: nothing is recorded, and no deal is marked")
    assert [text(one[1]) for one in card.rows] == ["-17%", "–", "-16%", "SOLD", "–", "-16%"]  # no hover is kept there, so none is asked for
    assert game.look(under(FIRST, 1, 2), seller=None).rows[1:3] == [NOT_READ] * 2


def test_covered_rows_are_violet_and_the_last_line_says_how_old_they_are():
    game = Carded()
    before = game.look(FIRST, seconds=0.25)
    game.look(under(FIRST, 0, 3), seconds=1.5)
    card = game.look(under(FIRST, 0, 3), seconds=18)
    assert (card.last, card.tone) == ("2 rows are covered: last read up to 10 s ago", "remembered")
    violet = lambda one: [{**one[0], **VIOLET}, one[1], {**one[2], **VIOLET}]  # noqa: E731
    assert card.rows == [violet(one) if k in (0, 3) else one for k, one in enumerate(before.rows)]
    assert game.look(under(FIRST, 0, 3)).last == "2 rows are covered: last read up to 20 s ago"
    game.look(under(FIRST, 0), seconds=45)
    assert game.look(under(FIRST, 0)).last == "1 row is covered: last read up to 2 min ago"
    assert game.look(FIRST).last == before.last


def test_a_covered_row_that_waits_for_a_hover_still_says_so():
    game = Carded()
    game.look(FIRST)
    game.look(under(FIRST, 1), seconds=2)
    assert game.look(under(FIRST, 1)).rows[1] == [{"text": "Blue Avenger", **VIOLET}, HOVER, {"price": 1_200_001, **VIOLET}]


def test_the_last_line_says_a_problem_first_then_the_seller_then_the_covered_rows_then_whose_shop_it_is():
    game = Carded()
    game.look(FIRST, seller=ME)
    game.look(under(FIRST, 0), seller=ME, seconds=2)
    assert game.look(under(FIRST, 0), seller=ME).last.startswith("1 row is covered")
    game.analyzer.notice = "scans.sqlite3 could not be opened (" + "x" * 200 + ")"
    card = game.card()
    assert card.tone == "bad" and card.last == game.analyzer.notice[:119] + "…"
    assert game.look(FIRST, seller=None, title="Another").tone == "bad"
    game.analyzer.notice = ""
    assert game.card().last.startswith("Its seller is not known")


def test_the_title_and_the_seller_are_cut_and_a_shop_without_a_title_has_only_its_seller():
    game = Carded()
    assert game.look([opal()], seller="S" * 30, title="t" * 40).top == f"{'S' * 19}…'s shop · {'t' * 29}…"
    game.look(None, seconds=5)
    assert game.look([opal()], title=None).top == "Seller D's shop"


def test_while_the_records_cannot_be_read_the_card_says_so_and_shows_the_prices():
    game = Carded()
    before = game.look(FIRST)
    game.now += 100  # past what is kept
    database, game.store._db = game.store._db, Refusing()
    card = game.look(FIRST)
    game.store._db = database
    assert card.tone == "bad" and "cannot be read" in card.last and [one[2] for one in card.rows] == [one[2] for one in before.rows]


def same_as_on_the_page(game, card):
    """The card's rows are those of "Shop open now" in the same drawing: which are there, which are violet, each percent, SOLD and "–"."""
    page = cells(game.section)
    assert len(page) == len(card.rows)
    for ours, theirs in zip(card.rows, page):
        name, tone = text(theirs[0]), theirs[0].get("tone") if isinstance(theirs[0], dict) else None
        assert text(ours[0]) == name and (ours[0].get("tone") if isinstance(ours[0], dict) else None) == ("unknown" if name == "Not read" else tone)
        assert (tone == "remembered") is (isinstance(ours[2], dict) and ours[2].get("tone") == "remembered")
        waits = isinstance(theirs[3], dict) and theirs[3].get("note") == "hover to check" and text(theirs[1]) != "SOLD"
        assert ours[1] == HOVER if waits else text(ours[1]) == text(theirs[1]), (ours, theirs)
    return sum(isinstance(one[0], dict) and one[0].get("tone") == "remembered" for one in card.rows)


@pytest.mark.parametrize("seconds", [0.5, 1.3])
def test_over_an_evening_the_card_has_the_page_s_rows_in_every_drawing(seconds):
    """Criterion 8 too: violet in exactly the same drawings, and nothing that the page does not show."""
    game, violet, pictures = Carded(), 0, 0
    see = game.see

    def both(*given, **more):
        nonlocal violet, pictures
        game.section = see(*given, **more)
        violet += same_as_on_the_page(game, game.card())
        pictures += 1
        return game.section

    game.see = both
    for _ in evening(game, seconds):
        pass
    assert pictures > 60 and violet > 20


# Which percent is a deal (criterion 7)

LIMITS = [(-10, 10), (-20, 5), (0, 10), (-10, 0), (-1, 1), (-50, 80), (0, 0)]  # the last is a wrong setting: -10 and 10 hold


@pytest.mark.parametrize("good, bad", LIMITS)
def test_only_a_percent_that_reaches_its_threshold_is_marked_and_as_many_as_the_overlay_counts(good, bad):
    game = Carded()
    game.settings = {"good_deal_percent": good, "bad_deal_percent": bad}
    held = (good, bad) if good < bad else (-10, 10)
    percents = sorted({limit + step for limit in held for step in (-1, 0, 1)} | {0, -99, 200})
    for start in range(0, len(percents), 6):
        some = percents[start:start + 6]
        state = game.picture([opal(600 + 6 * p) for p in some], seller=f"Seller {start}")
        said = panel(on_display(game.analyzer.rows(replace(state, picture_time=game.now), game.settings)))
        found = {text(one[1]): one[1] for one in game.card().rows}
        game.now += 5
        marked = [0, 0]
        for p in some:
            cell = found[f"{p:+d}%" if p else "0%"]
            is_good, is_bad = p < 0 and p <= held[0], p > 0 and p >= held[1]
            assert cell == ({"text": f"{p:+d}%", **(GOOD if is_good else BAD)} if is_good or is_bad else f"{p:+d}%" if p else "0%"), (p, held)
            marked[0] += is_good
            marked[1] += is_bad
        counted = [int(n) for n in re.findall(r"(\d+) (?:good|bad) deal", said[-1])]
        assert counted == marked, said


def test_the_page_s_paler_chips_stay_as_they_are():
    assert [deal(p, -10, 10).strength for p in (-3, -5, -10, 3, 5, 10)] == [1, 2, 3, 1, 2, 3]
    assert [deal(p, -10, 10, only=True) for p in (-9, 0, 9, None)] == ["-9%", "0%", "+9%", "–"] and deal(-10, -10, 10, only=True) == deal(-10, -10, 10)


# Nobody's deals (criterion 9)

@pytest.mark.parametrize("seller", [ME, None])
@pytest.mark.parametrize("good, bad", LIMITS)
def test_no_deal_is_marked_in_the_own_shop_or_in_one_whose_seller_is_not_read(seller, good, bad):
    game = Carded()
    game.settings = {"good_deal_percent": good, "bad_deal_percent": bad}
    for rows in ([opal(1), opal(540), opal(600), opal(660), opal(9000)], under([opal(1), opal(540), opal(600)], 0), NONE):
        card = game.look(rows, seller=seller, bar=TOP, seconds=2)
        assert not re.search(r'"(good|bad|chip|mark)"', json.dumps([one[1] for one in card.rows]))


# After an error (criterion 16)

def test_after_an_error_in_the_panel_the_card_shows_no_row(monkeypatch, capsys):
    game = Carded()
    game.look(FIRST)
    plugin = Plugin()
    plugin.draw(lambda state: list(game.analyzer.rows(state, {})))
    plugin.overview(lambda state: game.analyzer.overview({}))
    state = replace(game.picture(FIRST), picture_time=game.now)
    assert "Opal" in json.dumps(plugin.drawing(state)["overview"])
    monkeypatch.setattr(game.analyzer, "_shop", lambda *given: 1 / 0)
    message = plugin.drawing(state)
    assert message["overview"] == message["panel"] == [{"parts": [{"text": "ZeroDivisionError: division by zero"}], "colour": "#ff5050"}]


def test_an_error_in_the_card_is_told_without_a_player_s_name(monkeypatch, capsys):
    game = Carded()
    monkeypatch.setattr(game.analyzer.page, "_recorded", lambda: {}["Seller D"])
    game.see(FIRST)
    (line,) = game.analyzer.overview({})
    assert "could not be drawn" in line.text
    out = capsys.readouterr().out
    assert "The card on the Overview" in out and "KeyError" in out and "Seller D" not in out.replace('{}["Seller D"]', "")


# How often it is made

def test_the_card_is_kept_until_something_in_it_changes(monkeypatch):
    game, made = Carded(), []
    real = game.analyzer.page._card
    monkeypatch.setattr(game.analyzer.page, "_card", lambda *given: made.append(1) or real(*given))
    for _ in range(4):
        game.look(FIRST, seconds=0.25)
    before = len(made)
    for _ in range(10):
        game.look(FIRST, seconds=0.25)
    assert len(made) == before
    game.look(under(FIRST, 0), seconds=2)
    game.look(under(FIRST, 0))
    assert len(made) == before + 1


def test_before_the_records_are_open_there_is_nothing():
    assert Analyzer().overview({}) == []


# The kept states

ORES = [("Mithril Ore", -17, 3100), ("Drake Skull", -8, 2290), ("Power Crystal Ore", 31, 26_500), ("Leather", -17, 780), ("Dragon Skin", -3, 9100), ("Garnet Ore", 20, 3600)]
SCROLLS = [("Scroll for One-Handed Sword for ATT 60%", -12, 1_380_000), ("Scroll for Overall Armor for DEX 60%", 4, 1_380_000), ("Scroll for Gloves for ATT 60%", 15, 1_380_000),
           ("Scroll for Two-Handed Sword for ATT 10%", -30, 1_380_000), ("Scroll for Earring for INT 60%", -2, 1_380_000), ("Scroll for Shoes for Jump 60%", 0, 1_380_000)]
LONG = [("Scroll for One-Handed Sword for Magic Attack 10%", 1000, 123_000_000), ("Scroll for Overall Armor for Intelligence 100%", -99, 1_230_000),
        *((name, p, 123_000_000) for name, p, _ in ORES[2:])]
KIT = {"seller": "Madeup", "title": "Ores and more"}


def _shop(*offers):
    """A game that knows what the offers' items sell for, and their rows. An offer is (name, percent, price)."""
    game, rows = Carded(), []
    for name, p, price in offers:
        if p is not None:
            market(game.store, name, round(price / (1 + p / 100)))
        rows.append(row(name, price))
    return game, rows


def _covered(game, rows, which, seconds):
    game.look(rows, **KIT)
    for _ in range(seconds):
        game.look(under(rows, *which), seconds=1, **KIT)
    return game.look(under(rows, *which), **KIT)


def drawn():
    """The card in every state, as the view holds it, for tests/data/overview-cards.json."""
    game, ores = _shop(*ORES)
    found = {"a shop with deals": game.look(ores, **KIT)}
    gear = [avenger(744_000), row("Steel Shield", 81_000, category="Equip"), row("Red Whip", 120_000, category="Equip")]
    game, (ore, garnet) = _shop(ORES[0], ORES[5])
    found["a usual shop, half its rows wait for a hover"] = game.look([ore, *gear[:2], row("Leather", 780), gear[2], garnet], **KIT)
    for name, which, seconds in (("two rows covered", (2, 3), 12), ("one row covered", (1,), 3), ("every row covered", range(6), 41)):
        game, ores = _shop(*ORES)
        found[name] = _covered(game, ores, which, seconds)
    game, (gloves, garnet) = _shop(("Scroll for Gloves for ATT 60%", -12, 1_380_000), ("Garnet Ore", 0, 2900))
    found["hover, no value, sold, not read and 0%"] = game.look([gloves, gear[0], row("Sapphire Ore", 3590), row("Mana Elixir", 630, 0, sold=True), None, garnet], **KIT)
    game, ores = _shop(*ORES)
    found["the player's own"] = game.look([*ores[:4], row("Stiff Feather", 545, 0, sold=True)], seller=ME, title="Ores and more")
    game, ores = _shop(*ORES)
    found["the seller not read"] = game.look(ores[:4], seller=None, title="Ores and more")
    found["no shop"] = Carded().look(None)
    game, ores = _shop(LONG[0], *ORES[1:])
    found["long names: one"] = game.look(ores, **KIT)
    game, scrolls = _shop(*SCROLLS)
    found["long names: a shop of scrolls"] = game.look(scrolls, **KIT)
    game, scrolls = _shop(*LONG)
    game.look(scrolls, seller="Wwillowbarkmm", title="Cheap ores, scrolls and more besides")
    game.store.unread = "database is locked"
    found["long names: two, the longest title and a problem"] = game.card()
    return {name: list(Drawing.of({"type": "draw", "shapes": [], "panel": [], "overview": card.parts}).overview) for name, card in found.items()} | {
        "the drawing failed": failed_drawing(lambda state: [])}


def test_the_kept_states_are_what_they_are_called():
    found = drawn()
    deals = {name: [text(one["cells"][1]) for one in parts[1]["rows"]] for name, parts in found.items() if len(parts) == 3}
    assert deals["a shop with deals"] == ["-17%", "-8%", "+31%", "-17%", "-3%", "+20%"] == deals["every row covered"]
    assert deals["a usual shop, half its rows wait for a hover"] == ["-17%", "hover", "hover", "–", "hover", "+20%"]
    assert deals["hover, no value, sold, not read and 0%"] == ["-12%", "hover", "–", "SOLD", "–", "0%"]
    assert deals["long names: a shop of scrolls"] == ["-12%", "+4%", "+15%", "-30%", "-2%", "0%"] and deals["long names: two, the longest title and a problem"][:2] == ["+1000%", "-99%"]
    last = {name: words(parts[-1]) for name, parts in found.items() if len(parts) == 3}
    assert (last["two rows covered"], last["one row covered"], last["every row covered"]) == (
        "2 rows are covered: last read up to 20 s ago", "1 row is covered: last read up to 10 s ago", "6 rows are covered: last read up to 50 s ago")
    assert last["long names: two, the longest title and a problem"] == "The records cannot be read at the moment (database is locked); trying again every 10 seconds"

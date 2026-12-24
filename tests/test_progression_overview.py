"""The Progression Tracker's card on the web pages' Overview (criteria 11 to 18 of the item "The web page's Overview shows each plugin's key facts"), through `Tracker` with states and
events. Every number is made up. `drawn` gives the states that are kept in tests/data/overview-cards.json."""

from __future__ import annotations

import contextlib
import io
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from leafpeek.helpers.rates import SHORTEST
from leafpeek.host.plugins import Drawing
from leafpeek.host.ui_parts import short_price
from leafpeek.plugin import Area, Event, Plugin, State, Value
from leafpeek.plugins.progression_tracker import main
from leafpeek.plugins.progression_tracker.looks import STILL_OPEN
from leafpeek.plugins.progression_tracker.main import ASK_FOR, FAR, NEW_NUMBERS, WAIT, Tracker
from shown_bag import Game, things

HERE = Area(0, 0, 10, 10, "", 1)
COVERED = Area(0, 0, 10, 10, "covered", 1)
NONE = "–"
EMPTY = "\u00a0"
FIRST = "Show your equip, use and etc tabs, each to its end [Not now]"
AGAIN = "Show equip, use and etc again, to check new drops [Not now]"
FIGURES = ("EXP gained", "EXP per hour", "Mesos gained", "Mesos per hour")


def words(part):
    """A row's words, with its buttons in brackets."""
    return "".join(f"[{piece['button']}]" if "button" in piece else piece["text"] for piece in part["pieces"])


class Playing(Game):
    """The game, and what the plugin sends of its card: it is drawn by the kit, in one drawing with the panel."""

    def __init__(self, folder, **more):
        super().__init__(folder, **more)
        self.gone = False
        self.settings = {"pause_when_away": False}  # nobody plays in these long times; tests/test_progression_away.py is about that
        self.exp = 20_000  # what the status bar says; a `Value` is one that is not accepted anew
        self._draws()

    def _read(self):
        super()._read()
        self.values["exp"] = self.exp if isinstance(self.exp, Value) else Value(self.exp, self.time, True)

    def _draws(self):
        self.plugin = Plugin()
        self.plugin.draw(lambda state: self.tracker.rows(state, self.settings))
        self.plugin.overview(self.tracker.overview)

    def parts(self, state=None):
        """The card as the host has it."""
        message = self.plugin.drawing(state or self.state())
        assert "colour" not in message["overview"][0], message["overview"]
        return list(Drawing.of(message).overview)

    def card(self, state=None):
        first, *figures, last = self.parts(state)
        assert [figure["label"] for figure in figures] == list(FIGURES)
        exp, exp_rate, mesos, meso_rate = (figure["value"] for figure in figures)
        return SimpleNamespace(top=words(first), exp=exp, exp_rate=exp_rate, mesos=mesos, meso_rate=meso_rate, last=words(last), tone=last["tone"], numbers=(exp_rate, meso_rate))

    def gain(self, exp=0, mesos=0):
        if exp:
            self.tell("exp_progress", amount=exp, across_gap=False)
        if mesos:
            self.tell("mesos_gained", amount=mesos)
        return self.picture()

    def far(self, seconds):
        """A long time in few pictures."""
        self.every, kept = 5.0, self.every
        self.play(seconds)
        self.every = kept
        return self

    def without_the_level(self, seconds, level=COVERED):
        """The EXP reads and is not accepted, since the level is not read."""
        kept, self.exp, self.areas = self.exp, self.values["exp"], {main.EXP_AREA: HERE, main.LEVEL_AREA: level}
        for _ in range(round(seconds / self.every)):
            self.picture()
        self.exp = kept
        return self

    def away(self, kind="capture_paused"):
        """The game is minimised or closed at this moment: the host still draws, without a picture."""
        self.tracker.add(Event(kind, 1, self.time, 1, {"reason": "minimized"}))
        self.gone = True
        return self

    def state(self, after=0.05):
        if not self.gone:
            return super().state(after)
        return State(self.time + after, {name: replace(value, visible=False) for name, value in self.values.items()}, {}, self.scale)

    def without_a_picture(self, seconds):
        """The card and the panel's lines at each drawing meanwhile."""
        seen = []
        for _ in range(round(seconds / self.every)):
            self.time = round(self.time + self.every, 3)
            state = self.state()
            lines = ["".join(getattr(piece, "text", piece) for piece in row.parts) for row in self.tracker.rows(state)]
            seen.append((self.card(state), lines))
        return seen

    def back(self, kind="capture_resumed"):
        self.gone = False
        self.tracker.add(Event(kind, 1, self.time, 1, {}))
        return self

    def again(self, folder):
        """LeafPeek is started again."""
        self.tracker.close()
        self.tracker = Tracker()
        self.tracker.open(folder)
        self._draws()
        return self


@pytest.fixture
def game(tmp_path):
    return Playing(tmp_path).play(1.0)


def figure(value):
    """The large figure, what stands beside it and what below it."""
    return value.get("text", value.get("number")), value.get("unit"), value["note"]


def asked_no_more(game):
    return game.press("Not now")


# The states (criteria 11, 13 and 15)

def test_without_a_session(game):
    card = game.card()
    assert card.top == "[Start session]  no session"
    assert [figure(value) for value in (card.exp, card.exp_rate, card.mesos, card.meso_rate)] == [(NONE, None, EMPTY)] * 4  # "last 10 min" is only beside a rate in a session
    assert (card.last, card.tone) == ("A session counts the EXP, mesos and items that you gain", "neutral")


def test_a_session_from_its_start_to_its_end_and_its_clearing(game):
    game.press("Start session")
    card = game.card()
    assert (card.top, card.last) == ("[Pause][End]  running, 0 min", FIRST)
    assert figure(card.exp) == figure(card.mesos) == (0, None, EMPTY) and figure(card.exp_rate) == figure(card.meso_rate) == (NONE, "last 10 min", EMPTY)
    asked_no_more(game).gain(1000, 50).far(3600).gain(2000, 70).play(90)
    card = game.card()
    assert card.top == "[Pause][End]  running, 1 h 01 min" and card.last.startswith("0 items gained")
    assert (card.exp["number"], card.mesos["number"]) == (3000, 120)
    seconds = game.tracker.session.length(game.tracker.now)
    assert card.exp_rate["note"] == f"{short_price(3000 * 3600 / seconds)} over the session" and card.meso_rate["note"] == f"{short_price(120 * 3600 / seconds)} over the session"
    numbers = card.numbers
    game.press("Pause").far(600)
    card = game.card()
    assert (card.top, card.exp["number"], card.numbers) == ("[Resume][End]  paused, 1 h 01 min", 3000, numbers)
    assert game.press("Resume").card().top == "[Pause][End]  running, 1 h 01 min"
    game.press("End")
    card = game.card()
    assert (card.top, card.exp["number"], card.mesos["number"]) == ("[Start session][Clear]  ended, 1 h 01 min", 3000, 120)
    assert card.exp_rate["note"] == numbers[0]["note"]
    game.far(60)
    assert game.card().numbers == card.numbers
    assert game.press("Clear").card().top == "[Start session]  no session"


def test_a_rate_is_the_helper_s_to_three_figures_and_exact_when_pointed_at(game):
    asked_no_more(game.press("Start session")).gain(5, 5).far(600).gain(173_052, 53_013)
    game.play(0.5)
    tracker, card = game.tracker, game.card()
    session, now = tracker.session, tracker.now
    for value, rate, gained in ((card.exp_rate, session.exp_rate, session.exp), (card.meso_rate, session.meso_rate, session.mesos)):
        rate, average = rate.per_hour(now), gained * 3600 / session.length(now)
        assert (value["text"], value["note"]) == (short_price(rate), f"{short_price(average)} over the session")
        assert value["hint"] == f"Per hour: {rate:,.0f} in the last 10 minutes, {average:,.0f} over the session"
    assert card.exp_rate["text"] == "1.04M" and card.meso_rate["text"] == "318K"


def test_a_session_kept_from_before_shows_what_was_gained_and_the_averages(game, tmp_path):
    asked_no_more(game.press("Start session")).gain(917_000, 347_000).far(3600)
    before = game.card()
    assert before.exp_rate["text"] != NONE
    game.again(tmp_path).play(1.0)
    card = game.card()
    assert (card.top, card.last, card.tone) == ("[Resume][End]  paused, 1 h 00 min", "kept from before; click Resume to go on", "bad")
    assert (card.exp["number"], card.mesos["number"]) == (917_000, 347_000)
    assert [figure(value) for value in card.numbers] == [(NONE, "last 10 min", value["note"]) for value in before.numbers] and card.exp_rate["note"] == "917K over the session"
    asked_no_more(game.press("Resume")).gain(100, 100)
    assert [value["text"] for value in game.card().numbers] == [NONE, NONE]
    game.play(SHORTEST + NEW_NUMBERS).gain(100, 100).play(NEW_NUMBERS)
    assert NONE not in [value["text"] for value in game.card().numbers] and game.card().exp["number"] == 917_200


def test_what_the_panel_says_stands_on_the_card_in_its_order(game, tmp_path):
    game.press("Start session")
    game.message("Leaf", times=3).play(0.5)
    assert game.card().last == FIRST
    game.show("equip").show("use").show("etc")
    assert game.card().last == "at least 3 items gained" == f"{next(line for line in game.lines() if line.startswith('items'))[24:]} items gained"
    game.close().play(2.0, shop="shop").play(STILL_OPEN + 1)
    assert game.card().last == AGAIN
    game.tracker.notice = "could not save the session: the disk is full"
    assert (game.card().last, game.card().tone) == ("could not save the session: the disk is full", "bad")
    game.tracker.notice = ""
    assert game.press("Not now").card().last == "at least 3 items gained"
    game.show("equip").show("use").show("etc").press("End")
    asks = game.card().last
    assert asks == "Show equip, use and etc once more, or click [Finish]" and asks.replace("[Finish]", "Finish") in game.lines()
    game.press("Finish").play(3.0)
    assert game.card().last == "at least 3 items gained"


def test_one_item_and_a_count_without_a_look_at_the_inventory(game):
    asked_no_more(game.press("Start session")).message("Leaf").play(1.0)
    assert game.card().last == "1 item gained"
    game.message("Leaf", count=1199).play(1.0)
    assert game.card().last == "1,200 items gained"


def test_the_request_goes_with_the_panel_s_after_five_minutes(game):
    game.press("Start session").far(ASK_FOR - 10)
    assert game.card().last == FIRST
    assert game.far(20).card().last == "0 items gained"


def test_the_buttons_of_the_card_do_what_the_panel_s_do(game):
    def press(name):
        game.parts()
        game.plugin._out = io.StringIO()
        game.plugin.receive({"type": "click", "id": name})
        return game.card().top

    assert press("Start session") == "[Pause][End]  running, 0 min"
    assert FIRST in game.card().last
    press("Not now")
    assert game.card().last == "0 items gained"
    assert [press(name) for name in ("Pause", "Resume", "End", "Clear")] == [
        "[Resume][End]  paused, 0 min", "[Pause][End]  running, 0 min", "[Start session][Clear]  ended, 0 min", "[Start session]  no session"]


def test_below_exp_gained_stands_what_the_panel_says(game):
    asked_no_more(game.press("Start session")).gain(20_000)
    assert figure(game.card().exp) == (20_000, None, EMPTY)
    game.tell("exp_progress", amount=-14_200, across_gap=False).tell("died").picture()
    card = game.card()
    assert figure(card.exp) == (20_000, None, "lost 14,200") and "tone" not in card.exp
    game.without_the_level(WAIT + 1)
    assert main.WAITS in game.lines()
    card = game.card()
    assert figure(card.exp) == (20_000, None, "EXP waits: level not read") and card.exp["tone"] == "warning"
    game.play(0.5)
    assert figure(game.card().exp) == (20_000, None, "lost 14,200")


# "–" and 0 (criterion 12)

def test_a_dash_stands_only_where_the_helper_has_no_rate(game):
    """Before the first gain, and for half a minute of play after it. After a pause longer than the helper's window the rate stands there at once, as it stood before. 0 is "0"."""
    asked_no_more(game.press("Start session")).play(60)
    assert [value["text"] for value in game.card().numbers] == [NONE, NONE]

    def compared(seconds):
        """The card is at most NEW_NUMBERS seconds behind the helper."""
        seen = []
        for _ in range(round(seconds / game.every)):
            game.picture()
            card, tracker = game.card(), game.tracker
            now = [rate.per_hour(tracker.now) is None for rate in (tracker.session.exp_rate, tracker.session.meso_rate)]
            seen.append((tracker.now, now, [value["text"] == NONE for value in card.numbers]))
            assert any(shown == helper for at, helper, _ in seen for shown in [seen[-1][2]] if tracker.now - at <= NEW_NUMBERS), seen[-1]
            assert all(value["unit"] == "last 10 min" for value in card.numbers)
        return [shown for _, _, shown in seen]

    game.gain(500, 40)
    first = compared(SHORTEST + NEW_NUMBERS + 1)
    assert first[0] == [True, True] and first[-1] == [False, False]
    before = [value["text"] for value in game.gain(100_000, 5_000).play(NEW_NUMBERS + 1).press("Pause").card().numbers]
    assert not {NONE, "0"} & set(before)
    assert [value["text"] for value in game.far(660).press("Resume").card().numbers] == before  # at once
    assert compared(SHORTEST + NEW_NUMBERS + 1) == [[False, False]] * round((SHORTEST + NEW_NUMBERS + 1) / game.every)


def test_eleven_minutes_after_the_last_gain_the_rate_is_0(game):
    asked_no_more(game.press("Start session")).gain(100_000, 5_000).play(60).gain(100_000, 5_000).far(660)
    card = game.card()
    assert card.top.startswith("[Pause][End]  running")
    average = f"{short_price(200_000 * 3600 / game.tracker.session.length(game.tracker._per_hour.made))} over the session"
    assert figure(card.exp_rate) == ("0", "last 10 min", average) and figure(card.meso_rate)[:2] == ("0", "last 10 min") and card.meso_rate["note"].endswith("over the session")


# While the game is minimised or closed

@pytest.mark.parametrize("gone, back", [("capture_paused", "capture_resumed"), ("game_window_lost", "game_window_found")])
def test_while_the_game_is_away_the_rates_and_the_time_to_the_level_stand_still(game, gone, back):
    asked_no_more(game.press("Start session")).gain(1000, 100).far(300).gain(100_000, 5_000).play(20)
    per_hour = lambda lines: [line for line in lines if line.startswith(("session", "EXP per hour", "time to level", "mesos per hour"))]  # noqa: E731
    seen = game.away(gone).without_a_picture(900)
    first, lines = seen[0]
    assert not {NONE, "0"} & {value["text"] for value in first.numbers} and ", level in " in first.last
    assert len(per_hour(lines)) == 4 and not any(line.endswith(" -") for line in per_hour(lines))
    for card, now in seen:
        assert (card.top, card.numbers, card.last, per_hour(now)) == (first.top, first.numbers, first.last, per_hour(lines))
    stood = game.tracker._found
    game.back(back).picture().card()
    now = game.tracker._found
    assert (now.exp, now.mesos, now.to_level) == pytest.approx((stood.exp, stood.mesos, stood.to_level), rel=0.005)  # they go on from there


def test_a_session_that_goes_on_while_the_game_is_away_has_its_rates_too(game):
    asked_no_more(game.press("Start session")).gain(1000, 100).far(300).gain(100_000, 5_000).play(20)
    before, _ = game.away().without_a_picture(5)[-1]
    game.press("Pause").without_a_picture(60)
    game.press("Resume")
    assert {tuple(value["text"] for value in card.numbers) for card, _ in game.without_a_picture(700)} == {tuple(value["text"] for value in before.numbers)}


def test_the_numbers_are_right_at_once_when_the_game_goes_away_and_when_it_is_back(game):
    asked_no_more(game.press("Start session")).gain(1000, 100).play(20).gain(1000, 100).play(25)
    now = lambda card: [value["text"] for value in card.numbers]  # noqa: E731
    shown = now(game.card())
    assert now(game.gain(50_000, 500).card()) == shown  # not yet
    gone = now(game.away().without_a_picture(0.5)[0][0])
    assert gone != shown
    game.back().gain(50_000, 500)
    assert now(game.card()) != gone


def test_the_average_leaves_out_the_time_in_which_the_game_was_minimised(game):
    asked_no_more(game.press("Start session")).gain(1000, 100).far(1200).gain(99_000, 9_900)
    game.away().without_a_picture(1800)
    game.back().far(600)
    card = game.card()  # 30 minutes of play: twice what was gained, for an hour
    assert card.top == "[Pause][End]  running, 30 min"
    assert [value["note"] for value in card.numbers] == ["200K over the session", "20.0K over the session"]


# What the tracker remembers (criterion 14)

def _a_whole_session(folder, asked):
    """A session with an inventory shown, a level unread and a death: the panel at each drawing, and the two files as they were at the end."""
    folder.mkdir()
    game, seen, files = Playing(folder), [], []  # `files`: what current.json held after each drawing
    rows = game.tracker.rows

    def both(state, settings):
        given = rows(state, settings)
        seen.append((state.time, [row.message() for row in given], game.tracker.data()))
        if asked:
            for part in game.tracker.overview(state):
                part.message()
        kept = folder / "current.json"
        files.append(kept.read_bytes() if kept.exists() else None)
        return given

    game.tracker.rows = both
    game.bags.update(equip=things(p0=("Boots", 1)), use=things(p0=("Potion", 100)), etc=things(p0=("Leaf", 7)))
    game.play(1.0).press("Start session").play(5)
    game.show("equip").show("use").show("etc").close().gain(5000, 300).message("Leaf", times=4).play(20)
    game.without_the_level(WAIT + 4).play(2)
    game.tell("exp_progress", amount=-700, across_gap=False).tell("died").picture()
    game.play(40).play(2.0, shop="shop").play(STILL_OPEN + 1).press("Pause").play(5).press("Resume").play(ASK_FOR + 10)
    game.gain(900, 10).play(30).show("equip").show("use").show("etc").press("End").play(3)
    game.show("equip").show("use").show("etc").play(5)
    game.press("Clear").play(2)
    return seen, files, (folder / "sessions.jsonl").read_bytes()


def test_the_panel_and_the_files_are_the_same_whether_the_card_is_asked_or_not(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "_date", lambda: "2026-12-24T12:00:00+01:00")
    without, asked = _a_whole_session(tmp_path / "without", False), _a_whole_session(tmp_path / "asked", True)
    texts = json.dumps(without[0], ensure_ascii=False)
    for said in (main.WAITS, "lost 700", main.ASKS_AGAIN, "once more, or click", "at least"):  # all of it did happen
        assert said in texts, said
    assert asked == without


# After an error (criterion 16)

def test_after_an_error_in_the_panel_the_card_shows_no_figure(game, monkeypatch, capsys):
    game.press("Start session").gain(5000, 300)
    assert game.card().exp["number"] == 5000
    monkeypatch.setattr(game.tracker, "_level_unread", lambda *given: 1 / 0)
    message = game.plugin.drawing(game.state())
    assert message["overview"] == message["panel"] == [{"parts": [{"text": "ZeroDivisionError: division by zero"}], "colour": "#ff5050"}]


# How often it changes (criteria 17 and 18)

def test_the_numbers_per_hour_change_in_at_most_six_drawings_of_a_minute_and_what_was_gained_at_once(tmp_path):
    game = Playing(tmp_path, every=0.25).play(1.0)
    game.exp = 1_000_000
    asked_no_more(game.press("Start session"))
    begun, last, changes, levels = game.time, None, [0] * 25, 0
    for drawing in range(1, 25 * 60 * 4):
        if drawing % 8 == 0:
            game.tell("exp_progress", amount=523 + drawing % 7, across_gap=False).tell("mesos_gained", amount=41 + drawing % 5)
        game.picture()
        card, session = game.card(), game.tracker.session
        assert (card.exp["number"], card.mesos["number"]) == (session.exp, session.mesos)
        level = card.last.partition(", level in ")[2]
        levels += bool(level)
        numbers = [(value["text"], value["note"], value.get("hint")) for value in card.numbers], level
        if last is not None and numbers != last:
            changes[int((game.time - begun) // 60)] += 1
        last = numbers
    assert max(changes) <= 6 and min(changes[1:]) >= 5 and levels > 5000


def test_the_numbers_per_hour_are_made_anew_every_ten_seconds(tmp_path):
    game = Playing(tmp_path, every=0.25).play(1.0)
    asked_no_more(game.press("Start session")).gain(1000, 100).play(60)
    last, changed = game.card().numbers, []
    for _ in range(4 * 60):
        if (numbers := game.gain(5000, 500).card().numbers) != last:
            changed.append(game.time)
            last = numbers
    gaps = [after - before for before, after in zip(changed, changed[1:])]
    assert len(gaps) == 5 and all(9.9 < gap < 10.3 for gap in gaps), gaps  # 10 seconds, or one drawing more


def test_each_click_shows_in_every_part_at_once(game):
    asked_no_more(game.press("Start session")).gain(1000, 10).play(45)
    now = lambda: [value["text"] for value in game.card().numbers] + [game.card().exp_rate["note"]]  # noqa: E731
    shown = now()
    assert NONE not in shown
    game.gain(50_000, 500).play(1.0)
    assert now() == shown  # not yet
    game.press("Pause")
    paused = now()
    assert paused != shown and game.card().top.startswith("[Resume]")
    game.press("Resume")
    resumed = now()
    game.gain(50_000, 500).play(1.0)
    assert now() == resumed
    game.press("End")
    assert now() != resumed and game.card().top.startswith("[Start session][Clear]")
    game.press("Start session")
    card = game.card()
    assert card.exp["number"] == 0 and now() == [NONE, NONE, EMPTY] and card.top == "[Pause][End]  running, 0 min"
    assert game.press("End").press("Clear").card().exp["text"] == NONE


@pytest.mark.parametrize("hours, there", [(9.9, True), (10.1, False)])
def test_the_time_to_the_next_level_stands_there_below_ten_hours(game, hours, there):
    asked_no_more(game.press("Start session")).gain(1).far(600).gain(100_000)
    rate = game.tracker.session.exp_rate.per_hour(game.time + 0.05)
    game.exp, game.values["exp_percent"] = 100_000, Value(100 * 100_000 / (100_000 + hours * rate), game.time, True)
    game.play(NEW_NUMBERS + 1)
    last = game.card().last
    assert last.startswith("0 items gained") and (", level in 9 h 5" in last or ", level in 10 h" in last) is there, last
    assert FAR == 36_000 and any(line.startswith("time to level           ") for line in game.lines())  # the panel says it always


# The kept states

def _farmed(folder, seconds=5041, early=False, lost=0):
    """A session that has run so many seconds, by default 1 h 24 min, and whose last 10 minutes went better than the rest; with `early` nothing was gained in them."""
    game = Playing(folder).play(1.0)
    game.exp, game.values["exp_percent"] = 244_913, Value(15.0, game.time, True)
    game.press("Start session").show("etc").close()
    game.press("Not now").gain(1_111_258, 433_207).message("Leaf", count=137).play(1.0)
    if lost:
        game.tell("exp_progress", amount=-lost, across_gap=False).tell("died").picture()
    game.far(seconds - (900 if early else 300)).gain(173_052, 53_013)
    return game.far(seconds - game.tracker.session.length(game.time))


def failed_drawing(overview):
    """What the kit sends for a card after an error in the plugin's draw function."""
    def fails(state):
        raise ValueError("an example")

    plugin = Plugin()
    plugin.draw(fails)
    plugin.overview(overview)
    with contextlib.redirect_stderr(io.StringIO()):
        return list(Drawing.of(plugin.drawing(None)).overview)


def drawn(folder):
    """The card in every state, as the view holds it, for tests/data/overview-cards.json. `folder` is a new and empty one."""
    def in_new(name):
        (folder / name).mkdir()
        return folder / name

    def shown_all(game):
        return game.show("equip").show("use").show("etc").close()

    away = _farmed(in_new("away"))
    away.settings = {}
    games = {
        "running": _farmed(in_new("running")),
        "nothing gained for 10 minutes": _farmed(in_new("nothing"), early=True),
        "just started, asks for the inventory": Playing(in_new("started")).play(1.0).press("Start session").gain(820, 1310).play(5),
        "asks again, after a shop": _farmed(in_new("shop")).play(2.0, shop="shop").play(STILL_OPEN + 1),
        "asks once more, after the end": shown_all(_farmed(in_new("once more"), 7381)).press("End"),
        "the level not read": _farmed(in_new("level")).without_the_level(WAIT + 1),
        "paused": _farmed(in_new("paused")).press("Pause"),
        "the player is away": away.play(130),
        "kept from before": _farmed(in_new("kept")).again(folder / "kept"),
        "ended, EXP lost": _farmed(in_new("lost"), 7381, lost=14_200).press("End").press("Finish"),
        "no session": Playing(in_new("none")).play(1.0),
    }
    return {name: game.parts() for name, game in games.items()} | {"the drawing failed": failed_drawing(games["running"].tracker.overview)}


def test_the_kept_states_are_what_they_are_called(tmp_path):
    found = {name: [words(part) if part["type"] == "row" else figure(part["value"]) for part in parts] for name, parts in drawn(tmp_path).items()}
    exp, mesos = (1_284_310, None, EMPTY), (486_220, None, EMPTY)
    rates = ("1.04M", "last 10 min", "917K over the session"), ("318K", "last 10 min", "347K over the session")
    assert found["running"] == ["[Pause][End]  running, 1 h 24 min", exp, rates[0], mesos, rates[1], "at least 137 items gained, level in 1 h 20 min"]
    assert found["nothing gained for 10 minutes"][2] == ("0", "last 10 min", "917K over the session") and found["nothing gained for 10 minutes"][5] == "at least 137 items gained"
    assert [found[name][5] for name in ("just started, asks for the inventory", "asks again, after a shop", "asks once more, after the end")] == [
        FIRST, AGAIN, "Show equip, use and etc once more, or click [Finish]"]
    assert found["the level not read"][1] == (1_284_310, None, main.WAITS) and found["paused"][0] == "[Resume][End]  paused, 1 h 24 min"
    waits = found["the player is away"]
    assert waits[0] == "[Pause][End]  waits, 1 h 24 min" and waits[5] == "You seem to be away. The last 2 min do not count. It goes on by itself."
    assert waits[1:5] == found["running"][1:5]  # its figures stand still
    assert found["kept from before"][2] == (NONE, "last 10 min", "917K over the session") and found["ended, EXP lost"][1] == (1_284_310, None, "lost 14,200")
    assert found["no session"][0] == "[Start session]  no session" and len(found["the drawing failed"]) == 1

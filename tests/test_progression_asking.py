"""When the Progression Tracker asks for the inventory, how the line goes, and the wait for the bag after End, through `Tracker` with states and events."""

from __future__ import annotations

import io
import json
import re

import pytest

from leafpeek.plugins.progression_tracker import main
from leafpeek.plugins.progression_tracker.bag import END, TOP
from leafpeek.plugins.progression_tracker.looks import STILL_OPEN
from leafpeek.plugins.progression_tracker.main import ASK_FOR, LATE, WAIT_FOR
from shown_bag import Game, things

CAP, POTION, BOOTS = "Horny Mushroom Cap", "Blue Potion", "Bronze Aroa Boots"
FIRST = "Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell."
AGAIN = "Show equip, use and etc again, so that new drops are checked"


@pytest.fixture(params=[True, False], ids=["events first", "state first"])
def game(request, tmp_path):
    game = Game(tmp_path, request.param)
    game.bags["etc"] = things(p0=(CAP, 5), p3=("Leaf", 7))
    game.bags["use"] = things(p0=(POTION, 100))
    game.bags["equip"] = things(p0=(BOOTS, 1))
    return game.play(1.0)


def caps(game, count):
    game.bags["etc"] = things(p0=(CAP, count), p3=("Leaf", 7))
    return game


def asked(game):
    """The line that asks and what stands with it, or nothing."""
    return [line for line in game.lines()[1:] if re.match(r"(Open your|Show |seen: |Not now)", line)]


def show_all(game):
    return game.show("equip").show("use").show("etc")


def ended(folder):
    path = folder / "sessions.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


# After Start


def test_it_asks_after_start_and_says_what_was_seen(game):
    assert asked(game) == []
    assert asked(game.press("Start session")) == [FIRST, "Not now"]
    assert asked(game.show("equip")) == [FIRST, "seen: equip   Not now"]
    assert asked(game.show("use", part=TOP)) == [FIRST, "seen: equip, use (not its end)   Not now"]
    assert asked(game.show("use", part=END)) == [FIRST, "seen: equip, use   Not now"]
    assert asked(game.show("etc", part=90)) == [FIRST, "seen: equip, use, etc (only a part)   Not now"]
    assert asked(game.show("etc")) == []
    assert asked(game.close(60)) == []


def test_the_line_stands_under_the_buttons_and_is_never_cut(game):
    rows = game.press("Start session").rows()
    assert rows[1].parts == (FIRST,) and rows[1].wrap


@pytest.mark.parametrize("text_size", [1, 1.5])
def test_the_overlay_shows_every_word_of_the_lines(game, text_size):
    from leafpeek.host.overlay_layout import Sizes
    from test_overlay_layout import card, drawn, texts

    def words():
        sizes = Sizes(1, text_size)
        return " ".join(" ".join(texts(drawn(card([row.message() for row in game.rows()], sizes), sizes)[0])).split())

    game.press("Start session")
    assert FIRST in words()
    show_all(game).close().press("Pause").press("Resume")
    assert AGAIN in words()
    show_all(game).press("End")
    assert "Show equip, use and etc once more, or click Finish" in words()


def test_not_now_holds(game):
    assert asked(game.press("Start session").press("Not now")) == []
    assert asked(game.show("equip").close(60)) == []


def test_it_goes_after_five_minutes(game):
    assert asked(game.press("Start session").close(ASK_FOR - 5)) == [FIRST, "Not now"]
    assert asked(game.play(10)) == [] and ASK_FOR == 300


def test_it_does_not_ask_while_paused_or_ended(game):
    assert asked(game.press("Start session").press("Pause")) == []
    assert asked(game.press("End")) == []


def test_everything_else_is_there_while_it_asks(game):
    """The line only stands before what the session shows."""
    game.press("Start session").message(CAP).play(1.0)
    lines = game.lines()
    game.press("Not now")
    assert [line for line in lines if line not in (FIRST, "Not now")] == game.lines()


# After a shop, a pause and another character


@pytest.mark.parametrize("shop", ["shop", "player_shop"])
def test_it_asks_again_after_a_shop_and_not_in_it(game, shop):
    show_all(game.press("Start session"))
    assert asked(game) == [] == asked(game.show("etc", 3.0, shop=shop))
    assert asked(game.show("etc", STILL_OPEN - 0.5)) == []  # nothing is compared yet
    assert asked(game.close(1.0)) == [AGAIN, "Not now"]
    assert asked(game.show("equip")) == [AGAIN, "seen: equip   Not now"]
    assert asked(game.press("Not now")) == [] == asked(game.close(60))
    assert asked(game.play(2.0, shop=shop).play(STILL_OPEN + 1)) == [AGAIN, "Not now"]


def test_the_five_minutes_begin_after_the_shop(game):
    show_all(game.press("Start session")).close(1).play(ASK_FOR + 20, shop="shop").play(STILL_OPEN + 1)
    assert asked(game) == [AGAIN, "Not now"]
    assert asked(game.play(ASK_FOR)) == []


def test_after_a_shop_it_asks_as_at_first_when_nothing_was_ever_shown(game):
    game.press("Start session").play(ASK_FOR + 1)
    assert asked(game) == [] and asked(game.play(2.0, shop="shop").play(STILL_OPEN + 1)) == [FIRST, "Not now"]


def later(game, what):
    """What makes the tracker ask again."""
    if what == "shop":
        return game.play(2.0, shop="shop").play(STILL_OPEN + 1)
    if what == "Resume":
        return game.press("Pause").play(1.0).press("Resume")
    for kind in ("game_window_lost", "game_window_found", "stint_started"):  # after a lost window it is another stint
        game.tell(kind, size=(1, 1)).play(5.0)
    return game


@pytest.mark.parametrize("what", ["shop", "Resume", "a lost window"])
def test_who_never_shows_their_bag_is_asked_once(game, what):
    game.press("Start session").press("Not now")
    assert asked(later(game, what)) == [] == asked(later(game, what))
    game.press("End").play(LATE + 1).press("Start session")
    assert asked(game) == [FIRST, "Not now"]  # another session


@pytest.mark.parametrize("what", ["shop", "Resume", "a lost window"])
def test_not_now_after_a_tab_was_shown_holds_until_the_next_time(game, what):
    game.press("Start session").show("etc").close().press("Not now")
    assert asked(game) == [] and asked(later(game, what)) == [AGAIN, "Not now"]


def test_who_shows_their_bag_after_not_now_is_asked_again(game):
    game.press("Start session").press("Not now").show("etc").close()
    assert asked(game) == [] and asked(later(game, "shop")) == [AGAIN, "Not now"]


# Pictures from a browser, of which no inventory can be read at the interface's normal size


def test_it_does_not_ask_where_no_inventory_can_be_read(tmp_path, monkeypatch):
    """Inside the page. The scale is 1 until the game was found, too."""
    monkeypatch.setattr(main.sys, "platform", "emscripten")
    game = Game(tmp_path)
    game.scale = 1
    assert asked(game.press("Start session").play(5)) == []
    game.scale = 2
    assert asked(game) == [FIRST, "Not now"]


def test_browser_app_does_not_ask_there_either(tmp_path):
    """The folder is the one that the host of `leafpeek browser-app` gives the plugin."""
    from leafpeek.tools import browser_app

    host = browser_app.host_for(tmp_path, tmp_path, "127.0.0.1:1")
    try:
        folder = host.folder / "plugin-data" / "progression_tracker"
        folder.mkdir(parents=True, exist_ok=True)
        game = Game(folder)
    finally:
        host.stop()
    game.scale = 1
    assert asked(game.press("Start session")) == []


def test_leafpeeks_own_capture_reads_the_inventory_at_normal_size(game):
    game.scale = 1
    assert asked(game.press("Start session")) == [FIRST, "Not now"]


def test_it_asks_again_after_resume(game):
    show_all(game.press("Start session")).close().press("Pause").press("Resume")
    assert asked(game) == [AGAIN, "Not now"]
    assert asked(show_all(game)) == []


def test_it_asks_again_for_another_character(game):
    show_all(game.press("Start session")).close().tell("stint_started", size=(1, 1)).play(1.0)
    assert asked(game) == [AGAIN, "Not now"]


# The wait at End


def test_at_end_it_asks_for_the_tabs_that_were_seen_and_takes_what_they_show(game, tmp_path):
    game.press("Start session").show("use").show("etc").close(60).message(CAP, times=2).play(1.0).press("End")
    assert asked(game) == ["Show use and etc once more, or click Finish"]
    caps(game, 15).play(5)
    assert asked(game.show("etc", 1.5)) == ["Show use once more, or click Finish"]
    assert ended(tmp_path) == []
    assert asked(game.show("use", 1.5)) == [] and "ended" in game.text()
    (session,) = ended(tmp_path)
    assert session["items"][0]["count"] == 10 and not (tmp_path / "current.json").exists()
    assert f"{CAP}: 10 (checked in your bag)" in game.lines()


def test_a_session_without_a_look_ends_as_before(game, tmp_path):
    game.press("Start session").message(CAP).play(5).press("End")
    assert asked(game) == [] and ended(tmp_path) == []
    game.play(LATE)
    assert [s["items"][0]["count"] for s in ended(tmp_path)] == [1]


def test_a_tab_seen_only_before_a_shop_is_not_asked_for(game, tmp_path):
    """A look at it now would be a first one."""
    show_all(game.press("Start session")).play(2.0, shop="shop").play(STILL_OPEN + 1).show("etc").close().press("End")
    assert asked(game) == ["Show etc once more, or click Finish"]


def test_after_a_pause_there_is_nothing_to_ask_for(game, tmp_path):
    show_all(game.press("Start session")).press("Pause").press("End")
    assert asked(game) == [] and len(ended(game.play(LATE + 0.5) and tmp_path)) == 1


def test_finish_ends_the_wait(game, tmp_path):
    game.press("Start session").show("etc").close(20).press("End").play(10)
    assert ended(tmp_path) == []
    assert asked(game.press("Finish")) == [] and len(ended(tmp_path)) == 1
    caps(game, 50).show("etc")
    assert CAP not in game.text()  # the session is saved: what is shown now is not in it


def test_finish_right_after_the_click_still_waits_for_late_messages(game, tmp_path):
    game.press("Start session").show("etc").close(20).press("End").press("Finish")
    assert asked(game) == [] and ended(tmp_path) == []
    game.play(LATE + 0.5)
    assert len(ended(tmp_path)) == 1


def test_the_wait_ends_after_a_minute(game, tmp_path):
    game.press("Start session").show("etc").close(20).press("End").play(WAIT_FOR - 1)
    assert WAIT_FOR == 60 and asked(game) and ended(tmp_path) == []
    assert asked(game.play(2)) == [] and len(ended(tmp_path)) == 1


def test_a_larger_tab_is_seen_once_more_when_the_same_ends_are(game, tmp_path):
    game.press("Start session").show("etc", part=TOP).show("etc", part=END).close(20).press("End")
    assert asked(game.show("etc", part=TOP)) == ["Show etc once more, or click Finish"]
    assert asked(game.show("etc", part=90)) == ["Show etc once more, or click Finish"]
    assert asked(game.show("etc", part=END)) == []


def test_a_tab_of_which_one_end_was_seen_waits_for_that_end(game, tmp_path):
    game.press("Start session").show("etc", part=TOP).close(20).press("End")
    assert asked(game.show("etc", part=TOP)) == []


def test_a_tab_seen_only_in_its_middle_is_not_asked_for(game):
    assert asked(game.press("Start session").show("etc", part=90).close(20).press("End")) == []


@pytest.mark.parametrize("before, after", [((TOP, END), ("whole",)), (("whole",), (TOP, END))])
def test_a_tab_whose_size_changed_is_seen_all_the_same(game, before, after):
    game.press("Start session")
    for part in before:
        game.show("etc", part=part)
    game.close(20).press("End")
    for part in after:
        assert asked(game) != []
        game.show("etc", part=part)
    assert asked(game) == []


def test_another_character_just_after_the_click(tmp_path):
    game = Game(tmp_path, every=0.125)
    caps(game, 5).press("Start session").show("etc").close(20).press("End").tell("stint_started", size=(1, 1)).play(0.25)
    caps(game, 50).show("etc", 0.25).close(0.125)
    caps(game, 60).show("etc", 2.0)
    assert ended(tmp_path)[0]["items"] == []


def test_a_tab_that_is_open_at_the_click_needs_no_showing(game, tmp_path):
    game.press("Start session").show("etc", 20)
    caps(game, 6).press("End").play(LATE + 0.5)
    (session,) = ended(tmp_path)
    assert [(i["name"], i["count"]) for i in session["items"]] == [(CAP, 1)]


def test_events_after_the_click_do_not_count_and_the_bag_does(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP).play(1.0).press("End").play(3)
    game.message(CAP).message(POTION, tab="use").tell("mesos_gained", amount=50).play(1.0)
    assert game.tracker.session.items == {CAP: 1} and game.tracker.session.mesos == 0
    caps(game, 7).show("etc")
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 2)]


def test_a_gain_from_before_the_click_that_is_told_after_it(game, tmp_path):
    game.press("Start session").show("etc").close(20).press("End")
    game.tracker.add(main.Event("item_gained", 1, game.time - 0.1, 1, {"item": CAP, "count": 1, "category": "Etc", "id": None}))
    caps(game, 6).show("etc").play(3)
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 1)]


def test_another_character_ends_the_wait_before_its_bag_counts(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP, times=2).play(1.0).press("End").play(5)
    caps(game, 90).tell("stint_started", size=(1, 1)).play(0.5)
    assert asked(game.show("etc")) == []
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 2)]


def test_a_shop_ends_the_wait(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP, times=2).play(1.0).press("End").play(5)
    assert asked(caps(game, 1).show("etc", 1.0, shop="shop")) == []
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 2)]


@pytest.mark.parametrize("how", ["Start session", "Clear", "close"])
def test_what_writes_at_once_in_the_wait(game, tmp_path, how):
    game.press("Start session").show("etc").close(20).press("End")
    game.tracker.close() if how == "close" else game.press(how)
    assert len(ended(tmp_path)) == 1 and not (tmp_path / "current.json").exists()
    assert how == "close" or not any("once more" in line for line in game.lines())


def test_a_session_that_cannot_be_saved_after_the_wait_is_tried_again(game, tmp_path):
    (tmp_path / "sessions.jsonl").mkdir()  # in the file's place, like a disk that is full
    game.press("Start session").show("etc").close(20).press("End").press("Finish").play(LATE + 1)
    assert "could not save" in game.text() and asked(game) == []
    (tmp_path / "sessions.jsonl").rmdir()
    game.play(main.SAVE_EVERY + 1)
    assert len(ended(tmp_path)) == 1 and "could not save" not in game.text()


# A crash in the wait


def crashed(game, tmp_path):
    """The session after End, with nothing written but what the wait writes itself, and the plugin started anew."""
    game.press("Start session").show("etc").close(20).message(CAP, times=2).play(1.0).press("End")
    clicked = json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))["ended"]
    caps(game, 12).show("etc", 1.0, covered=range(3, 30)).play(main.SAVE_EVERY + 1)
    return clicked, Game(tmp_path, time=5000.0)


def test_a_crash_in_the_wait_leaves_an_ended_session(game, tmp_path):
    clicked, again = crashed(game, tmp_path)
    (session,) = ended(tmp_path)
    assert session["ended"] == clicked and session["items"][0]["count"] == 2
    assert again.lines() == ["Start session"] and not (tmp_path / "current.json").exists()
    assert len(ended(tmp_path)) == 1 and Game(tmp_path).lines() == ["Start session"]


def test_a_crash_in_the_wait_of_a_second_session(game, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "_date", (f"2026-12-24T20:00:{second:02}+00:00" for second in range(60)).__next__)  # both are over within one second here
    game.press("Start session").message(CAP).play(1.0).press("End").play(LATE + 1).press("Start session").show("etc").message(CAP, times=2).play(1.0).press("End")
    assert Game(tmp_path).lines() == ["Start session"]
    assert [session["items"][0]["count"] for session in ended(tmp_path)] == [1, 2]


def test_a_crash_between_the_two_files_writes_no_second_line(game, tmp_path):
    game.press("Start session").show("etc").close(20).press("End")
    left = (tmp_path / "current.json").read_bytes()
    game.press("Finish").play(LATE + 1)
    (tmp_path / "current.json").write_bytes(left)
    assert Game(tmp_path).lines() == ["Start session"]
    assert len(ended(tmp_path)) == 1 and not (tmp_path / "current.json").exists()


def dated(monkeypatch, *dates):
    monkeypatch.setattr(main, "_date", iter(dates).__next__)


def test_the_end_in_the_file_is_the_time_of_the_click(game, tmp_path, monkeypatch):
    """Not that of writing, up to a minute later."""
    dated(monkeypatch, "Start", "the click", "later")
    game.press("Start session").show("etc").close(20).press("End").play(30)
    monkeypatch.setattr(main, "_date", lambda: "later")
    game.press("Finish").play(1.0)
    assert [(session["started"], session["ended"]) for session in ended(tmp_path)] == [("Start", "the click")]


@pytest.mark.parametrize("dates", [("one start", "one end", "one start", "another end"), ("one start", "one end", "another start", "one end")])
def test_two_sessions_that_began_or_ended_in_one_second_are_two(game, tmp_path, monkeypatch, dates):
    """The one before is in the file; the second one ended in a crash."""
    dated(monkeypatch, *dates, "when it was loaded")
    game.press("Start session").message(CAP).play(1.0).press("End").play(LATE + 1)
    game.press("Start session").show("etc").message(CAP, times=2).play(1.0).press("End")
    assert Game(tmp_path).lines() == ["Start session"]
    assert [(session["started"], session["ended"], session["items"][0]["count"]) for session in ended(tmp_path)] == [(*dates[:2], 1), (*dates[2:], 2)]


# A line that was only half written


HALF = '{"started": "2026-12-24T20:00:00+00:00", "seconds": 60, "exp'


def test_after_a_half_written_line_the_next_session_has_its_own(game, tmp_path):
    """The computer stopped while the line before was written."""
    (tmp_path / "sessions.jsonl").write_text('{"started": "a"}\n' + HALF, encoding="utf-8")
    for count in (1, 2):
        game.press("Start session").message(CAP, times=count).play(1.0).press("End").play(LATE + 1)
    first, half, *lines = (tmp_path / "sessions.jsonl").read_text(encoding="utf-8").split("\n")
    assert (first, half) == ('{"started": "a"}', HALF) and lines.pop() == ""
    assert [json.loads(line)["items"][0]["count"] for line in lines] == [1, 2] and not (tmp_path / "current.json").exists()


def test_the_session_whose_line_was_half_written_is_written_again(game, tmp_path):
    """Its kept copy is still there then."""
    game.press("Start session").message(CAP).play(1.0).press("End")
    (tmp_path / "sessions.jsonl").write_text(HALF, encoding="utf-8")
    assert Game(tmp_path).lines() == ["Start session"]
    half, line, end = (tmp_path / "sessions.jsonl").read_text(encoding="utf-8").split("\n")
    assert half == HALF and json.loads(line)["items"][0]["count"] == 1 and end == ""


def test_a_whole_line_whose_end_is_missing_is_not_written_again(game, tmp_path):
    game.press("Start session").message(CAP).play(1.0).press("End")
    (tmp_path / "sessions.jsonl").write_bytes((tmp_path / "current.json").read_bytes())
    assert Game(tmp_path).lines() == ["Start session"] and len(ended(tmp_path)) == 1 and not (tmp_path / "current.json").exists()


def test_what_a_full_disk_took_of_a_line_is_cut_off_again(game, tmp_path, monkeypatch):
    class Full(io.FileIO):
        def write(self, data):
            return super().write(data[:20])

    game.press("Start session").message(CAP).play(1.0).press("End").play(LATE + 1)
    whole = (tmp_path / "sessions.jsonl").read_bytes()
    monkeypatch.setattr(main, "open", lambda path, mode, buffering: Full(path, mode.replace("b", "")), raising=False)
    game.press("Start session").message(CAP, times=2).play(1.0).press("End").play(LATE + 1)
    assert "could not save the session: the disk is full" in game.text() and (tmp_path / "sessions.jsonl").read_bytes() == whole
    monkeypatch.undo()
    game.play(main.SAVE_EVERY + 1)
    assert [session["items"][0]["count"] for session in ended(tmp_path)] == [1, 2]


def test_an_ended_session_that_cannot_be_written_at_the_start_is_not_lost(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP).play(1.0).press("End")
    (tmp_path / "sessions.jsonl").mkdir()
    again = Game(tmp_path, time=5000.0)
    assert "could not save" in again.text() and "ended" in again.text() and "Resume" not in again.text()
    (tmp_path / "sessions.jsonl").rmdir()
    again.play(main.SAVE_EVERY + 1)
    assert len(ended(tmp_path)) == 1


def test_a_kept_session_whose_end_is_no_text_is_set_aside(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps({"started": "x", "seconds": 1, "exp": 0, "exp_lost": 0, "mesos": 0, "items": [], "ended": 5}), encoding="utf-8")
    assert "current-damaged.json" in Game(tmp_path).tracker.notice


def test_what_the_bag_showed_in_the_wait_is_kept_too(game, tmp_path):
    game.press("Start session").show("use").show("etc").close(20).press("End")
    caps(game, 15).show("etc").close(main.SAVE_EVERY + 1)
    assert json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))["items"][0]["count"] == 10


# A resting hand at End


def test_a_hand_that_rests_over_the_open_tab_does_not_keep_it_from_being_seen(game, tmp_path):
    game.press("Start session").show("etc", 20).show("etc", 5, covered=[3, 12]).press("End")
    game.show("etc", 1.5, covered=[3, 12])
    assert asked(game) == []


def test_a_hand_that_rests_where_the_tab_is_opened_after_end(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP, times=2).play(1.0).press("End")
    assert asked(caps(game, 15).show("etc", 5.0, covered=[3])) == []
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 10)]

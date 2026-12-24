"""The Progression Tracker counts items from the game's messages and from the inventory that the player shows, through `Tracker` with states and events."""

from __future__ import annotations

import json

import pytest

from leafpeek.plugin import Event
from leafpeek.plugins.progression_tracker.bag import UNNAMED
from shown_bag import Game, things

CAP, POTION, BOOTS, SHELL = "Horny Mushroom Cap", "Blue Potion", "Bronze Aroa Boots", "Snail Shell"


@pytest.fixture(params=[True, False], ids=["events first", "state first"])
def game(request, tmp_path):
    """With 5 caps and some leaves in etc, 100 potions in use, and a pair of boots."""
    game = Game(tmp_path, request.param)
    game.bags["etc"] = things(p0=(CAP, 5), p3=("Leaf", 7), p4=("Tree Branch", 3))
    game.bags["use"] = things(p0=(POTION, 100), p1=("Red Potion", 40))
    game.bags["equip"] = things(p0=(BOOTS, 1))
    return game.play(1.0)


def put(game, tab, place, name, count):
    game.bags[tab][place] = things(p0=(name, count))[0]
    return game


def items(game):
    """The rows of items, without the row of the sum."""
    lines = game.lines()
    return lines[next(i for i, line in enumerate(lines) if line.startswith("items ")) + 1:]


def total(game):
    return next(line for line in game.lines() if line.startswith("items ")).removeprefix("items").strip()


def ended(folder):
    return [json.loads(line) for line in (folder / "sessions.jsonl").read_text(encoding="utf-8").splitlines()]


def kept(folder):
    return json.loads((folder / "current.json").read_text(encoding="utf-8"))


# The bag sets the messages right


@pytest.mark.parametrize("messages", [0, 12])
def test_the_bag_says_how_many_were_collected_whatever_the_messages_missed(game, messages):
    game.press("Start session").show("etc").close(30).message(CAP, times=messages).play(1.0)
    assert items(game) == ([f"{CAP}: at least 12"] if messages else [])
    put(game, "etc", 0, CAP, 25).show("etc").close()
    assert items(game) == [f"{CAP}: 20 (checked in your bag)"] and total(game) == "at least 20"  # use and equip were not shown
    game.play(3.0).message(CAP).play(1.0)
    assert items(game) == [f"{CAP}: at least 21"] and total(game) == "at least 21"
    assert game.tracker.session.items == {CAP: 21}


def test_potions_that_are_gained_and_used(game):
    game.press("Start session").show("use").close(30).message(POTION, tab="use", times=12)
    put(game, "use", 0, POTION, 62).play(1.0).show("use")
    assert items(game) == [f"{POTION}: at least 12 gained, at least 50 used or gone"] and total(game) == "at least 12"
    assert game.tracker.session.items == {POTION: 12}


def test_potions_that_were_only_used(game):
    game.press("Start session").show("use").close(30)
    put(game, "use", 1, "Red Potion", 30).show("use")
    assert items(game) == ["Red Potion: at least 10 used or gone"] and total(game) == "at least 0" and game.tracker.session.items == {}


def test_a_piece_of_equipment(game):
    game.press("Start session").show("equip").close(30)
    put(game, "equip", 1, "Forked Dagger", 1).show("equip")
    assert items(game) == ["Forked Dagger: at least 1"]


@pytest.mark.parametrize("after", [0.0, 0.5, 1.5])
def test_a_gain_counts_once_whenever_its_message_comes(game, after):
    game.press("Start session").show("etc", 4.0).message(CAP, after=after)
    put(game, "etc", 0, CAP, 6).show("etc", 4.0)
    assert game.tracker.session.items == {CAP: 1}
    assert game.close(10).show("etc").tracker.session.items == {CAP: 1}


def test_a_gain_told_before_the_look_that_shows_it_with_a_shop_between(game):
    game.press("Start session").show("etc", 4.0).message(CAP).close(3.0)
    put(game, "etc", 0, CAP, 0).bags["etc"].pop(0)  # sold
    game.play(10, shop="shop").close(10).show("etc", 4.0)
    assert game.tracker.session.items == {CAP: 1}


@pytest.mark.parametrize("late", [True, False])
def test_the_sum_is_the_least_where_the_tabs_were_first_seen_late_or_again_after_a_shop(game, late):
    """Nothing was told and nothing rose, but what dropped before is in the first look already."""
    def all_tabs():
        return game.show("etc").show("equip").show("use").close()

    game.press("Start session")
    if late:
        game.close(1200)
    else:
        assert total(all_tabs()) == "0"
        game.play(10, shop="shop").close(10)
    assert total(all_tabs()) == "at least 0"


def test_the_sum_is_the_least_unless_every_count_is_checked_and_every_tab_was_seen_whole(game):
    """Else something may have come that neither a message nor the bag told of."""
    game.press("Start session").show("etc").close(20)
    assert total(game) == "at least 0"
    put(game, "etc", 0, CAP, 25).show("etc").show("equip").show("use", part=15)
    assert items(game) == [f"{CAP}: 20 (checked in your bag)"] and total(game) == "at least 20"
    assert total(game.show("use")) == "20"
    assert total(game.message(BOOTS, tab="equip").play(1.0)) == "at least 21"


def test_a_session_in_which_no_tab_was_seen_keeps_its_rows(game):
    game.press("Start session").message(CAP, times=2).message(POTION, tab="use").message(SHELL, times=2).play(30)
    assert items(game) == [f"    2 × {CAP}", f"    2 × {SHELL}", f"    1 × {POTION}"] and total(game) == "5"
    assert list(game.tracker.session.items.items()) == [(CAP, 2), (POTION, 1), (SHELL, 2)]


def test_an_item_whose_tab_was_not_shown_is_the_least(game):
    game.press("Start session").show("etc").message(POTION, tab="use").message("Relaxer", tab="setup").play(1.0)
    assert items(game) == [f"{POTION}: at least 1", "Relaxer: at least 1"] and total(game) == "at least 2"


def test_things_without_a_name_are_told(game):
    game.bags["etc"] |= {8: UNNAMED, 9: UNNAMED, 10: UNNAMED, 11: UNNAMED}
    game.press("Start session").show("etc")
    assert "etc: 4 things have no name here, so their drops count only from messages" in game.lines()
    game.bags["etc"] |= {9: things(p0=("Leaf", 1))[0], 10: things(p0=("Leaf", 1))[0], 11: things(p0=("Leaf", 1))[0]}
    game.show("etc", 4.0)
    assert "etc: 1 thing has no name here, so its drops count only from messages" in game.lines()
    game.bags["use"][8] = UNNAMED
    game.show("use").close()
    assert "Things without a name here: use 1, etc 1. Their drops count only from messages" in game.lines()


# When comparing begins anew


def test_what_is_stored_during_a_pause_is_no_loss_and_no_gain(game):
    game.press("Start session").show("etc").close(20)
    put(game, "etc", 0, CAP, 9).show("etc").close().press("Pause")
    put(game, "etc", 0, CAP, 60).show("etc").close().press("Resume").show("etc").close(20)
    put(game, "etc", 0, CAP, 62).show("etc")
    assert items(game) == [f"{CAP}: at least 6"]


def test_the_mark_goes_at_once_with_a_pause_or_a_shop(game):
    game.press("Start session").show("etc").close(20)
    put(game, "etc", 0, CAP, 9).show("etc").close()
    assert items(game) == [f"{CAP}: 4 (checked in your bag)"]
    assert items(game.play(0.5, shop="shop")) == [f"{CAP}: at least 4"]


def test_a_gain_from_before_the_click_on_pause_that_is_told_after_it(game):
    game.press("Start session").show("etc").close(20).press("Pause")
    game.tracker.add(Event("item_gained", 1, game.time - 0.1, 1, {"item": CAP, "count": 1, "category": "Etc", "id": None}))
    assert game.tracker.session.items == {CAP: 1}


def test_the_bag_of_another_character_is_no_gain(game):
    game.press("Start session").show("etc").close(20).tell("stint_started", size=(1, 1)).play(1.0)
    put(game, "etc", 0, CAP, 80).show("etc").close(20)
    assert game.tracker.session.items == {}
    assert put(game, "etc", 0, CAP, 83).show("etc").tracker.session.items == {CAP: 3}


def test_the_larger_tab_of_another_character(game):
    """How far down its end lies is found anew."""
    names = [f"thing {i}" for i in range(45)]
    game.bags["etc"] = {i: things(p0=(name, 1))[0] for i, name in enumerate(names)}
    bag = game.press("Start session").show("etc", part=15).show("etc", part=166, down=2).tracker.session.bags["etc"]
    assert "whole" in bag.looked()
    game.tell("stint_started", size=(1, 1)).play(0.5).show("etc", part=15).show("etc", part=166, down=3)
    assert "whole" in bag.looked()


def test_things_that_only_the_bag_told_of_stand_in_the_order_of_their_names(game):
    game.press("Start session").show("etc").close(20)
    game.bags["etc"] |= {10 + i: things(p0=(f"thing {name}", 2))[0] for i, name in enumerate("febdca")}
    assert [row.split(":")[0] for row in items(game.show("etc"))] == [f"thing {name}" for name in "abcdef"]


@pytest.mark.parametrize("shop", ["shop", "player_shop"])
def test_what_is_bought_and_sold_is_no_gain_and_no_loss(game, shop):
    game.press("Start session").show("use").show("use", 3.0, shop=shop)
    put(game, "use", 0, POTION, 400).show("use", 3.0, shop=shop).show("use", 10.0)
    assert items(game) == []


def test_a_shop_that_was_open_during_the_pause_still_counts_as_open(game):
    game.press("Start session").press("Pause").show("use", 2.0, shop="shop").show("use", 0.5).press("Resume").show("use", 3.5)
    put(game, "use", 0, POTION, 400).show("use", 10.0)
    assert items(game) == []


# Pictures and messages that lack something


def test_without_the_part_in_sight_the_messages_count(game):
    game.press("Start session").show("etc", part=None).message(CAP).close()
    put(game, "etc", 0, CAP, 25).show("etc", part=None)
    assert items(game) == [f"    1 × {CAP}"]


def test_a_tracker_whose_first_picture_has_the_bag_open(tmp_path):
    game = Game(tmp_path)
    game.bags["etc"] = things(p0=(CAP, 5))
    game.show("etc", 0.5).press("Start session").show("etc", 3.0)
    assert put(game, "etc", 0, CAP, 9).show("etc", 1.0).tracker.session.items == {CAP: 4}


def test_a_message_without_a_category_counts_as_before(game):
    game.press("Start session").tell("item_gained", item="Opal Ore", count=2, id=None).play(1.0)
    assert items(game) == ["    2 × Opal Ore"] and game.tracker.session.to_json(game.time)["items"] == [{"name": "Opal Ore", "game_id": None, "count": 2}]


# Shortened names

FIRST, SECOND, SHORT = "Overall Armor DEX Scroll: Lesser", "Overall Armor DEF Scroll: Lesser", "Overall Armor DE..."


@pytest.mark.parametrize("told", ["before", "with", "after"])
def test_a_shortened_name_that_fits_one_thing_in_the_bag_is_that_thing(game, told):
    game.bags["use"][5] = things(p0=(FIRST, 2))[0]
    game.press("Start session").show("use").close(20)
    if told == "before":
        game.message(SHORT, tab="use", times=2)
    game.play(1.0)
    game.bags["use"][5] = things(p0=(FIRST, 4))[0]
    if told == "with":
        game.message(SHORT, tab="use", times=2)
    game.show("use", 1.0)
    if told == "after":
        game.message(SHORT, tab="use", times=2)
    game.show("use", 3.0).close(5)
    assert items(game) == [f"{FIRST}: at least 2"]
    assert game.message(SHORT, tab="use").play(1.0).tracker.session.items == {FIRST: 3}
    assert game.show("use").tracker.session.items == {FIRST: 3}


def test_a_shortened_name_that_fits_two_things_counts_only_what_the_bag_does_not_show(game):
    game.bags["use"] |= things(p5=(FIRST, 2), p6=(SECOND, 1))
    game.press("Start session").show("use").close(20).message(SHORT, tab="use", times=3).play(1.0)
    assert items(game) == [f"{SHORT}: at least 3"]
    game.bags["use"] |= things(p5=(FIRST, 3), p6=(SECOND, 2))
    game.show("use").close()
    assert game.tracker.session.items == {SHORT: 1, FIRST: 1, SECOND: 1}


def test_a_shortened_name_of_a_thing_that_is_new_to_the_bag(game):
    """Until the bag is shown again, only the other one is known."""
    game.bags["use"][5] = things(p0=(FIRST, 2))[0]
    game.press("Start session").show("use").close(20).message(SHORT, tab="use").play(1.0)
    game.bags["use"][6] = things(p0=(SECOND, 1))[0]
    game.show("use").close()
    assert game.tracker.session.items == {SECOND: 1}


def test_a_shortened_name_takes_the_mark_and_is_used_with_its_thing(game):
    name, short = "Dexterity Crystal", "Dexterity Cryst..."
    game.bags["etc"][5] = things(p0=(name, 2))[0]
    game.press("Start session").show("etc").close(20)
    game.bags["etc"][5] = things(p0=(name, 4))[0]
    game.show("etc").close(5)
    assert items(game) == [f"{name}: 2 (checked in your bag)"]
    assert items(game.message(short).play(1.0)) == [f"{name}: at least 3"]
    game.bags["use"][5] = things(p0=(FIRST, 10))[0]
    game.show("use").close(20).message(SHORT, tab="use", times=4)
    game.bags["use"][5] = things(p0=(FIRST, 9))[0]
    game.play(1.0).show("use")
    assert f"{FIRST}: at least 4 gained, at least 5 used or gone" in items(game)


# What is kept


def test_a_session_with_looks_is_kept_and_goes_on(game, tmp_path):
    game.press("Start session").show("etc").show("use").close(20).message(CAP, times=3, id=4000019).message(POTION, tab="use", times=2)
    put(game, "etc", 0, CAP, 15)
    put(game, "use", 0, POTION, 90).play(1.0).show("etc").show("use").close()
    game.tracker.close()
    wanted = [{"name": CAP, "game_id": 4000019, "count": 10, "tab": "etc", "used": 0, "by_messages": 3},
              {"name": POTION, "game_id": None, "count": 2, "tab": "use", "used": 12, "by_messages": 2}]
    assert kept(tmp_path)["items"] == wanted
    again = Game(tmp_path, game.events_first, time=5000.0)
    again.bags = game.bags
    assert again.tracker.session.to_json(0)["items"] == wanted
    assert items(again) == [f"{CAP}: at least 10", f"{POTION}: at least 2 gained, at least 12 used or gone"]
    put(again, "etc", 0, CAP, 50).press("Resume").show("etc").close(20)  # what came meanwhile is not compared
    put(again, "etc", 0, CAP, 54).show("etc").close()
    assert again.tracker.session.items == {CAP: 14, POTION: 2} and "checked in your bag" not in again.text()
    assert again.tracker.session.to_json(0)["items"][0] | {"game_id": 0} == {"name": CAP, "game_id": 0, "count": 14, "tab": "etc", "used": 0, "by_messages": 3}


def test_the_version_before_reads_every_count(game, tmp_path):
    """It takes the name, the count and the game's number of each item, with each name once."""
    game.press("Start session").show("etc").message("Leaf", tab="equip").message("Leaf", times=2).message(CAP).play(1.0).tracker.close()
    saved = kept(tmp_path)["items"]
    assert {i["name"]: i["count"] for i in saved} == {"Leaf": 3, CAP: 1} and len(saved) == 2
    assert Game(tmp_path).tracker.session.items == {"Leaf": 3, CAP: 1}


def test_one_name_in_two_tabs_is_two_things_once_a_tab_was_seen(game, tmp_path):
    game.press("Start session").show("etc").close(20).message("Leaf", tab="equip").message("Leaf", times=2)
    put(game, "etc", 3, "Leaf", 9).play(1.0).show("etc").close()
    wanted = ["Leaf (etc): 2 (checked in your bag)", "Leaf (equip): at least 1"]
    assert items(game) == wanted and total(game) == "at least 3"
    game.tracker.close()
    again = Game(tmp_path)
    assert items(again) == ["Leaf (etc): at least 2", "Leaf (equip): at least 1"]
    assert again.tracker.session.to_json(0)["items"] == kept(tmp_path)["items"]


OLD = {"started": "2026-12-10T10:00:00+00:00", "seconds": 60, "exp": 5, "exp_lost": 0, "mesos": 0,
       "items": [{"name": CAP, "game_id": 4000019, "count": 2}, {"name": "Leaf", "game_id": 4000011, "count": 7}]}


@pytest.fixture
def old(tmp_path):
    """A session of a version that did not keep the tabs. Leaf is a thing in etc and a hat."""
    (tmp_path / "current.json").write_text(json.dumps(OLD), encoding="utf-8")
    game = Game(tmp_path)
    game.bags["etc"] = things(p0=(CAP, 5), p3=("Leaf", 7))
    return game


def test_an_old_session_loads_and_is_saved_as_it_was(old):
    assert items(old) == ["    7 × Leaf", f"    2 × {CAP}"]
    assert sorted(old.tracker.session.to_json(0)["items"], key=str) == sorted(OLD["items"], key=str)


def test_an_old_item_gets_its_tab_from_the_table_or_from_a_message(old):
    old.press("Resume").show("etc").close(20)
    old.bags["etc"] = things(p0=(CAP, 8), p3=("Leaf", 9))
    old.show("etc").close(5)
    assert old.tracker.session.items == {CAP: 5, "Leaf": 9}
    assert items(old) == ["Leaf: at least 7", f"{CAP}: at least 5", "Leaf (etc): at least 2"]  # nobody knows yet whose the seven are
    old.message("Leaf").play(1.0)
    assert items(old) == ["Leaf: at least 10", f"{CAP}: at least 5"]


@pytest.mark.parametrize("change", [{"tab": 5}, {"used": "1"}, {"by_messages": 1.5}, {"used": True}, {"tabs": 5}, {"tabs": []}, {"tabs": [{"count": "1"}]}, {"tabs": [5]}])
def test_a_kept_session_with_a_wrong_new_value_is_set_aside(tmp_path, change):
    (tmp_path / "current.json").write_text(json.dumps(OLD | {"items": [OLD["items"][0] | change]}), encoding="utf-8")
    game = Game(tmp_path)
    assert game.tracker.session is None and "current-damaged.json" in game.tracker.notice


def test_an_item_of_an_unknown_tab_keeps_its_count(tmp_path):
    (tmp_path / "current.json").write_text(json.dumps(OLD | {"items": [OLD["items"][0] | {"tab": "pets"}]}), encoding="utf-8")
    assert Game(tmp_path).tracker.session.items == {CAP: 2}


def test_what_is_saved_stays_small(game, tmp_path):
    """No look and no message is saved, only the counts."""
    game.press("Start session").show("etc").close(1)
    for n in range(200):
        game.message(CAP).play(0.5)
    game.show("etc").tracker.pause()
    assert (tmp_path / "current.json").stat().st_size < 400


def test_an_ended_session_in_the_file_has_the_counts_of_the_bag(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP, times=2)
    put(game, "etc", 0, CAP, 15).play(1.0).show("etc").close().press("End")
    game.tracker.close()
    (session,) = ended(tmp_path)
    assert session["items"] == [{"name": CAP, "game_id": None, "count": 10, "tab": "etc", "used": 0, "by_messages": 2}]


# The game closed or hidden at any moment


def gone(game, seconds, kind):
    """The game's window is lost or minimised: nothing is in sight, no picture comes, and the host still draws."""
    game.tracker.add(Event(kind, 1, game.time, 1, {"reason": "minimized"}))
    tab, game.tab = game.tab, None
    game._read()
    for _ in range(round(seconds * 2)):
        game.time += 0.5
        state = game.state()
        game.tracker.rows(type(state)(state.time, state.values, {}, picture_time=None, new_picture_time=None))
    game.tab = tab
    game.tracker.add(Event({"game_window_lost": "game_window_found", "capture_paused": "capture_resumed"}[kind], 1, game.time, 1, {}))
    return game


@pytest.mark.parametrize("kind", ["game_window_lost", "capture_paused"])
@pytest.mark.parametrize("shown", [0.5, 1.0, 3.0])
def test_the_game_goes_away_while_the_bag_is_shown(game, kind, shown):
    game.press("Start session").show("etc", shown)
    gone(game, 90, kind).show("etc", 3.0)
    assert put(game, "etc", 0, CAP, 9).show("etc").tracker.session.items == {CAP: 4}


def test_the_game_goes_away_after_end(game, tmp_path):
    game.press("Start session").show("etc").close(20).message(CAP).play(1.0).press("End")
    gone(game, 61, "game_window_lost")
    assert [(i["name"], i["count"]) for i in ended(tmp_path)[0]["items"]] == [(CAP, 1)]

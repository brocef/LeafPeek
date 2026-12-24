"""A whole evening through the Progression Tracker, as a player has it, whose truth is known; and the made-up grinds of tests/made_up_grinds.py through the
tracker itself. Everything is drawn from fixed seeds."""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.plugins.progression_tracker.bag import EMPTY, END, SLOTS, TOP, UNNAMED, WHOLE, Bag, Thing
from made_up_grinds import ARROWS, ENDED, SCENES, grind
from shown_bag import SHOP, Game

CAP, SHELL, BRANCH, BOOTS, BLUE, ORANGE = "Horny Mushroom Cap", "Snail Shell", "Tree Branch", "Bronze Aroa Boots", "Blue Potion", "Orange Potion"
MISSED = 0.3  # the share of the messages that is never read, as measured on the owner's recordings


class Evening:
    """Etc and use have 40 places, equip has 30. Monsters attack all the time: in each picture something can be gained or drunk."""

    def __init__(self, folder, seed, events_first, shows, peace=False):
        """`shows`: whether the player shows the bag at all. `peace`: nothing comes and goes while they do."""
        self.draw, self.shows, self.peace = random.Random(seed), shows, peace
        self.game = game = Game(folder, events_first)
        game.bags["etc"] = {0: Thing(CAP, 60), 1: Thing(SHELL, 95), 12: Thing("Leaf", 7), 17: Thing("Firewood", 30), 24: Thing("Squishy Liquid", 9), 36: Thing("Pig's Ribbon", 14)}
        game.bags["use"] = {0: Thing(BLUE, 100), 1: Thing(BLUE, 80), 13: Thing("Red Potion", 40), 16: Thing("Antidote", 6), 27: Thing("Return Scroll - Nearest Town", 3)}
        game.bags["equip"] = {0: Thing("Forked Dagger", 1), 1: Thing("Red Hunter Hat", 1)}
        self.gained, self.used, self.read = Counter(), Counter(), Counter()
        self.too_high, self.before_the_shop = set(), {}
        self.game.play(1.0)

    def put(self, tab, name, count=1):
        bag = self.game.bags[tab]
        for _ in range(count):
            at = next((i for i, thing in sorted(bag.items()) if thing.name == name and tab != "equip" and thing.count < 100), None)
            if at is None:
                at = next(i for i in range(40) if i not in bag)
            bag[at] = Thing(name, bag[at].count + 1 if at in bag else 1)

    def take(self, tab, name, count=1):
        bag = self.game.bags[tab]
        at = max(i for i, thing in bag.items() if thing.name == name)
        bag[at] = Thing(name, bag[at].count - count)
        if not bag[at].count:
            del bag[at]

    def drop(self, tab, name):
        self.put(tab, name)
        self.gained[name] += 1
        if self.draw.random() >= MISSED:
            self.game.message(name, tab=tab, after=self.draw.random() ** 3 * 1.3)
            self.read[name] += 1

    def hunt(self, seconds):
        """Whatever is open meanwhile stays open."""
        for _ in range(round(seconds * 2)):
            for chance, tab, name in ((0.10, "etc", CAP), (0.08, "etc", SHELL), (0.015, "etc", BRANCH), (0.015, "use", BLUE), (0.01, "use", ORANGE), (0.002, "equip", BOOTS)):
                if self.draw.random() < chance:
                    self.drop(tab, name)
            if self.draw.random() < 0.05:
                self.take("use", BLUE)
                self.used[BLUE] += 1
            self.game.picture()
            self.too_high |= {name for name, count in self.game.tracker.session.items.items() if count > self.gained[name]}

    def look(self, *tabs):
        """The bag shown from top to end while the monsters go on."""
        if not self.shows:
            return self.hunt(8)
        for tab in tabs:
            for part, down in ((WHOLE, 0),) if tab == "equip" else ((TOP, 0), (90, 1), (END, 2)):
                self.game.tab, self.game.part, self.game.down = tab, part, down
                (self.game.play if self.peace else self.hunt)(0.5 if part == 90 else 1.5)
        self.game.tab = None
        return (self.game.play if self.peace else self.hunt)(0.5)

    def shop(self):
        """Every cap and shell is sold, and 100 potions are bought. The bag stands beside the shop."""
        game = self.game
        game.tab, game.part, game.down = "etc", TOP, 0
        game.play(3.0, shop="shop")
        for tab in ("etc", "use"):
            for i in [i for i, thing in game.bags[tab].items() if thing.name in (CAP, SHELL)]:
                del game.bags[tab][i]
                game.play(1.0, shop="shop")
        game.tab = "use"
        self.put("use", BLUE, 100)
        game.play(3.0, shop="shop")
        game.areas, game.tab = {}, None

    def play(self):
        game = self.game
        game.press("Start session")
        self.look("equip", "use", "etc")
        self.hunt(600)
        if self.shows:  # etc is looked at for two seconds
            game.tab, game.part, game.down = "etc", TOP, 0
        self.hunt(2)
        game.tab = None
        self.hunt(600)
        game.close(8)
        self.look("equip", "use", "etc")
        self.before_the_shop = {count.name: count for count in game.tracker.session.counts()}
        self.shop()
        game.close(20)  # the way back
        self.look("equip", "use", "etc")
        self.hunt(300)
        game.tell("exp_progress", amount=-120, across_gap=False).tell("died", exp_lost=120, across_gap=False).play(15)
        self.hunt(60)
        game.close(3).press("End")
        if self.shows:
            for tab in ("equip", "use", "etc"):
                for part, down in ((WHOLE, 0),) if tab == "equip" else ((TOP, 0), (90, 1), (END, 2)):
                    game.show(tab, 0.5 if part == 90 else 1.5, part, down)
        game.close(3)
        return self


def saved(folder):
    (line,) = (folder / "sessions.jsonl").read_text(encoding="utf-8").splitlines()
    return json.loads(line)


@pytest.mark.parametrize("events_first", [True, False], ids=["events first", "state first"])
@pytest.mark.parametrize("seed", range(4))
def test_an_evening_with_the_bag_shown(tmp_path, seed, events_first):
    evening = Evening(tmp_path, seed, events_first, shows=True).play()
    session = saved(tmp_path)
    counted = {item["name"]: item["count"] for item in session["items"]}
    told = {item["name"]: item["by_messages"] for item in session["items"]}
    for name in (CAP, SHELL, BRANCH, BOOTS):  # what is only collected; what came while the bag was first shown, or between it and the shop, can lack
        assert evening.gained[name] - 3 <= counted.get(name, 0) <= evening.gained[name], name
    for name in (BLUE, ORANGE):
        assert evening.read[name] <= counted.get(name, 0) <= evening.gained[name], name
    assert all(told[name] == evening.read[name] for name in told)
    (used,) = [item["used"] for item in session["items"] if item["name"] == BLUE]
    assert evening.used[BLUE] * 0.7 <= used <= evening.used[BLUE]
    assert not evening.too_high  # at no moment
    assert set(counted) == set(evening.gained)  # nothing that was bought or sold, and nothing of what lay in the bag
    assert session["exp_lost"] == 120 and not (tmp_path / "current.json").exists()


@pytest.mark.parametrize("seed", range(4))
def test_an_evening_in_which_nothing_comes_while_the_bag_is_shown(tmp_path, seed):
    """Every count of what is only collected is right to the last one, and the bag vouches for those of etc until the first sale."""
    evening = Evening(tmp_path, seed, True, shows=True, peace=True).play()
    assert {name for name, count in evening.before_the_shop.items() if count.checked} == {CAP, SHELL, BRANCH}
    counted = {item["name"]: item["count"] for item in saved(tmp_path)["items"]}
    assert {name: counted[name] for name in (CAP, SHELL, BRANCH, BOOTS)} == {name: evening.gained[name] for name in (CAP, SHELL, BRANCH, BOOTS)}
    assert "checked in your bag" not in evening.game.text()


@pytest.mark.parametrize("seed", range(4))
def test_the_same_evening_without_the_bag(tmp_path, seed):
    """The rows and the file are those of the messages alone, as they were before the tracker knew of the inventory."""
    evening = Evening(tmp_path, seed, True, shows=False)
    evening.shop = lambda: evening.game.play(10, shop="shop")
    evening.play()
    lines = evening.game.lines()
    rows = lines[next(i for i, line in enumerate(lines) if line.startswith("items ")):]
    first = [name for name in evening.game.tracker.session.items if name in evening.read]
    assert rows == [f"items                   {evening.read.total()}",
                    *(f"{evening.read[name]:5,} × {name}" for name in sorted(first, key=lambda name: -evening.read[name]))]
    assert all(set(item) == {"name", "game_id", "count", "tab"} and item["count"] == evening.read[item["name"]] for item in saved(tmp_path)["items"])


ARROW, BUNDLE = "Arrow for Bow", 15


class Archer(Evening):
    """An archer hunts in a party for 40 minutes. A bundle of arrows drops about every 12 seconds, and they shoot two or three at a time, more than
    they pick up. The use tab is open for ten of the minutes. The bag is shown at the start, in the middle and at the end."""

    def __init__(self, folder, seed, events_first, peace):
        super().__init__(folder, seed, events_first, shows=True, peace=peace)
        self.game.bags["use"][20] = Thing(ARROW, 1600)
        self.too_low = set()

    def hunt(self, seconds):
        bag = self.game.bags["use"]
        for _ in range(round(seconds * 2)):
            if self.draw.random() < 0.04:
                bag[20] = Thing(ARROW, bag[20].count + BUNDLE if 20 in bag else BUNDLE)
                self.gained[ARROW] += BUNDLE
                if self.draw.random() >= MISSED:
                    self.game.message(ARROW, BUNDLE, tab="use", after=self.draw.random() ** 3 * 1.3)
                    self.read[ARROW] += BUNDLE
            if 20 in bag and self.draw.random() < 0.6:
                shot = min(self.draw.choice([2, 2, 3]), bag[20].count)
                self.used[ARROW] += shot
                bag[20] = Thing(ARROW, bag[20].count - shot)
                if not bag[20].count:
                    del bag[20]
            super().hunt(0.5)
            use = self.game.tracker.session.bags["use"]
            self.too_low |= {name for name in use.names() if use.count(name)[0] < use.messages[name]}

    def play(self):
        game = self.game
        game.press("Start session")
        self.look("equip", "use", "etc")
        self.hunt(600)
        game.tab, game.part, game.down = "use", TOP, 0
        self.hunt(600)
        game.tab = None
        self.look("equip", "use", "etc")
        self.hunt(1200)
        game.close(3).press("End")
        for tab in ("equip", "use", "etc"):
            for part, down in ((WHOLE, 0),) if tab == "equip" else ((TOP, 0), (90, 1), (END, 2)):
                game.show(tab, 0.5 if part == 90 else 1.5, part, down)
        game.close(3)
        return self


@pytest.mark.parametrize("peace", [True, False], ids=["stops to show the bag", "shoots on"])
@pytest.mark.parametrize("seed", range(4))
def test_an_archers_evening_in_a_party(tmp_path, seed, peace):
    evening = Archer(tmp_path, seed, seed % 2 == 0, peace).play()
    items = {item["name"]: item for item in saved(tmp_path)["items"]}
    for name in (ARROW, BLUE, ORANGE):  # never fewer than were told, and never more than came
        assert evening.read[name] == items[name]["by_messages"] <= items[name]["count"] <= evening.gained[name], name
    for name in (ARROW, BLUE):
        # While they shoot on, the arrows are never read alike twice in a row, so the tab is seldom seen whole
        assert evening.used[name] * (0.7 if peace else 0.25) <= items[name]["used"] <= evening.used[name], name
    for name in (CAP, SHELL, BRANCH, BOOTS):  # what came while the bag was first shown can lack
        assert evening.gained[name] - 3 <= items[name]["count"] <= evening.gained[name], name
    assert not evening.too_high and not evening.too_low  # at no moment


# The made-up grinds through the whole tracker


class Through:
    """Stands in for a `Bag` in a made-up grind: each picture and message goes through the tracker."""

    def __init__(self, folder, tab, events_first):
        self.game = Game(folder, events_first, time=0.0)
        self.game.tracker.now = 0.0
        self.tab, self.ended, self.messages = tab, False, Counter()
        self.game.press("Start session")
        self.bag = self.game.tracker.session.bags[tab]

    @property
    def ending(self):
        return self.ended

    @ending.setter
    def ending(self, now):
        if now and not self.ended:
            self.game.time = ENDED
            self.game.press("End")
            self.ended = True

    def told(self, time, name, count):
        self.messages[name] += count
        self.game.time = time
        self.game.message(name, count, self.tab)
        for _, kind, data in self.game.waiting:
            self.game.tracker.add(self.event(kind, data))
        self.game.waiting = []

    def event(self, kind, data):
        from leafpeek.plugin import Event
        return Event(kind, 1, self.game.time, 1, data)

    def look(self, time, part, places):
        self._draw(time, part, dict(enumerate(places)))

    def closed(self):
        self._draw(None, None, None)

    def forget(self):
        self.game.areas = {"shop": SHOP}
        self._draw(None, None, None)

    def _draw(self, time, part, places):
        game = self.game
        game.tab, game.part, game.down, game.covered = None if places is None else self.tab, part, 0, ()
        if places is not None:
            game.time, game.areas, game.bags[self.tab] = time, {}, places
            if part is None and "inventory_part" in game.values:
                game.values["inventory_part"] = replace(game.values["inventory_part"], visible=False)
        game._read()
        game.rows()
        game.areas = {}

    def __getattr__(self, name):
        return getattr(self.bag, name)


@pytest.mark.parametrize("name", ["plain", "40 places", "stacks run over", "party: 60% missed", "40, hand, covers, moves", "5 unnamed, 3 learned", "names come and go", "open, moves, hand",
                                  "handed in or thrown away", "one picture a second"])
@pytest.mark.parametrize("tab", ["etc", "use", "equip"])
def test_a_made_up_grind_through_the_tracker_counts_as_the_rule_does(tmp_path, name, tab):
    """The whole tracker, with states, events, End and its wait, comes to the very counts of the rule by itself."""
    scene = replace(SCENES[name], tab=tab)
    for seed in (5000, 5001, 5002):
        folder = tmp_path / str(seed)
        folder.mkdir()
        assert grind(seed, scene, lambda tab: Through(folder, tab, seed % 2)) == grind(seed, scene, Bag), seed


@pytest.mark.parametrize("name", ["arrows", "arrows, to the last, always open", "arrows, one picture a second", "arrows, 40, hand, covers, moves", "arrows, thrown and picked up"])
def test_a_made_up_archer_through_the_tracker_counts_as_the_rule_does(tmp_path, name):
    for seed in (5000, 5001, 5002):
        folder = tmp_path / str(seed)
        folder.mkdir()
        assert grind(seed, ARROWS[name], lambda tab: Through(folder, tab, seed % 2)) == grind(seed, ARROWS[name], Bag), seed


@pytest.mark.parametrize("name", ["a shop", "a shop, its coin covered", "everything", "everything, 40"])
def test_a_made_up_grind_with_a_shop_through_the_tracker(tmp_path, name):
    """Here the tracker lets a shop count as open for longer than the grind says, so the counts are a little lower."""
    for seed in (5000, 5001, 5002):
        folder = tmp_path / str(seed)
        folder.mkdir()
        for item in grind(seed, SCENES[name], lambda tab: Through(folder, tab, seed % 2)):
            assert item.by_messages * 0.9 <= item.gained <= item.truth + 2, (seed, item)

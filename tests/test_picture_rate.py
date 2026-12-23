"""The setting `pictures_per_second`: how many pictures of the game LeafPeek reads each second at most, where it exists, and that values are
right at the fewest a player can choose (work item 2026-12-23 on this setting)."""

from __future__ import annotations

import io
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

import leafpeek
from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.engine.inputs import BROWSER_RATE, RATE, LocalCapture, PushInput
from leafpeek.frames import data
from leafpeek.frames.clips import Clips
from leafpeek.host import early, settings
from leafpeek.host.driven import DrivenHost
from leafpeek.plugins.market_analyzer.visits import GONE, LONGEST, Visits
from leafpeek.tools import browser_app, events, following, read, run
from test_helpers import DEATHS, Played, deaths_of, kinds, of
from test_market_analyzer import Game, row, shop
from test_state import Player

NAME = "pictures_per_second"


class Waits:
    """The engine's `stopped` with a made clock: a wait takes its time at once, and is kept."""

    def __init__(self, clock):
        self.clock, self.kept = clock, []

    def wait(self, seconds):
        self.kept.append(round(seconds, 6))
        self.clock.now += seconds
        return False


@pytest.fixture
def captured():
    """The running game with a made clock: the input, its game and the waits."""
    clock = FakeClock()
    game = FakeGame(clock=clock)
    return LocalCapture(fake_platform(game), clock=clock), game, Waits(clock)


def choose(host, value):
    host.send({"type": "setting", "owner": "core", "name": NAME, "value": value})
    host._handle_messages()  # as the host's own thread does


def declared_in(host):
    return next((d for d in host.view()["declarations"]["core"] if d["name"] == NAME), None)


def test_the_capture_takes_four_a_second_until_told_otherwise(captured):
    frames, _, stopped = captured
    for _ in range(3):
        frames.next(stopped)
    assert stopped.kept == [0.25, 0.25]
    frames.set_rate(1)
    frames.next(stopped)  # the wait already set
    frames.next(stopped)
    frames.set_rate(5)
    frames.next(stopped)
    frames.next(stopped)
    assert stopped.kept[2:] == [0.25, 1.0, 1.0, 0.2]


def test_a_slow_engine_gets_fewer_pictures_and_none_that_waited(captured):
    frames, game, stopped = captured
    frames.set_rate(5)
    frames.next(stopped)
    stopped.clock.now += 3.0  # reading the first one took this long
    now = stopped.clock.now
    seen = frames.next(stopped)
    assert (seen.time, game.grabs, stopped.kept) == (now, 2, [0.0])


def test_leafpeek_run_reads_at_the_chosen_pace_and_changes_it_at_once(tmp_path, monkeypatch, captured):
    """From the file at the start, then from a display, with no restart."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.delenv("LEAFPEEK_DEVELOPMENT", raising=False)
    (tmp_path / "leafpeek/settings").mkdir(parents=True)
    (tmp_path / "leafpeek/settings/core.yaml").write_text(f"{NAME}: 2\n", encoding="utf-8")
    frames, _, stopped = captured
    try:
        host, _, _ = run.build(Clips(frames), False, data.leafpeek_folder(), data.data_folder())
        frames.next(stopped)
        frames.next(stopped)
        choose(host, 5)
        frames.next(stopped)
        frames.next(stopped)
        assert stopped.kept == [0.5, 0.5, 0.2]
        assert host.view()["settings"][NAME] == 5
        assert yaml.safe_load(host.settings_file("core").read_text(encoding="utf-8"))[NAME] == 5
    finally:
        early.release(None)


def test_without_a_choice_the_page_shows_the_number_that_holds(tmp_path, captured):
    """One setting whose default is the host's own usual number, and a text that says both."""
    own = leafpeek.Host(Clips(captured[0]), tmp_path / "own")
    page = DrivenHost(PushInput(most_waiting=1), tmp_path / "page", browser=True)
    program = DrivenHost(PushInput(most_waiting=1), tmp_path / "program")
    assert [(host.view()["settings"][NAME], declared_in(host)["default"]) for host in (own, page, program)] == [(4, 4), (2, 2), (4, 4)]
    assert (RATE, BROWSER_RATE) == (4, 2) and settings.core_setting(NAME).default == RATE
    for host in (own, page):
        assert "Without a choice: 4, or 2 when a browser reads the game." in declared_in(host)["description"]
        assert (declared_in(host)["minimum"], declared_in(host)["maximum"], declared_in(host)["restart"]) == (1, 5, False)


def test_a_page_that_takes_the_pictures_finds_the_chosen_number_in_the_view(tmp_path):
    host = DrivenHost(PushInput(most_waiting=1), tmp_path, browser=True)
    choose(host, 5)
    assert host.view()["settings"][NAME] == host.core_settings[NAME] == 5
    for refused in (0, 6, 2.5):
        with pytest.raises(ValueError, match="must be a whole number from 1 to 5"):
            choose(host, refused)


@pytest.mark.parametrize("make", [
    lambda folder: leafpeek.Host(PushInput(), folder),  # as `leafpeek host-process`: a program sends the pictures
    lambda folder: leafpeek.Host(leafpeek.Replay(folder / "recording"), folder),
    lambda folder: leafpeek.Host(LocalCapture(fake_platform(FakeGame()), rate=3), folder),  # a program that decides itself
    lambda folder: browser_app.host_for(folder, folder, "127.0.0.1:1"),
], ids=["pushed", "recording", "a rate given", "browser-app"])
def test_the_setting_is_not_there_where_something_else_sets_the_pace(tmp_path: Path, make):
    host = make(tmp_path)
    assert NAME not in host.view()["settings"] and declared_in(host) is None
    with pytest.raises(ValueError, match=f"core has no setting '{NAME}' here"):
        host.send({"type": "setting", "owner": "core", "name": NAME, "value": 5})


# At 1 picture a second, two pictures come a little more than 1 second apart, which is no gap (design 7.3).

SLOW = 1.02


def test_at_one_picture_a_second_a_change_crosses_no_gap():
    p = Player()
    p.see()
    event, = p.see(seconds=SLOW, hp=80)
    assert not event.data["across_gap"]
    p.see(seconds=SLOW, hp=None)
    event, = p.see(seconds=SLOW, hp=70)
    assert event.data["across_gap"]  # one picture did not show it


def test_a_failed_capture_between_two_pictures_is_still_a_gap():
    p = Player()
    p.see()
    p.fail(seconds=0.1)
    _, event = p.see(seconds=0.95, hp=80)  # after `capture_resumed`
    assert event.data["across_gap"]


def test_at_one_picture_a_second_a_misread_name_hides_no_death():
    """A check of one picture that finds the same character, then an EXP misread: HP was above 0 in every picture, so nobody died."""
    p = Played("deaths")
    p.see()
    assert "identity_check_started" in kinds(p.see(seconds=SLOW, character_name="Snov"))
    p.values["character_name"] = "Snow"
    for values in ({"exp": 900, "exp_percent": 45.0}, {}, {}):
        p.see(seconds=SLOW, **values)
    assert of(p.events, *DEATHS) == []


def checked(seconds, unread, after=None, **hidden):
    """HP and EXP seen, then a check at this pace: the name misread once and `unread` times not read, with the values of `hidden`. Then the
    right name, with EXP 100 lower that stays, and the values of `after`."""
    p = Played("deaths")
    p.see(seconds=seconds)
    p.see(seconds=seconds, character_name="Snov", **hidden)
    for _ in range(unread):
        p.see(seconds=seconds, character_name=None)
    p.see(seconds=seconds, character_name="Snow", exp=900, exp_percent=45.0, **after or {})
    for _ in range(3):
        p.see(seconds=seconds)
    began, ended = of(p.events, "identity_check_started", "identity_check_ended")
    return p, ended.time - began.time


def test_at_one_picture_a_second_a_check_of_two_pictures_hides_no_death():
    """The name misread, then not read, then right with a misread EXP: the check lasts 2.04 seconds, and nobody died."""
    p, length = checked(SLOW, 1)
    assert length == pytest.approx(2.04) and deaths_of(p) == []


def test_at_one_picture_a_second_a_death_that_still_shows_after_the_check_is_told():
    p, _ = checked(SLOW, 1, after={"hp": 0}, hp=0)
    p.see(seconds=SLOW, hp=50)
    assert deaths_of(p) == [("died", 100, True), ("revived", None, None)]


def test_at_one_picture_a_second_a_death_with_its_loss_inside_the_check_is_told():
    """The EXP is lost while the name is not read, and HP is still 0 when the right name is read again."""
    p = Played("deaths")
    p.see(seconds=SLOW)
    p.see(seconds=SLOW, character_name="Snov")
    p.see(seconds=SLOW, character_name=None, hp=0, exp=900, exp_percent=45.0)
    p.see(seconds=SLOW, character_name="Snow")
    p.see(seconds=SLOW, hp=50)
    p.see(seconds=SLOW)
    assert [(kind, lost) for kind, lost, _ in deaths_of(p)] == [("died", 100), ("revived", None)]


def test_at_one_picture_a_second_a_death_just_before_a_check_is_told():
    p = Played("deaths")
    p.see(seconds=SLOW)
    p.see(seconds=SLOW, hp=0)
    p.see(seconds=SLOW, character_name="Snov")
    p.see(seconds=SLOW, character_name=None, exp=900, exp_percent=45.0)
    p.see(seconds=SLOW, character_name="Snow", hp=50)
    for _ in range(3):
        p.see(seconds=SLOW)
    assert [(kind, lost) for kind, lost, _ in deaths_of(p)] == [("died", 100), ("revived", None)]


@pytest.mark.parametrize("seconds, unread", [(SLOW, 2), (0.5, 4), (0.25, 8), (0.2, 10), (0.25, 1)])
def test_a_death_in_a_longer_check_is_told_at_every_pace(seconds, unread):
    """HP was 0 in the check and is above it at its end. Only a check of more than 2 seconds can hide that; the last one is short."""
    p, length = checked(seconds, unread, after={"hp": 100}, hp=0)
    assert deaths_of(p) == ([("died", 100, True), ("revived", None, None)] if length > 2 else [])


def test_two_pictures_far_apart_make_no_short_check_at_a_faster_pace():
    """At 4 a second, a check of two pictures lasts longer than 2 seconds only when pictures failed to come, and that may hide a death."""
    p = Played("deaths")
    p.see()
    p.see(character_name="Snov")
    p.see(character_name=None)
    p.see(seconds=2.0, character_name="Snow", exp=900, exp_percent=45.0)
    p.settle()
    assert deaths_of(p) == [("died", 100, True), ("revived", None, None)]


# A shop visit of the Market Analyzer. The host sends its state 10 times a second, however few pictures come.

def visited(times, shown, until, began=0.0):
    """Pictures that come at these times, each with the shop in sight or not, as the Market Analyzer hands them to `Visits`: (when a visit ended, the `Visits`)."""
    visits, ended = Visits(), []
    if began:
        visits.see(shop([row("Opal", 800, 4)]), {}, 0.0, 0.0)
        visits.open.started = -began
    for tenth in range(round(until * 10) + 1):
        now = tenth / 10
        come = [n for n, at in enumerate(times) if at <= now + 1e-9]
        if not come:
            continue
        value = shop([row("Opal", 800, 4)]) if shown[come[-1]] else None
        if value is None or times[come[-1]] > now - 0.1 + 1e-9:  # `Analyzer.step` takes a picture with the shop once
            ended += [now for _, finished in visits.see(value, {}, now, times[come[-1]]) if finished]
    return ended, visits


OLD = LONGEST + 1  # seconds: a visit that began so long ago is not continued, so its second half would be compared with its first


@pytest.mark.parametrize("seconds", [0.2, 0.5, 1.04, 1.5, 3.0, 10.0])
def test_one_picture_without_the_shop_ends_no_visit_at_any_pace(seconds):
    ended, visits = visited([n * seconds for n in range(4)], [True, False, True, True], 3 * seconds, OLD)
    assert ended == [] and visits.open.started == -OLD


def test_one_picture_without_the_shop_ends_no_visit_when_pictures_come_unevenly():
    times, shown = [0, 0.5, 4.0, 4.5, 6.4, 6.5, 12.0], [True, False, True, True, False, True, False]
    ended, visits = visited(times, shown, 16.0, OLD)
    assert ended == [] and visits.open.started == -OLD


@pytest.mark.parametrize("seconds, after", [(0.2, GONE), (0.25, GONE), (0.5, GONE), (1.04, 2.1), (1.5, 3.0), (3.0, 6.0)])
def test_the_second_picture_without_the_shop_ends_its_visit_and_never_before_two_seconds(seconds, after):
    ended, _ = visited([n * seconds for n in range(round(8 / seconds))], [True] + [False] * 40, 7.0)
    assert ended == [after]


def test_a_visit_ends_after_two_seconds_when_no_picture_comes_any_more():
    visits = Visits()
    visits.see(shop([row("Opal", 800, 4)]), {}, 0.0, 0.0)
    assert visits.see(None, {}, 1.9, None) == [] and [finished for _, finished in visits.see(None, {}, 2.0, None)] == [True]


def test_new_values_beside_the_time_of_the_picture_before_are_no_picture_without_the_shop():
    """The host can send them so for a moment (`Analyzer.step`)."""
    visits = Visits()
    visits.see(shop([row("Opal", 800, 4)]), {}, 0.0, 0.0)
    assert visits.see(None, {}, 3.0, 0.0) == [] == visits.see(None, {}, 3.1, 3.0) == visits.see(None, {}, 5.9, 3.0)
    assert [finished for _, finished in visits.see(None, {}, 6.0, 6.0)] == [True]


def test_one_picture_that_could_not_be_taken_ends_no_visit():
    """The time of the picture before stands beside values out of sight then, until the next picture comes, here 2.08 seconds after the last."""
    visits = Visits()
    visits.see(shop([row("Opal", 800, 4)]), {}, 0.0, 0.0)
    assert [out for tenth in range(11, 21) for out in visits.see(None, {}, tenth / 10, 0.0)] == []
    visits.see(shop([row("Opal", 800, 4)]), {}, 2.1, 2.08)
    assert visits.open.started == 0.0


@pytest.mark.parametrize("pictures, open_still", [(1, True), (2, False)])
def test_the_market_analyzer_hands_over_which_picture_it_is(pictures, open_still):
    game = Game()
    looked = lambda value, at: replace(game.state(value), picture_time=at, new_picture_time=at)  # noqa: E731
    game.analyzer.step(looked(shop([row("Opal", 800, 4)]), game.now))
    for _ in range(pictures):
        game.now += 3
        game.analyzer.step(looked(None, game.now))
    game.analyzer.step(looked(None, game.now))  # the same picture's state once more
    assert (game.analyzer.visits.open is not None) == open_still


# Without a choice, the file says so, since the same file may be used by a host with another usual number.

def test_a_settings_folder_made_by_one_host_gives_another_its_own_usual_number(tmp_path):
    def of_host(browser):
        frames = PushInput(most_waiting=1) if browser else LocalCapture(fake_platform(FakeGame()))
        return (DrivenHost if browser else leafpeek.Host)(frames, tmp_path / str(browser), browser=browser, settings_folder=tmp_path / "settings")

    for browser, usual in ((False, 4), (True, 2), (False, 4)):
        host = of_host(browser)
        assert host.view()["settings"][NAME] == declared_in(host)["default"] == usual
        assert yaml.safe_load(host.settings_file("core").read_text(encoding="utf-8"))[NAME] == "auto"
    choose(host, 4)  # the usual number of this host, and all the same a choice
    assert of_host(True).view()["settings"][NAME] == 4


AUTOMATIC = replace(settings.core_setting(NAME), default=2, automatic=True)


def rate_file(folder, **more):
    return settings.File(folder / "core.yaml", "settings/core.yaml", "LeafPeek's core", [AUTOMATIC, settings.core_setting("text_size")],
                         sleep=lambda seconds: None, **more)


def held(file):
    return yaml.safe_load(file.path.read_text(encoding="utf-8"))[NAME]


def test_the_file_keeps_auto_until_the_player_chooses_and_takes_it_back(tmp_path):
    file = rate_file(tmp_path)
    assert file.open() == [] and (held(file), file.values[NAME]) == ("auto", 2)
    assert "(a whole number from 1 to 5, or auto; default: auto)" in file.path.read_text(encoding="utf-8")
    file.set("text_size", 1.2)  # another setting's change writes the file again
    assert held(file) == "auto"
    assert file.set(NAME, 5) == ({NAME: 5}, []) and held(file) == 5
    file.path.write_text(f"{NAME}: auto\ntext_size: 1\n", encoding="utf-8")
    assert file.check(10) == ({}, []) and file.check(20)[0][NAME] == 2
    file.set("text_size", 1.3)
    assert held(file) == "auto"
    file.set(NAME, 5)
    file.path.unlink()
    file.check(30), file.check(40)
    assert (held(file), file.values[NAME]) == ("auto", 2)


@pytest.mark.parametrize("written, used", [("auto", 2), (4, 4)])
def test_what_the_file_says_is_taken_without_a_report_and_kept(tmp_path, written, used):
    (tmp_path / "core.yaml").write_text(f"{NAME}: {written}\ntext_size: 1\n", encoding="utf-8")
    file = rate_file(tmp_path)
    assert file.open() == [] and file.values[NAME] == used
    file.set("text_size", 1.2)
    assert held(file) == written


def test_a_value_that_does_not_fit_is_told_with_what_the_file_takes(tmp_path):
    (tmp_path / "core.yaml").write_text(f"{NAME}: 9\ntext_size: 1\n", encoding="utf-8")
    file = rate_file(tmp_path)
    assert file.open() == [f"settings/core.yaml: {NAME} must be a whole number from 1 to 5, or auto, not 9; using 2"]


def test_first_values_are_a_choice_and_auto_among_them_is_none(tmp_path):
    for number, (first, written) in enumerate(((3, 3), ("auto", "auto"))):
        file = rate_file(tmp_path / str(number), first={NAME: first})
        assert file.open() == [] and held(file) == written


def test_without_a_choice_a_failed_write_leaves_the_number_saved(tmp_path):
    rate_file(tmp_path).open()

    def fails(*_):
        raise PermissionError("no")

    file = rate_file(tmp_path, replace=fails)
    file.open()
    file.set("text_size", 1.2)
    assert file.unsaved == {"text_size"}


# `leafpeek read` and `leafpeek events` follow the setting, as they do `font_set`.

@pytest.mark.parametrize("written, rate", [(None, None), ("2", 2), ("auto", None), ("9", None)])
def test_the_commands_that_follow_the_game_read_the_chosen_number(tmp_path, monkeypatch, written, rate):
    monkeypatch.setattr(following.data, "leafpeek_folder", lambda: tmp_path)
    if written is not None:
        (tmp_path / "settings").mkdir()
        (tmp_path / "settings/core.yaml").write_text(f"{NAME}: {written}\n", encoding="utf-8")
    assert following.rate_setting() == rate
    for command, follow in ((read, "read_game"), (events, "events_of_game")):
        given = {}
        monkeypatch.setattr(command, follow, lambda **more: given.update(more) or 0)
        parser = following.argparse.ArgumentParser()
        following.add_arguments(parser)
        command._run(parser.parse_args([]))
        assert given["rate"] == rate


@pytest.mark.parametrize("follow", [read.read_game, events.events_of_game])
def test_the_commands_that_follow_the_game_take_that_many_pictures(follow):
    for rate, grabs in ((None, 9), (2, 5)):  # in 2 seconds, with the one at the start and the one at the end
        clock = FakeClock()
        game = FakeGame(clock=clock)
        follow(fake_platform(game), io.StringIO(), 2.0, clock, clock.sleep, rate=rate)
        assert game.grabs == grabs

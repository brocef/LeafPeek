"""The setting `pictures_per_second`: how many pictures of the game LeafPeek reads each second at most, where it exists, and that values are
right at the fewest a player can choose (work item 2026-12-23 on this setting)."""

from __future__ import annotations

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
from leafpeek.tools import browser_app, run
from test_helpers import DEATHS, Played, kinds, of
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

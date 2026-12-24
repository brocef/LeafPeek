"""The Progression Tracker while the player is away (the item "The Progression Tracker pauses by itself while the player is away"). Every number is made up."""

from __future__ import annotations

import io
import json
import random
import runpy

import pytest

from leafpeek.helpers.rates import SHORTEST
from leafpeek.plugin import Button, Event, State, Value
from leafpeek.plugins.progression_tracker import main
from leafpeek.plugins.progression_tracker.main import Tracker, duration

LINE = "You seem to be away. The last {} do not count. It goes on by itself."


class Play:
    """One picture a second. `mp` falls when the player does something."""

    def __init__(self, folder, **settings):
        self.folder, self.settings, self.time, self.mp = folder, settings, 1000, 10**6
        self.exp, self.picture_time = 20_000, 1000
        self._opens()

    def _opens(self):
        self.tracker = Tracker()
        self.tracker.open(self.folder)

    def state(self):
        values = {"exp": Value(self.exp, self.time, True), "exp_percent": Value(20.0, self.time, True), "mp": Value(self.mp, self.time, True)}
        return State(self.time, values if self.picture_time is not None else {}, {}, picture_time=self.picture_time, new_picture_time=self.picture_time)

    def rows(self):
        return self.tracker.rows(self.state(), self.settings)

    def text(self):
        return "\n".join("".join(p.text if isinstance(p, Button) else p for p in row.parts) for row in self.rows())

    def press(self, text):
        next(p for row in self.rows() for p in row.parts if isinstance(p, Button) and p.text == text).action()
        return self

    def tell(self, kind, **data):
        self.tracker.add(Event(kind, 1, self.time, 1, data))
        return self

    def gain(self, exp=900, state_first=False):
        """In the next second."""
        self.time += 1
        self.exp += exp
        self.picture_time = self.time
        if state_first:
            self.rows()
        self.tell("exp_progress", amount=exp, across_gap=False)
        self.rows()
        return self

    def quiet(self, seconds, every=1):
        for _ in range(seconds // every):
            self.time += every
            self.picture_time = self.time
            self.rows()
        return self

    def grind(self, minutes):
        for _ in range(minutes * 6):
            self.quiet(9).gain()
        return self

    def without_the_game(self, seconds, reason="minimized", ends=True):
        self.tell("capture_paused", reason=reason)
        self.picture_time = None
        for _ in range(seconds):
            self.time += 1
            self.rows()
        if ends:
            self.picture_time = self.time
            self.tell("capture_resumed", reason=reason, length=seconds)
            self.rows()
        return self

    @property
    def length(self):
        return self.tracker.session.length(self.time)

    @property
    def rate(self):
        return self.tracker.session.exp_rate.per_hour(self.time)

    def kept(self):
        return json.loads((self.folder / "current.json").read_text(encoding="utf-8"))


@pytest.fixture
def play(tmp_path):
    return Play(tmp_path).press("Start session")


@pytest.mark.parametrize("state_first", [False, True])
@pytest.mark.parametrize("breaks", [lambda play: play.quiet(720), lambda play: play.without_the_game(720)])
def test_an_hour_of_play_with_a_break(play, breaks, state_first):
    """Criterion 2: the time of the break does not count, and the gain that ends it does."""
    play.grind(60)
    before = play.rate
    assert play.length == 3600 and before == pytest.approx(324_000)
    breaks(play)
    assert play.length == 3600 and play.rate == before
    play.gain(state_first=state_first)
    assert play.length in (3600, 3601)  # a minimised game was back a second before
    assert play.tracker.session.exp == 361 * 900 and play.rate == pytest.approx(before + 900 * 6, rel=0.005)
    play.grind(1)
    assert play.rate == pytest.approx(before, rel=0.02)


@pytest.mark.parametrize("told", [True, False])
def test_started_while_the_game_is_minimised(tmp_path, told):
    """`told`: whether the tracker was there when the pictures stopped. A plugin that starts later is told of nothing, and sees only that there is no picture."""
    play = Play(tmp_path)
    if told:
        play.quiet(5).without_the_game(60, ends=False)
    else:
        play.picture_time = None
        play.rows()
    play.press("Start session")
    for _ in range(600):
        play.time += 1
        play.rows()
    assert play.length == 0 and "session running" in play.text()
    play.time += 1
    play.picture_time = play.time
    play.tell("capture_resumed", reason="minimized", length=661)
    assert play.grind(1).length == 60
    play.without_the_game(50)
    assert play.length == 60


def test_resumed_and_started_again_while_the_game_is_minimised(play):
    play.grind(1).press("Pause").without_the_game(30, ends=False).press("Resume")
    play.time += 30
    assert play.length == 60
    play.press("End")
    play.time += 90
    play.press("Start session")
    play.time += 30
    assert "session running         0 min 00 s" in play.text()
    play.gain()
    assert play.grind(1).length == 60


def test_a_kept_session_resumed_while_the_game_is_minimised(tmp_path):
    """LeafPeek was started again meanwhile, so nobody told the tracker that the pictures stopped."""
    play = Play(tmp_path).press("Start session").grind(1)
    play.tracker.close()
    play._opens()
    play.picture_time = None
    play.press("Resume").time += 600
    play.rows()
    assert play.length == 60 and play.gain().grind(1).length == 120


def test_started_in_the_first_seconds_of_a_failing_capture(tmp_path):
    """The state has the last picture's time for 3 seconds more, and an event from before the session is not kept."""
    play = Play(tmp_path).quiet(5)
    play.tell("capture_paused", reason="failed")
    play.time += 1
    play.press("Start session").time += 2
    play.picture_time = None
    for _ in range(600):
        play.rows()
        play.time += 1
    assert play.length == 2


def test_the_first_picture_after_a_start_without_one_finds_nobody_away(tmp_path):
    """The player has just clicked Start and shared the game. No event of a browser's new share is a sign."""
    play = Play(tmp_path)
    play.picture_time = None
    play.press("Start session").time += 600
    play.rows()
    assert not play.quiet(100).tracker.session.waits and play.length == 99  # from the first picture on
    assert play.quiet(21).tracker.session.waits and play.length == 0


def test_pictures_that_come_back_without_a_word(tmp_path):
    """As when the click comes between the event and the next state: the first picture ends it. One from before the pictures stopped does not, which the state still has for 3 seconds."""
    play = Play(tmp_path)
    play.picture_time = None
    play.rows()
    play.press("Start session").time += 40
    play.rows()
    assert play.grind(1).length == 59  # from the first picture on
    play.tell("capture_paused", reason="failed")
    play.time += 2
    play.rows()
    assert play.length == 59


def test_what_the_player_sees(play):
    """Criteria 3 and 12: the figures step back once, and then stand still; the line's minutes grow."""
    play.grind(10)
    before = play.rate
    play.quiet(119)
    assert "session running         11 min 59 s" in play.text() and "seem to be away" not in play.text() and play.rate < before
    play.quiet(1)
    for waited in (120, 180, 3600, 7500):
        play.quiet(waited - (play.time - 1600))
        shown = play.text().splitlines()
        assert next(row.tone for row in play.rows() if str(row.parts[0]).startswith("You seem")) == "warning"
        assert shown[0] == "PauseEnd" and shown.index("session waits           10 min 00 s") + 1 == shown.index(LINE.format({120: "2 min", 180: "3 min", 3600: "1 h 00 min", 7500: "2 h 05 min"}[waited]))
        assert play.rate == before and play.tracker.data()["status"] == "waits" and play.tracker.data()["seconds"] == 600
    first, *_, last = play.tracker.overview(play.state())
    assert first.parts[-1] == "  waits, 10 min" and last.parts == (LINE.format("2 h 05 min"),)
    assert "session running" in play.gain().text() and "seem to be away" not in play.text() and play.length == 600


def test_the_card_tells_it_at_once(play):
    """Not only after its numbers' 10 seconds, and its numbers are the session's again at once."""
    play.grind(10)
    average = play.tracker.overview(play.state())[2].value.note
    play.quiet(119)
    assert play.tracker.overview(play.state())[2].value.note != average
    play.quiet(1)
    card = play.tracker.overview(play.state())
    assert card[2].value.note == average and card[-1].parts == (LINE.format("2 min"),)


def test_all_that_is_gained_meanwhile_counts(play):
    """Criterion 4: only the clock waits. A death is no sign."""
    play.grind(1).quiet(300)
    play.time += 1
    play.tell("exp_progress", amount=-200, across_gap=False).tell("died", exp_lost=200, across_gap=False)
    play.rows()
    assert play.tracker.session.lost == 200 and play.tracker.session.waits and play.length == 60
    play.quiet(60).tell("mesos_gained", amount=70)
    assert not play.tracker.session.waits and play.tracker.session.mesos == 70 and play.length == 60
    play.quiet(200).tell("item_gained", item="Firewood", count=2, id=None)
    assert play.length == 60 and play.tracker.session.items == {"Firewood": 2}


def test_a_failed_capture_during_an_absence(play):
    """Criterion 7's example: the last sign at 40, no picture from 50 to 54, the next sign at 300."""
    play.quiet(39).gain().quiet(10).without_the_game(4, "failed").quiet(245).gain()
    assert play.time == 1300 and play.length == 40


def test_the_same_picture_again_for_ten_minutes(play):
    """Criterion 6: as from a browser whose window is minimised."""
    play.grind(1)
    for _ in range(600):
        play.time += 1
        play.picture_time = play.time
        play.tracker.rows(State(play.time, {"mp": Value(play.mp, play.time, True)}, {}, picture_time=play.time, new_picture_time=1060), {})
    assert play.tracker.session.waits and play.length == 60


def test_pause_by_hand(play):
    """Criterion 8: it ends at the last sign, no sign resumes it, and nobody looks for signs meanwhile."""
    play.grind(1).quiet(300).press("Pause")
    assert "session paused          1 min 00 s" in play.text()
    play.quiet(300).gain()
    assert play.length == 60 and "seem to be away" not in play.text() and play.tracker.data()["status"] == "paused"
    play.press("Resume").quiet(119)
    assert play.length == 179 and play.quiet(1).length == 60  # a click on Resume is a sign


def test_ended_while_it_waits(play, tmp_path):
    play.grind(1).quiet(300).press("End")
    assert play.kept()["seconds"] == 60
    play.quiet(120)
    assert [json.loads(line)["seconds"] for line in (tmp_path / "sessions.jsonl").read_text(encoding="utf-8").splitlines()] == [60]


def test_a_crash_while_it_waits(play):
    """Criterion 9."""
    play.grind(1).quiet(119)
    assert play.kept()["seconds"] > 60
    play.quiet(1)
    assert play.kept()["seconds"] == 60  # saved as soon as it is found
    play.quiet(500)._opens()
    assert "session paused          1 min 00 s" in play.text() and "kept from before; click Resume to go on" in play.text()
    play.press("Resume").grind(1)
    assert play.length == 120


def test_leafpeek_stopped_while_it_waits(play):
    """Not crashed: the plugin is told, and keeps the session once more."""
    play.grind(1).quiet(300).tracker.close()
    assert play.kept()["seconds"] == 60


def test_a_session_kept_by_an_older_version_goes_on(tmp_path):
    """It has only its seconds: they are neither lost nor counted twice, also over pauses, a wait and another start."""
    (tmp_path / "current.json").write_text(json.dumps({"started": "2026-12-24T10:00:00-05:00", "seconds": 5000, "exp": 90, "exp_lost": 0, "mesos": 7, "items": []}), encoding="utf-8")
    play = Play(tmp_path).quiet(400)
    assert play.length == 5000 and "session paused" in play.text()
    play.press("Resume").grind(1).press("Pause").quiet(77).press("Resume").grind(1).quiet(500)
    assert play.length == 5120 and play.kept()["seconds"] == 5120
    play._opens()
    assert play.quiet(50).press("Resume").grind(1).length == 5180


def test_the_settings(tmp_path):
    """Criterion 10."""
    play = Play(tmp_path, pause_when_away=False).press("Start session").grind(1).quiet(600)
    assert play.length == 660 and "seem to be away" not in play.text()
    play.settings = {"away_after_minutes": 5}  # turned on now, so it looks from now on
    assert play.quiet(299).length == 959
    waiting = play.quiet(5)
    assert waiting.length == 660 + 1  # it began to look at the first drawing after the change
    play.settings = {"pause_when_away": False}
    assert play.quiet(10).length == 661 + 9  # it goes on at the first drawing after the change; what was left out stays so


def test_the_log(play, capsys):
    """Criterion 13."""
    play.quiet(29).gain().quiet(30).gain().quiet(45).gain().quiet(300).press("Pause")
    assert capsys.readouterr().out == "no sign of the player for 31 s, then EXP\nno sign of the player for 46 s, then EXP\nno sign of the player for 300 s, then a click\n"


@pytest.mark.parametrize("exp, length", [(0, 1200), (5000, 1290 + 3 * 3600)])
def test_the_computer_sleeps(play, exp, length):
    """On Windows the clock runs on. Where nothing changed the sleep does not count; more EXP says that somebody played and no picture told of it."""
    play.grind(20).quiet(90)
    play.time += 3 * 3600 - 1
    if exp:
        play.gain(exp)
    else:
        play.quiet(1)
    assert play.length == length and play.tracker.session.waits is (exp == 0)


def test_the_request_for_the_inventory_waits_too(play):
    """Its five minutes begin again when the player is back."""
    asks = "Open your inventory"
    play.grind(1)
    assert asks in play.text()
    play.quiet(900).gain()
    assert asks in play.quiet(4).text()
    for _ in range(4):
        play.quiet(70).gain()
    assert asks in play.text() and asks not in play.quiet(20).text()


def test_the_card_s_last_line_in_its_order(play, tmp_path):
    """First what went wrong, then the wait, then the request for the inventory."""
    last = lambda: play.tracker.overview(play.state())[-1].parts  # noqa: E731
    play.grind(1)
    assert last()[0].startswith("Show your equip")
    play.quiet(200)
    assert last() == (LINE.format("3 min"),)
    play.tracker.notice = "could not save the session: the disk is full"
    assert last() == (play.tracker.notice,)
    play.tracker.notice = ""
    assert "Show your equip" in play.gain().tracker.overview(play.state())[-1].parts[0]


def test_not_now_is_a_sign(play):
    play.grind(1).quiet(200).press("Not now")
    assert not play.tracker.session.waits and play.length == 60 and play.quiet(119).length == 179


def test_the_settings_reach_the_tracker(tmp_path, capsys):
    """Through the plugin, as the host sends them, and also when they change."""
    copy = runpy.run_path(main.__file__, run_name="tracker_under_test")
    plugin, out = copy["plugin"], io.StringIO()
    plugin._out = out

    def shown(first, last):
        for t in range(first, last + 1):
            plugin.receive({"type": "state", "time": t, "picture_time": t, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0})
        return "seem to be away" in out.getvalue().splitlines()[-1]

    plugin.receive({"type": "hello", "data_folder": str(tmp_path), "settings": {"pause_when_away": True, "away_after_minutes": 5}})
    shown(1000, 1000)
    plugin.receive({"type": "click", "id": "Start session"})
    assert not shown(1001, 1299) and shown(1300, 1300)
    plugin.receive({"type": "settings", "settings": {"pause_when_away": False, "away_after_minutes": 1}})
    assert not shown(1301, 1500)
    plugin.receive({"type": "settings", "settings": {"pause_when_away": True, "away_after_minutes": 1}})
    assert not shown(1501, 1560) and shown(1561, 1561)


class Plain:
    """The same worked out second by second: whether each second counts, and what was gained in it."""

    def __init__(self):
        self.seconds, self.quiet, self.picture, self.away, self.runs, self.game = [], 0, 0, False, True, True

    def second(self, picture, sign, gain):
        """`picture`: whether one came at the end of this second."""
        self.seconds.append([self.runs and self.game and not self.away, gain if self.runs else None])
        if not self.runs:
            return
        self.quiet += 1
        self.picture += 1
        if picture:
            if 5 < self.picture < 120 and not self.away:
                self.quiet = 0
            self.picture = 0
        if sign:
            self.sign()
        elif picture and self.quiet >= 120 and not self.away:
            self.away = True
            for one in self.seconds[len(self.seconds) - self.quiet:]:
                one[0] = False

    def sign(self):
        self.quiet, self.away = 0, False

    def length(self):
        return sum(counts for counts, _ in self.seconds)

    def rate(self):
        first = next((n for n, (_, gain) in enumerate(self.seconds) if gain), None)
        counted = total = 0
        for counts, gain in reversed(self.seconds[first + 1:] if first is not None else []):
            if counted == 600:
                break
            counted, total = counted + counts, total + (gain or 0)
        return total * 3600 / counted if counted >= SHORTEST else None


@pytest.mark.parametrize("seed", range(40))
def test_against_a_plain_count_of_each_second(tmp_path, seed):
    """Criterion 7: no second is left out twice and none is lost, in any order of playing, being away, pauses by hand, a minimised game, failed captures and pictures far
    apart."""
    chance = random.Random(seed)
    play, plain = Play(tmp_path).press("Start session"), Plain()
    for _ in range(40):
        what, seconds = chance.choice(("plays", "plays", "away", "away", "minimised", "failed", "slow", "sleeps", "click")), chance.choice((3, 20, 60, 119, 120, 121, 200, 700))
        if what == "click":
            if plain.runs:
                plain.sign()
            play.press("Pause" if plain.runs else "Resume")
            plain.runs = not plain.runs
            if plain.runs:
                plain.sign()
                plain.picture = 0
            continue
        if what in ("minimised", "failed"):
            play.tell("capture_paused", reason={"minimised": "minimized", "failed": "failed"}[what])
            plain.game, play.picture_time = False, None
        for second in range(1, seconds + 1):
            play.time += 1
            back = what in ("minimised", "failed") and second == seconds
            if what == "sleeps" and second < seconds:  # nothing at all is told meanwhile
                plain.second(False, False, 0)
                continue
            picture = back or what == "sleeps" or what in ("plays", "away") or what == "slow" and second % 10 == 0
            gain = 900 if what == "plays" and second % 7 == 0 else 0
            play.picture_time = play.time if picture else play.picture_time
            state_first = chance.random() < 0.5
            if state_first:
                play.rows()
            if back:
                play.tell("capture_resumed", reason={"minimised": "minimized", "failed": "failed"}[what], length=seconds)
            if gain:
                play.tell("exp_progress", amount=gain, across_gap=False)
            play.rows()
            plain.second(picture, bool(gain) or back and what == "minimised", gain)
            plain.game = plain.game or back
        assert play.length == plain.length(), what
        assert play.rate == (None if (rate := plain.rate()) is None else pytest.approx(rate)), what
        assert "-" not in duration(play.length) and play.tracker.session.waits == plain.away

"""The engine that programs embed (design sections 6.1 and 12.2)."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np

from leafpeek import extend
from leafpeek.builtin import before_play, cash_shop, change_channel, descriptions, gain_messages, inventory, minimap, player_shop, shop, status_bar, world_channel
from leafpeek.engine.analysis import NOT_NEEDED, ReadArea, UnreadPart, analyse, panels_by_name
from leafpeek.engine.asking import Asking
from leafpeek.engine.before_play import BeforePlay
from leafpeek.engine.glyphs import choose_set
from leafpeek.engine.helping import Running
from leafpeek.engine.inputs import CHANNEL_RATE, FrameInput, LocalCapture, Observation
from leafpeek.engine.kept import Kept
from leafpeek.engine.learning import Learner, Pointing, name_learned
from leafpeek.engine.reading_status import WAITING, PictureRate, ReadingStatus
from leafpeek.engine.samples import Samples, ValueSamples
from leafpeek.engine.state import Accepted, Event, GameState
from leafpeek.engine.subscriptions import Subscription, Subscriptions
from leafpeek.engine.whereabouts import Look, Whereabouts, bright
from leafpeek.extend import Extension, Reading
from leafpeek.helpers import Helper
from leafpeek.platform.base import CaptureReason, GameWindow
from leafpeek.tables.seen import LearnedPictures, SeenItems

log = logging.getLogger("leafpeek")
BUILT_IN_EXTENSIONS = (status_bar.EXTENSION, gain_messages.EXTENSION, shop.EXTENSION, player_shop.EXTENSION, inventory.EXTENSION, descriptions.EXTENSION,
                       minimap.EXTENSION, change_channel.EXTENSION)
FAILING = 3.0  # seconds without pictures, for no visible reason, before saying so
# The reasons for no picture that may pass by themselves. The engine's notice waits `FAILING` on them before saying so, and
# `state.reading` waits just as long before saying "no picture", so that the two change on the same observation.
BRIEF = frozenset({CaptureReason.TIMED_OUT, CaptureReason.FAILED})
KEPT_FOR = 2.0  # seconds a kept picture lasts, counted from when it was taken on the clock of the frame input
GONE = {CaptureReason.WINDOW_GONE, CaptureReason.MINIMIZED, CaptureReason.OFF_SCREEN, CaptureReason.STREAM_LOST}


@dataclass(frozen=True)
class KeptPicture:
    """The newest picture the engine read, with everything read from it. Only for the host's collector, which saves it as a report
    in development mode (design 12.5); not part of the engine's public interface, and plugins never see it."""

    time: float  # when the picture was taken, on the clock of the frame input (`FrameInput.now`): its age is counted from this
    window: GameWindow | None
    pixels: np.ndarray  # the same array the input gave, not a copy
    font_set: str  # the one it was read with
    pictures_from: str | None
    readings: Mapping[str, Reading]  # what the readers read, before learning
    completed: Mapping[str, Reading]  # only the readings learning changed, with their new value
    areas: Mapping[str, ReadArea]
    values: Mapping[str, Accepted]  # the accepted values made at the same moment


@dataclass(frozen=True)
class Looked:
    """Where the readers looked, and in what kind of picture: all of one picture, so that no display lays its areas on another's place."""

    areas: Mapping[str, ReadArea] = field(default_factory=lambda: MappingProxyType({}))  # empty when the last observation had no picture
    picture: tuple[int, int] | None = None  # the width and height of the last picture; None before the first
    surface: str | None = None  # the last picture's (`Observation.surface`)
    unread: tuple[UnreadPart, ...] = ()  # the parts that did not read in the last picture; none when the last observation had no picture
    time: float | None = None  # when that picture was taken, on the clock of the values' `read_at`
    # Parts of a panel without an area, from the last picture in which it was looked for: a part of a picture does not look, so nobody knows whether the panel is still open
    perhaps: tuple[UnreadPart, ...] = ()
    taken: bool = True  # False when the last observation had no picture; the size, the surface and the time are then of the last one that had
    over: bool = False  # True once LeafPeek no longer says that it reads (`StateView.reading`): at once for a minimised window, and after `FAILING` seconds of brief failures
    before_play: bool = False  # the game shows a screen before play, or the black pictures after one (`leafpeek.engine.before_play`); without a picture, as it was
    played: bool = False  # this window of the game has shown a status bar


class StateView:
    """The current values, for any thread."""

    def __init__(self) -> None:
        self._values: Mapping[str, Accepted] = MappingProxyType({})
        self._looked = Looked()  # replaced whole, never changed in place: read it once for things that must be of one picture
        self.reading: ReadingStatus = WAITING  # how reading goes; replaced whole, never changed in place
        # When the newest picture was taken, on the clock of the values' `read_at`: a value whose `read_at` is at or after it was
        # accepted from that picture. None before the first picture and once `reading` says that no picture arrives. Read it before
        # `snapshot()`: in the other order, a picture handled in between makes a new value look old.
        self.picture_time: float | None = None
        # The same for the newest picture that was not the last one sent again (`Observation.again`): a value whose `read_at` is later was
        # read again in a picture already read, which is no second look at the game. None only before the first picture.
        self.new_picture_time: float | None = None

    def snapshot(self) -> Mapping[str, Accepted]:
        return self._values

    def areas(self) -> Mapping[str, ReadArea]:
        """Where each reader looked in the last picture. Empty when there was none."""
        return self._looked.areas

    def unread(self) -> tuple[UnreadPart, ...]:
        """The parts that the readers could not read in the last picture, as far as they say so. Empty when there was none."""
        return self._looked.unread

    def _in_play(self, time: float) -> bool:
        """Whether the last observation is the picture taken at that time, and shows play: not a screen before it, nor anything that the game's window
        showed before its first status bar. For the host's recordings only (`leafpeek.frames.clips`)."""
        looked = self._looked
        return looked.taken and looked.time == time and looked.played and not looked.before_play

    def _of_one_picture(self) -> tuple[Mapping[str, Accepted], Looked]:
        """The values and where the readers looked, from one picture: what is said of an unread part never stands beside another picture's values. The
        engine replaces the two one right after the other, values first, so a second look is nearly never needed; without agreement nothing unread is given."""
        for _ in range(3):
            looked, values = self._looked, self._values
            if looked.time is None or all(value.read_at <= looked.time for value in values.values()):
                return values, looked
        return values, replace(looked, unread=())

    @property
    def picture(self) -> tuple[int, int] | None:
        """The width and height of the last picture."""
        return self._looked.picture


class Engine:
    def __init__(self, frames: FrameInput | None = None, extensions: Iterable[Extension] = (),
                 helpers: Iterable[str | type[Helper]] = (), learn: str | Path | None = None, browser: bool = False,
                 font_set: str = "auto", keep_last_picture: bool = False, keep_samples: str | Path | None = None,
                 learned: str | Path | None = None, asking: Asking | None = None) -> None:
        """`learn` is a folder for the new items that are seen, which are then recognised. Without it, nothing is learned or written.
        `browser` says that the pictures come through a browser's screen sharing (`leafpeek.extend.from_browser`). `font_set` is the
        core's setting: `auto` reads with the letters of the computer the pictures come from, or forces `crossover` or `windows`.
        `keep_last_picture` keeps the newest picture with what was read from it, for development mode's reports; off for every other
        program. `keep_samples` is a folder for samples of the windows set's bold letters of names and stat values
        (`leafpeek.engine.samples`), kept in development mode only; without it, none are kept. `learned` is a folder of items that
        another program learned (its `learn`), used for a browser's pictures and only ever read; without it, only the pictures that
        come with LeafPeek name items there. Never name one player's folder for another player. `asking` is told what was found in each
        picture, for a program that is sent only what changed."""
        self._browser, self._font_set = browser, font_set
        self.state = StateView()
        self._frames = frames or LocalCapture()
        self._extensions = [*BUILT_IN_EXTENSIONS, *extensions]
        panels_by_name(self._extensions)  # refuses two panels with one name now, not at the first picture
        self._game = GameState(self._extensions)
        # The pictures in a row in which the status bar is drawn at a scale LeafPeek does not read (design 6.2).
        self._display = status_bar.DisplayModeCount()
        self._told = ""  # the notice of that count last given in events that were passed on; "" when none stands
        self._helpers = Running(self._game, helpers)
        self._steps = Kept()  # the answers of the readers' slow steps
        self._letters = ""  # the font set the last picture was read with
        self._learner: Learner | None = None
        self._learning_failed = False
        if learn is not None:
            try:
                self._learner = Learner(SeenItems(Path(learn)))
            except OSError:  # the file is left as it is
                log.exception("new items cannot be learned, since those learned before cannot be read")
        self._learned = LearnedPictures(Path(learned)) if learned is not None and browser else None
        self._naming_failed = False
        self._pointing = Pointing() if browser else None
        self._pointing_failed = False
        self._subscriptions = Subscriptions()
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run_to_its_end, name="leafpeek engine", daemon=True)
        self._error = ""
        self._last_time = 0.0  # when the newest observation was made, for the event about an error
        self._failing: float | None = None  # since when
        self._explained = False
        self._rate = PictureRate()
        self._before_play = BeforePlay()
        self._whereabouts = Whereabouts(twice=browser)
        self._at_channels = False  # the last picture showed "Select a world/channel"
        self._hurrying = False  # the input was asked for more pictures (`_hurry`)
        self._unknown_world = False  # whether the log said that a world's name could not be read
        self._logged: int | None = None  # the channel that the log named since the window "Change Channel" was opened
        self._named: bool | None = None  # whether a name was read since the channels came; None while none was looked for
        self._keep = keep_last_picture
        self._kept: KeptPicture | None = None
        self._picture_time: float | None = None  # when the newest picture was taken, on the frame input's clock
        self._kept_lock = threading.Lock()
        self._samples = Samples(Path(keep_samples)) if keep_samples is not None else None
        self._value_samples = ValueSamples(Path(keep_samples)) if keep_samples is not None else None
        self._samples_failed = False
        self._value_samples_failed = False
        self._asking = asking
        self._panel_of = {reader.name: reader.panel for extension in self._extensions for reader in extension.readers}
        self._needed: frozenset[str] | None = None  # the panels whose contents are read (`_need`); replaced whole, never changed in place

    def start(self) -> None:
        """Runs in the background and returns at once. Raises an error when something the input needs is missing."""
        if self._thread.ident is not None or self._stopped.is_set():
            raise RuntimeError("an engine runs only once; make a new one")
        self._frames.open()
        self._thread.start()

    def wait(self, seconds: float | None = None) -> bool:
        """Waits for the end of a recording; whether it was reached."""
        self._thread.join(seconds)
        return not self._thread.is_alive()

    def stop(self) -> None:
        self._stopped.set()
        self._frames.hurry(None)  # after `_stopped` is set: see `_hurry`
        self._frames.close()
        if self._thread.is_alive():
            self._thread.join(0.8)
        if self._thread.ident is None:  # never started: its pictures came through `process` (else `_run_to_its_end` empties it)
            self._steps = Kept()
        self._subscriptions.close(0.8)
        if self._samples is not None:
            self._samples.wait(0.8)  # a sample being written is finished, not cut off
        if self._value_samples is not None:
            self._value_samples.wait(0.8)
        with self._kept_lock:  # `_stopped` is set: no later picture is kept (`_keep_picture`)
            self._kept = self._picture_time = None

    def _kept_picture(self) -> KeptPicture | None:
        """The newest picture with what was read from it, when it was taken at most `KEPT_FOR` seconds ago; otherwise None,
        and an older one is dropped. For the host's collector only."""
        with self._kept_lock:
            if self._kept is not None and self._frames.now() - self._kept.time > KEPT_FOR:
                self._kept = None
            return self._kept

    def _newest_picture_age(self) -> float | None:
        """How many seconds ago the newest picture was taken, on the frame input's clock, even when it is too old to be kept; None
        when there is none (or the window went away since). For saying how old in a refusal."""
        with self._kept_lock:
            return None if self._picture_time is None else self._frames.now() - self._picture_time

    def subscribe(self, kinds: Iterable[str]) -> Subscription:
        """Events to fetch with `poll()`, on the program's own thread."""
        return self._subscriptions.subscribe(kinds)

    def on(self, kind: str, function: Callable[[Event], object] | None = None) -> Callable:
        """Calls a function with each event of a kind, on a thread of its own. Also works as a decorator."""
        if function is None:
            return lambda f: self.on(kind, f)
        self._subscriptions.on(kind, function)
        return function

    def _need(self, panels: Iterable[str] | None) -> None:
        """From the next picture on only these panels are read, None for all, as at first (design section 6.3). The others are still looked for. From any
        thread. For the host only, which always names the status bar: which character plays is told by it."""
        self._needed = None if panels is None else frozenset(panels)

    def _left_out(self, needed: frozenset[str] | None) -> tuple[frozenset[str], frozenset[str]]:
        """The readers of the panels that nobody needs, and the values that only they give."""
        if needed is None:
            return frozenset(), frozenset()
        readers = [reader for extension in self._extensions for reader in extension.readers]
        out = [reader for reader in readers if reader.panel not in needed]
        read = {name for reader in readers if reader.panel in needed for name in reader.produces}
        return frozenset(reader.name for reader in out), frozenset(name for reader in out for name in reader.produces) - read

    def font_set(self) -> str:
        """The font set a new picture is read with now (design section 9)."""
        return choose_set(self._font_set, self._frames.pictures_from)

    def process(self, seen: Observation, font_set: str | None = None) -> list[Event]:
        """The events of one observation, after passing them on. `start()` does this for every observation. `font_set` says which
        letters to read it with, for a program that follows pictures from another input (`leafpeek events`); by default the
        engine's own (`font_set()`). A picture sent again keeps the letters it was read with, also when the computer the pictures come from
        was named since: a line of text that went unread and is read again would look like a new message, and be counted twice."""
        areas: dict[str, ReadArea] = {}
        shown: Mapping[str, ReadArea] = areas  # for the displays; the rest of this uses only the areas of this picture
        new: list[dict] = []
        unread: list[UnreadPart] = []
        perhaps: list[UnreadPart] = []
        used = font_set or (seen.again and self._letters) or self.font_set()
        readings_seen: dict[str, Any] = {}
        readings: dict[str, Any] = {}
        if seen.pixels is None:
            if self._samples is not None:
                self._samples.no_picture()
            events = self._game.no_picture(seen.time, seen.reason)
            if seen.reason in GONE:
                self._display.clear()
            events += self._display_mode(seen.time, status_bar.Counted({}))
        else:
            self._letters = used
            unseen: set[str] = set()
            lost: set[str] = set()
            needed = self._needed  # once: the host can replace it while this picture is read
            left_out, unneeded = self._left_out(needed)
            readings_seen = analyse(seen.pixels, self._extensions, areas, self._browser, used, seen.parts, unseen, lost, self._steps, unread, needed)
            counted = self._display.seen(readings_seen, seen.pixels)
            readings_seen = counted.readings
            readings, new = self._learn(lambda learner: learner.complete(seen.pixels, readings_seen, areas, seen.again)) or (readings_seen, [])
            readings = self._name(seen.pixels, readings, areas, used)
            readings = self._point(seen, readings, areas, used)
            self._keep_sample(seen.pixels, readings_seen, areas, used)
            events = self._game.observe(seen.time, seen.window, readings, again=seen.again, unseen=frozenset(unseen), unneeded=unneeded)
            events += self._display_mode(seen.time, counted)
            if seen.parts is not None and seen.parts.places is not None:  # a panel that was not looked for is still where it was
                unnamed = {reader.name for extension in self._extensions for reader in extension.readers if reader.panel not in seen.parts.places}
                shown = {name: replace(area, reason=NOT_NEEDED) if name in left_out else area for name, area in self.state.areas().items() if name in unnamed} | areas
                # One of a panel without an area is not looked for before the next whole picture, so nobody knows whether it is still open
                perhaps = [part for part in (*self.state._looked.unread, *self.state._looked.perhaps) if part.reader in unnamed - shown.keys() - left_out]
                unread = [part for part in self.state.unread() if part.reader in (unnamed & shown.keys()) - left_out] + unread
            if self._asking is not None:
                self._asking.seen(seen.time, (seen.pixels.shape[1], seen.pixels.shape[0]), seen.parts, areas, self._panel_of, lost)
        # The status bar's panel was found, also when its level does not read, or something covers the badge by which it is found
        game = "level_badge" in areas or "level" in readings_seen and readings_seen["level"].reason == "covered"
        events += self._place(seen, self._before_play.see(seen, game), game, readings_seen)
        events += self._explain(seen)
        with extend._reading_as(self._browser, used):  # a helper can ask for the letters of the picture too
            events += self._helpers.run(seen.time, events)
        new += self._learn(lambda learner: learner.gained(events)) or []
        self._learn(lambda learner: learner.seen.save())
        events += [self._game.make("new_item", seen.time, False, item) for item in new]
        reading = self._reading_after(seen)
        self._hurry(self._at_channels and reading.state == "reading")  # not while the window is minimized, or no picture comes for long
        self.state._values, shown = self._values(), MappingProxyType(shown)
        before = {"before_play": self._before_play.on, "played": self._before_play.played}
        self.state._looked = (replace(self.state._looked, areas=shown, unread=(), perhaps=(), taken=False, over=reading.state != "reading", **before) if seen.pixels is None else
                             Looked(shown, (seen.pixels.shape[1], seen.pixels.shape[0]), seen.surface, tuple(unread), seen.time, tuple(perhaps), **before))
        self.state.reading = reading
        if seen.pixels is not None:
            self.state.picture_time = seen.time  # after the values, so that a reader never compares old values with a new time
            if not seen.again:
                self.state.new_picture_time = seen.time
        elif self.state.reading.state == "no_picture":  # not at a brief failure, which leaves `reading` as it was too
            self.state.picture_time = None
        if self._keep:
            self._keep_picture(seen, used, readings_seen, readings, areas)
        self._subscriptions.publish(events)
        self._told = self._display.notice  # only now: when a step above raises, the notice is given at the next picture
        return events

    def _display_mode(self, time: float, counted: status_bar.Counted) -> list[Event]:
        """The events that the interface is drawn at a scale LeafPeek does not read, and that this has ended (design 6.2), from what the count
        holds against what was last passed on (`_told`), so that a picture whose handling failed loses neither. They name the panel, since the
        player is told by the sentence of that panel (`leafpeek/reasons.yaml`) and not by a notice beside it."""
        events, notice = [], self._display.notice
        if self._told and self._told != notice:
            log.info("the status bar is no longer drawn at a scale LeafPeek does not read")
            events.append(self._game.make("problem_ended", time, False, {"text": self._told, "panel": status_bar.StatusBar.name}))
        if counted.began:
            log.warning("the status bar is drawn at a scale LeafPeek does not read, in %d pictures without one of a readable bar between (scales tried: %s)",
                        status_bar.PICTURES, ", ".join(f"{scale:g}" for scale in counted.scales))
        if notice and notice != self._told:
            events.append(self._game.make("problem", time, False, {"text": notice, "panel": status_bar.StatusBar.name}))
        return events

    def _place(self, seen: Observation, book: np.ndarray | None, game: bool, readings: Mapping[str, Reading]) -> list[Event]:
        """Follows the world and the channel that the player chooses before play, and the channel in play (design 6.5 and 7.4). `book`: the picture, when it shows a
        screen before play."""
        known = seen.pixels is None or before_play.book_known(seen.pixels)
        fills = seen.pixels is None or before_play.grid_known(seen.pixels)  # 2560 x 1440 is also a whole screen, on which the game can have another size
        shown = None if book is None else world_channel.read(book)
        if seen.pixels is not None:
            self._at_channels = fills and shown is not None and shown.screen == "channels"  # the world alone needs no more pictures
        if shown is not None and shown.grid:
            self._named = bool(self._named or shown.world is not None)
        elif seen.pixels is not None and (seen.parts is None or seen.parts.places is None) and not (shown is not None and shown.scroll):  # the channels are gone
            if self._named is False and not self._unknown_world:  # one picture without the name says nothing: something may have covered it for a moment
                self._unknown_world = True
                log.info("the world's name on the channel screen cannot be read: LeafPeek does not know this world yet, or something covers the name")
            self._named = None
        where = self._whereabouts
        before = where.server, where.channel
        if (window := readings.get("channel_window")) is not None and window.reason == "not_open":
            self._logged = None
        # Only where pictures without a status bar end the world, and only while one is known
        in_shop = (known and not fills and not game and book is None and not seen.again and where.server is not None and (seen.parts is None or seen.parts.places is None)
                   and cash_shop.in_sight(seen.pixels))
        if where.see(seen, shown, game, known, fills, self._look(seen, readings), in_shop):
            log.info("world %s, %s", where.server, "chosen at login; which channel could not be told" if where.channel is None else f"channel {where.channel} chosen at login")
        elif where.in_window and where.channel != self._logged:  # once for each time it is opened, also when the mouse on a button hides the channel meanwhile
            self._logged = where.channel
            log.info("channel %s, from the change-channel window", where.channel)
        if (where.server, where.channel) == before:
            return []
        since = None if where.channel is None else where.since
        return [self._game.make("whereabouts_changed", seen.time, False, {"server": where.server, "channel": where.channel, "since": since})]

    @staticmethod
    def _look(seen: Observation, readings: Mapping[str, Reading]) -> Look | None:
        """What a picture shows of play, for the channel (`Whereabouts`). The readings are this picture's own, not those accepted before."""
        light = None if seen.pixels is None or seen.again else bright(seen.pixels, seen.parts)
        if light is None:
            return None
        title, window = (found.value if (found := readings.get(name)) is not None else None for name in ("map", "channel_window"))
        return Look(light, None if title is None else (title.street, title.name), window)

    def _hurry(self, on: bool) -> None:
        """Asks the input for more pictures while the player chooses a channel (design 6.5), when that begins and when it ends. `stop` can come from
        another thread at any moment and ends it too, so whether it came is asked after the input was told."""
        if on == self._hurrying:
            return
        self._hurrying = on
        self._frames.hurry(CHANNEL_RATE if on else None)
        if on and self._stopped.is_set():
            self._frames.hurry(None)

    def _values(self) -> Mapping[str, Accepted]:
        """What programs read: the game state's values, and beside them the world and the channel, which no identity check ends."""
        values, where = self._game.snapshot(), self._whereabouts
        known = {} if where.server is None else {"server": Accepted(where.server, where.read_at, False)}
        if where.channel is not None:
            known["channel"] = Accepted(where.channel, where.channel_at, where.in_window)
        return MappingProxyType({**values, **known}) if known else values

    def _keep_picture(self, seen: Observation, used: str, readings_seen: Mapping[str, Any], readings: Mapping[str, Any],
                      areas: Mapping[str, ReadArea]) -> None:
        """Keeps this picture with what was read from it, or drops the kept one when the window is gone or it is too old."""
        with self._kept_lock:
            if self._stopped.is_set():  # an analysis that ends after `stop` keeps nothing
                return
            if seen.pixels is not None:
                self._kept = KeptPicture(seen.time, seen.window, seen.pixels, used, self._frames.pictures_from,
                                         MappingProxyType(dict(readings_seen)),
                                         MappingProxyType({n: r for n, r in readings.items() if readings_seen.get(n) != r}),
                                         MappingProxyType(areas), self.state._values)
                self._picture_time = seen.time
            elif seen.reason in GONE:
                self._kept = self._picture_time = None
            elif self._kept is not None and seen.time - self._kept.time > KEPT_FOR:
                self._kept = None

    def _keep_sample(self, pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea], used: str) -> None:
        """Keeps samples of the bold name letters and of the stat values' letters, in development mode. An error, such as a full disk, must not stop the reading."""
        if self._samples is None:
            return
        try:
            self._samples.keep(pixels, readings, areas, used)
        except Exception:
            if not self._samples_failed:
                log.exception("a sample of the bold letters could not be kept in %s", self._samples.folder)
            self._samples_failed = True
        if self._value_samples is None:
            return
        try:
            self._value_samples.keep(pixels, readings, areas, used)
        except Exception:
            if not self._value_samples_failed:
                log.exception("a sample of the stat values' letters could not be kept in %s", self._value_samples.folder)
            self._value_samples_failed = True

    def _learn(self, step: Callable[[Learner], Any]) -> Any:
        """What a step of learning answers, or None when nothing is learned. An error, such as a full disk, must not stop the reading."""
        if self._learner is None:
            return None
        try:
            return step(self._learner)
        except Exception:
            if not self._learning_failed:
                log.exception("new items could not be learned")
            self._learning_failed = True
            return None

    def _name(self, pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea], used: str) -> Mapping[str, Reading]:
        """The readings with the open inventory's items named by the pictures another program learned (`learned`). An error must not stop
        the reading: the readings then stay as they are."""
        if self._learned is None or "inventory" not in areas or readings["inventory"].value is None:
            return readings
        try:
            self._learned.refresh()
            return name_learned(pixels, readings, areas, self._learned, used)
        except Exception:
            if not self._naming_failed:
                log.exception("the learned items could not be used")
            self._naming_failed = True
            return readings

    def _point(self, seen: Observation, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea], used: str) -> Mapping[str, Reading]:
        """The readings with the name of the inventory's slot under the mouse, where a browser's picture does not say which of several items it is
        (`Pointing`). An error must not stop the reading: the readings then stay as they are."""
        if self._pointing is None:
            return readings
        try:
            return self._pointing.name(seen.pixels, readings, areas, seen.again, used)
        except Exception:
            if not self._pointing_failed:
                log.exception("the item under the mouse could not be named")
            self._pointing_failed = True
            return readings

    def _reading_after(self, seen: Observation) -> ReadingStatus:
        """How reading goes after this observation. A brief failure changes nothing until the engine's notice is due: it reads
        `_failing` after `_explain` has run for this observation, so both use the same clock and `FAILING`."""
        if seen.pixels is not None:
            return ReadingStatus("reading", None, self._rate.picture(seen.time))
        if seen.reason in BRIEF and self._failing is not None and seen.time - self._failing < FAILING:
            return self.state.reading
        self._rate.end()
        return ReadingStatus("no_picture", seen.reason, None)

    def _explain(self, seen: Observation) -> list[Event]:
        """Says once why there are no pictures of a window that could be seen. On Mac, only one program at a time can take them."""
        if seen.reason not in BRIEF:
            self._failing, self._explained = None, False
            return []
        self._failing = seen.time if self._failing is None else self._failing
        if self._explained or seen.time - self._failing < FAILING:
            return []
        self._explained = True
        return self._game.report(seen.time, "No pictures of the game are arriving. Perhaps another program, such as a second LeafPeek, "
                                            "is taking pictures of it; only one can at a time.")

    def _run_to_its_end(self) -> None:
        try:
            self._run()
        finally:  # no picture is being read any more, so the kept answers, up to 10 MB, are let go
            self._steps = Kept()

    def _run(self) -> None:
        while not self._stopped.is_set():
            handled = self._take(lambda: self._frames.next(self._stopped))
            if handled is None:
                return
            if not handled:
                self._stopped.wait(0.1)

    def _take(self, find: Callable[[], Observation | None]) -> bool | None:
        """Handles the observation that `find` gives. Whether it could be handled, or None when there is none or the engine has stopped."""
        try:
            seen = find()
            if seen is None or self._stopped.is_set():  # stopping ends a waiting capture with a failure that means nothing
                return None
            self._last_time = seen.time
            self.process(seen)
            self._error = ""
            return True
        except Exception as error:  # one bad picture must not end the engine
            self._at_channels = False
            self._hurry(False)  # one that fails each time must not be tried twice as often
            text = f"{type(error).__name__}: {error}"
            if text != self._error:  # say it once, not four times a second
                log.exception("the engine could not handle a picture")
                self._subscriptions.publish(self._game.report(self._last_time, text))
            self._error = text
            return False

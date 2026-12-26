"""The world and the channel the character is on, as chosen on the screens before play or read from the game's window "Change Channel", and how long that is known
(design section 7.4)."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from leafpeek.builtin.change_channel import ChannelWindow
from leafpeek.builtin.world_channel import Seen, box_over
from leafpeek.engine.inputs import Observation
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason

# Seconds between the last picture of the channels and the first one of the characters, within which the player cannot have chosen anything else.
# With the box "Connecting to server" the game was already on its way; going to another world takes longer than this too.
WITH_BOX = 1.25  # for the world
CHANNEL_WITH_BOX = 0.6  # and for the channel: a refusal and a second double click do not fit into it
WITHOUT_BOX = 0.35
NO_PICTURES = 1.25  # seconds without a picture, but for a minimized window, after which the channel may be another one
NO_PICTURES_WORLD = 5.0  # seconds since the game was last seen, if pictures were missing: logging out and entering again took 8.5 at the quickest
UNKNOWN_WORLD = 2.5  # the same from a screen before play, in pictures that show nothing known: black ones took 1.5 before the game, and "Back" leads to another world.
# It ends the channel too when play is not seen to begin, as with something over the status bar
NOTHING_NEW = 1.75  # seconds before play with the same picture sent again, for the channel and the ring: two logins took 1.26 and 1.52 over a black screen, whose pictures can be alike
TWICE = 2  # new pictures in a row that must show the same, where nothing else confirms it

# In play. A change of channel turned the screen dark for at least 1.52 seconds on a Mac, 2.02 from the last bright picture to the first, and 1.32 and 1.85 to 2.11 on Windows; ten portals took 1.00 to 1.37
BETWEEN_LOOKS = 1.25  # seconds between two looks, within which no change can have passed unseen
WITHOUT_GAME = 1.5  # seconds since the game was last seen bright: within them a change is not over, also not beside a portal
JUST_BEFORE = 0.5  # seconds between two bright looks, within which the first one's map name counts for the second
# The screen is dark, on the way to another map or channel, when fewer than so many pixels of the rows with the status bar are so bright. The game's white is 250 or more in
# play, also as a browser sends it, and 226 at most while the screen fades. In its own place alone the bar has 104 white pixels at least
BAR_ROWS, WHITE, WHITES = 60, 240, 50


def bright(pixels: np.ndarray, parts: Parts | None) -> bool | None:
    """Whether this picture shows the game as in play, and not dark. None when the status bar's place was not sent, as the rest of such a picture is black, and for what is
    no picture in whole bytes of three colours."""
    if pixels.ndim != 3 or pixels.shape[2] != 3 or pixels.dtype != np.uint8 or not pixels.size:
        return None
    if parts is not None and parts.places is not None and "status_bar" not in parts.places:
        return None
    rows = pixels[-2 * BAR_ROWS::2, ::2] if pixels.shape[0] >= 1440 else pixels[-BAR_ROWS:]
    return cv2.countNonZero(cv2.inRange(cv2.cvtColor(np.ascontiguousarray(rows), cv2.COLOR_BGR2GRAY), WHITE, 255)) >= WHITES


@dataclass(frozen=True)
class Look:
    """What a new picture shows of play. One sent again is no look, nor one without the status bar's place."""

    bright: bool
    map: tuple[str, str] | None = None  # the street and the name on the minimap; None when they were not read
    window: ChannelWindow | None = None


class Whereabouts:
    """Kept by the engine, which tells it each observation. It has no clock of its own.

    What the player chose is only a choice while the channels are in sight, and counts with the first picture whose sign says "Select a
    character". A wrong world or channel is worse than none, so whatever leaves room for another choice drops it: each picture of the
    channels must show the same world and the same ring as the one before it.

    A change of character leads from the game to the characters without the channels, so the world stays then, if pictures came all the while.

    A picture sent again counts as a picture for the world: a sender cannot tell a game that stands still from a share that gives nothing (the spec's section 9).
    For the channel it does so for `NOTHING_NEW` before play.

    In play the channel has rules of its own (`_follow`), since the player can change it there: it stays only while no change can have happened. A picture sent again
    says nothing there, and neither does a minimized window: the click can have come just before."""

    def __init__(self, twice: bool = False) -> None:
        """`twice`: two new pictures in a row must read the same in the window "Change Channel", as where colours are not exact."""
        self._twice = twice
        self._window: int | None = None  # the number of the game's window
        self._pictures_until: float | None = None  # when there last was a picture that could show these screens or the game, or a minimized window
        self._new_at = 0.0  # as `_pictures_until`, but a picture sent again does not count
        self._screen_at = 0.0  # when a screen before play was last seen, moved on by the time the window was minimized
        self._told_at = 0.0  # when the game, its Cash Shop or a screen before play was last seen, moved on by the time the window was minimized
        self._forget()

    def _forget(self) -> None:
        self.server: str | None = None
        self.channel: int | None = None
        self.read_at = 0.0  # when the last picture that showed the world was taken
        self.channel_at = 0.0  # and the channel
        self.in_window = False  # the last picture showed the channel in the window "Change Channel"
        self._end_play()
        self._at_characters = False  # the characters' screen is in sight since the picture that made the world known
        self._playing = False  # the game was seen, and no screen before play since
        self._game_at = 0.0  # when the game was last seen, moved on by the time the window was minimized
        self._missed = False  # since then no pictures came for longer than `NO_PICTURES`
        self._drop()

    def _end_play(self) -> None:
        self._looked_at: float | None = None  # when there last was a look; None until the game was seen bright
        self._bright_at = 0.0  # when the game was last seen bright
        self._dark = False  # it was dark since
        self._map: tuple[str, str] | None = None  # the map's name in the last bright picture before that
        self._read_map: tuple[str, str] | None = None  # the name that the last look itself showed, if it was bright
        self._in_window: ChannelWindow | None = None  # what the last look read in the window
        # When the channel can last have changed in play, also while it is not known: whatever was seen from then on was on the channel that is read next
        self.since: float | None = None

    def _drop(self) -> None:
        self._world: str | None = None
        self._worlds = 0  # new pictures in a row that showed it
        self._ring: int | None = None
        self._rings = 0
        self._sure = False  # the ring was seen together with the box, or in enough new pictures
        self._box = False  # the last picture of the channels showed the box, and not over a part of the ring
        self._last = 0.0  # when that one was taken
        self._gone = False  # the channels' scroll is gone, and it went in time

    def see(self, seen: Observation, shown: Seen | None, game: bool, known: bool, fills: bool = True, look: Look | None = None, cash_shop: bool = False) -> bool:
        """Whether a world was entered with this observation. `shown`: what the screen before play shows, None when it is none. `game`: the status bar
        was found. `known`: these screens would be recognised in a picture of this size. One of another size counts as none, since on a Mac a window
        has such sizes while it is being minimized. When it keeps one for longer than `NO_PICTURES`, the player could log out unnoticed.
        `fills`: a picture of this size is taken to be the game at its own size. Otherwise the game may be drawn at another size in it, where these
        screens would not be recognised: so pictures that show neither them nor the status bar end the world after `NO_PICTURES_WORLD` or, from a screen
        before play, `UNKNOWN_WORLD`, and there the channel at once. `look`: what the picture shows of play, None when it is no look. `cash_shop`: it shows
        the Cash Shop, from which no other world can be entered. In play the 5 seconds then begin anew, if they are not over yet and the
        picture is a new one: a share that stalls sends the last one again and again, while the player can log in to another world."""
        whole = seen.pixels is not None and (seen.parts is None or seen.parts.places is None)
        if seen.reason is CaptureReason.WINDOW_GONE or seen.window is not None and seen.window.id != self._window:
            self._forget()
            self._window, self._pictures_until = None if seen.window is None else seen.window.id, None
        minimized = seen.reason is CaptureReason.MINIMIZED
        self._wait(seen, minimized or known and (whole or game), minimized, known)
        self._follow(seen.time, look if known else None, game)
        if seen.pixels is None or not known:
            return False
        if game or shown is not None:
            self._told_at = seen.time
        if game:
            self._at_characters, self._playing, self._game_at, self._missed = False, True, seen.time, False
            self._drop()
        elif not whole:
            pass  # only some places were sent, and these screens' are not among them
        elif shown is None:
            if not fills:
                if not self._playing:
                    self.channel = None  # known from another size, and these pictures cannot tell whether it still holds
                if seen.time - self._told_at > (NO_PICTURES_WORLD if self._playing else UNKNOWN_WORLD):
                    self.server = None
                elif cash_shop and self._playing and not seen.again:  # a share that stalls sends the shop for as long as it likes
                    self._told_at = seen.time
            self._at_characters = False
            self._drop()
        else:
            return self._before_play(seen, shown)
        return False

    def _before_play(self, seen: Observation, shown: Seen) -> bool:
        """One picture of the login, the channels or the characters."""
        self._screen_at = seen.time
        if self._missed:  # the way here from the game was not seen, and may have led over the login or the channels
            self.server = None
        if self._playing:  # the character may come back on another channel
            self.channel = None
        self._playing = False
        self._end_play()
        if shown.screen == "channels":
            self.server = self.channel = None
            self._at_characters = False
            self._choose(seen, shown)
        elif shown.screen == "characters":
            return self._arrive(seen.time)
        elif shown.screen == "login":
            self._forget()
        else:  # the sign is covered, or fades to black. No other world can be chosen without the scroll in sight, so what is known stays
            self._drop()
        return False

    def _follow(self, time: float, look: Look | None, game: bool) -> None:
        """The channel in play, which begins with the first bright picture of the game. It ends when a change can have happened, and is read anew from the window."""
        self.in_window = False
        begun = self._looked_at is not None
        if begun and (time - self._looked_at > BETWEEN_LOOKS or time - self._bright_at > WITHOUT_GAME):
            self.channel, self.since = None, time
        if look is None or not begun and not (look.bright and game):
            return
        name = look.map
        if name is None and begun and time - self._looked_at <= JUST_BEFORE:  # a fade that has just begun: still bright, but the name does not read any more
            name = self._read_map
        self._looked_at, self.since = time, self.since if begun else time
        read, self._in_window = self._in_window, look.window
        self._read_map = look.map if look.bright else None  # never handed on further: at a slow rate a whole portal can hide between two looks
        if not look.bright:
            self._dark = True
        elif not game:  # something covers the status bar
            self._map = self._map if self._dark else name
        else:
            if self._dark and (self._map is None or look.map is None or look.map == self._map):  # a change of channel comes back to the same map
                self.channel, self.since = None, time
            self._bright_at, self._dark, self._map = time, False, name
            if look.window is not None and (not self._twice or look.window == read):
                if self.server not in (None, look.window.server) or self.channel not in (None, look.window.channel):
                    self.since = time  # what was known was wrong, so nobody knows when it changed
                self.server, self.channel, self.in_window = look.window.server, look.window.channel, True
                self.read_at = self.channel_at = time

    def _wait(self, seen: Observation, tells: bool, minimized: bool, known: bool) -> None:
        """Ends what may have changed while no pictures came. `tells`: this observation says that nothing was chosen unnoticed until now."""
        time = seen.time
        without = 0.0 if self._pictures_until is None else time - self._pictures_until
        if without > NO_PICTURES:
            self.channel, self._missed = None, True
            self._drop()
        elif minimized:  # the player can do nothing meanwhile
            self._game_at += without
            self._told_at += without
            self._screen_at += without
            self._new_at += without
        if self._looked_at is None and (time - self._new_at > NOTHING_NEW or time - self._screen_at > UNKNOWN_WORLD):  # another channel can have been chosen unseen
            self.channel, self._ring, self._rings, self._sure = None, None, 0, False
        # From the characters it is not far to another world. A black screen does not prove that the game follows, nor that it was there just before
        if self._missed and (not self._playing or not known or time - self._game_at > NO_PICTURES_WORLD):
            self.server = None
        if tells or self._pictures_until is None:
            if self._pictures_until is None or not (seen.again or minimized):
                self._new_at = time
            self._pictures_until = time

    def _choose(self, seen: Observation, shown: Seen) -> None:
        """One picture whose sign says "Select a world/channel"."""
        if shown.scroll is False and self._world is not None:  # the sign lags: the characters are there already
            if not self._gone:
                self._leave(seen.time)
            return
        if self._gone or shown.world is None or shown.world != self._world:  # also a scroll without a name, and one that cannot be told
            self._drop()
            if shown.world is None:
                return
            self._world = shown.world
        new = int(not seen.again)  # the last picture sent once more is no second look
        self._worlds = max(1, self._worlds + new)
        if shown.ring is None or shown.ring != self._ring:
            self._ring, self._rings, self._sure = shown.ring, 0, False
        if shown.ring is not None:
            self._rings = max(1, self._rings + new)
            self._sure = self._sure or shown.connecting or self._rings >= TWICE
        # A ring that the box hides in part gets no more time than one without the box, so that a refusal and another choice never fit in
        self._box = shown.connecting and not (shown.ring is not None and box_over(shown.ring))
        self._last = seen.time

    def _leave(self, time: float) -> None:
        """The characters came at this time: what of the choice cannot have changed since the last picture of it."""
        waited = time - self._last
        if waited > WITH_BOX:
            self._drop()
            return
        self._gone = True
        sure = self._sure
        if waited > (CHANNEL_WITH_BOX if self._box else WITHOUT_BOX):
            self._ring, self._sure = None, False
        if not self._sure:
            self._ring = None
        if not sure and self._worlds < TWICE:
            self._drop()

    def _arrive(self, time: float) -> bool:
        """The sign says "Select a character". Whether that made a world known."""
        if self._at_characters:
            return False
        if self.server is not None:  # neither the login nor the channels were seen since it was chosen: a change of character
            self.channel = None
            return False
        if self._world is not None and not self._gone:
            self._leave(time)
        world, channel, read_at = self._world, self._ring, self._last
        self._forget()
        self._at_characters = True
        if world is not None:
            self.server, self.channel, self.read_at, self.channel_at = world, channel, read_at, read_at
        return world is not None

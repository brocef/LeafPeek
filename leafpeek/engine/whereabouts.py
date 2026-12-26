"""The world and the channel the character is on, as chosen on the screens before play, and how long that is known (design section 7.4)."""

from __future__ import annotations

from leafpeek.builtin.world_channel import Seen
from leafpeek.engine.inputs import Observation
from leafpeek.platform.base import CaptureReason

# Seconds between the last picture of the channels and the first one of the characters, within which the player cannot have chosen anything else.
# With the box "Connecting to server" the game was already on its way; going to another world takes longer than this too.
WITH_BOX = 1.25
WITHOUT_BOX = 0.35
NO_PICTURES = 1.25  # seconds without a picture, but for a minimized window, after which the channel may be another one
NO_PICTURES_WORLD = 5.0  # the same for the world in play: logging out and entering again took 8.5 seconds at the quickest
TWICE = 2  # new pictures in a row that must show the same, where nothing else confirms it


class Whereabouts:
    """Kept by the engine, which tells it each observation. It has no clock of its own.

    What the player chose is only a choice while the channels are in sight, and counts with the first picture whose sign says "Select a
    character". A wrong world or channel is worse than none, so whatever leaves room for another choice drops it: each picture of the
    channels must show the same world and the same ring as the one before it.

    A change of character leads from the game to the characters without the channels, so the world stays then, if pictures came all the while."""

    def __init__(self) -> None:
        self._window: int | None = None  # the number of the game's window
        self._pictures_until: float | None = None  # when there last was a picture that could show these screens or the game, or a minimized window
        self._forget()

    def _forget(self) -> None:
        self.server: str | None = None
        self.channel: int | None = None
        self.read_at = 0.0  # when the last picture that showed the world was taken
        self._at_characters = False  # the characters' screen is in sight since the picture that made the world known, or kept it
        self._playing = False  # the game was seen, and no screen before play since
        self._unseen = 0.0  # seconds without pictures since the game was last seen, of each time longer than `NO_PICTURES`
        self._drop()

    def _drop(self) -> None:
        self._world: str | None = None
        self._worlds = 0  # new pictures in a row that showed it
        self._ring: int | None = None
        self._rings = 0
        self._sure = False  # the ring was seen together with the box, or in enough new pictures
        self._box = False  # the last picture of the channels showed the box
        self._last = 0.0  # when that one was taken
        self._gone = False  # the channels' scroll is gone, and it went in time

    def see(self, seen: Observation, shown: Seen | None, game: bool, known: bool) -> bool:
        """Whether a world was entered with this observation. `shown`: what the screen before play shows, None when it is none. `game`: the status bar
        was found. `known`: these screens would be recognised in a picture of this size, though perhaps not the channel."""
        whole = seen.pixels is not None and (seen.parts is None or seen.parts.places is None)
        if seen.reason is CaptureReason.WINDOW_GONE or seen.window is not None and seen.window.id != self._window:
            self._forget()
            self._window, self._pictures_until = None if seen.window is None else seen.window.id, None
        self._wait(seen.time, whole or game or seen.reason is CaptureReason.MINIMIZED)
        if seen.pixels is None:
            return False
        if not known:  # the player could log out and choose another world unnoticed
            self._forget()
        elif game:
            self._at_characters, self._playing, self._unseen = False, True, 0.0
            self._drop()
        elif not whole:
            pass  # only some places were sent, and these screens' are not among them
        elif shown is None:
            self._at_characters = False
            self._drop()
        else:
            return self._before_play(seen, shown)
        return False

    def _before_play(self, seen: Observation, shown: Seen) -> bool:
        """One picture of the login, the channels or the characters."""
        if self._unseen:  # the way here from the game was not seen, and may have led over the login or the channels
            self.server = None
        if self._playing:  # the character may come back on another channel
            self.channel = None
        self._playing = False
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

    def _wait(self, time: float, tells: bool) -> None:
        """Ends what may have changed while no pictures came. `tells`: this observation says that nothing was chosen unnoticed until now."""
        without = 0.0 if self._pictures_until is None else time - self._pictures_until
        if without > NO_PICTURES:
            self.channel = None
            self._drop()
            # From the characters it is not far to another world. The black screen after them does not prove that the game follows
            if not self._playing or self._unseen + without > NO_PICTURES_WORLD:
                self.server = None
        if tells and without > NO_PICTURES:
            self._unseen += without
        if tells or self._pictures_until is None:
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
        self._box, self._last = shown.connecting, seen.time

    def _leave(self, time: float) -> None:
        """The characters came at this time: what of the choice cannot have changed since the last picture of it."""
        waited = time - self._last
        if waited > WITH_BOX:
            self._drop()
            return
        self._gone = True
        sure = self._sure
        if waited > WITHOUT_BOX and not self._box:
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
            self._at_characters = True
            return False
        if self._world is not None and not self._gone:
            self._leave(time)
        world, channel, read_at = self._world, self._ring, self._last
        self._forget()
        self._at_characters = True
        if world is not None:
            self.server, self.channel, self.read_at = world, channel, read_at
        return world is not None

"""The extension interface (design section 12.6): how panels, readers and checks are added to LeafPeek.

The built-in status bar is written with exactly these classes. Every position is in pixels of a frame whose interface is drawn at
1×; other scales are not supported yet.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from contextlib import contextmanager
from contextvars import ContextVar
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np


_BROWSER: ContextVar[bool] = ContextVar("leafpeek_from_browser", default=False)


def from_browser() -> bool:
    """Whether the picture being read came through a browser's screen sharing, whose colours are near the game's but not
    exact. The program that supplies the pictures says so (`analyse(..., browser=True)`), and the engine's helpers
    get the same answer; outside these, and for the Mac's own capture, it is False. A reader may use rules that tolerate near
    colours only when it is True. A cached function must not depend on it unless it is part of the cache's key."""
    return _BROWSER.get()


_FONT_SET: ContextVar[str] = ContextVar("leafpeek_font_set", default="crossover")


def font_set() -> str:
    """The font set for the text the operating system draws in the picture being read: "crossover" (the Mac's) or "windows"
    (design section 9). The program that supplies the pictures says so (`analyse(..., font_set=...)`). The engine's helpers
    run with the set of the picture they follow; outside these and `analyse` it is "crossover". A cached function must
    not depend on it unless it is part of the cache's key."""
    return _FONT_SET.get()


@contextmanager
def _reading_as(browser: bool, font_set: str = "crossover") -> Iterator[None]:
    """What `from_browser()` and `font_set()` answer inside the `with`. Not part of the extension interface: `analyse` uses it, and so
    do the step after it that reads the counts of the items it names (`leafpeek.engine.learning.name_learned`) and the engine, for its
    helpers."""
    token, letters = _BROWSER.set(browser), _FONT_SET.set(font_set)
    try:
        yield
    finally:
        _FONT_SET.reset(letters)
        _BROWSER.reset(token)


@dataclass(frozen=True, eq=False)
class Frame:
    """The picture being read, as `analyse` gives it to the readers (the interface at its normal size, read-only), and notes
    that last only while it is read, through which the built-in readers share what they work out from it, so that it is
    worked out once a picture rather than once a reader. Not part of the extension interface (design section 6.4: a reader
    reads one area); only the engine and the built-in readers use it, through `_frame`. A note's key is an object private to
    the module that writes it, so no other code can change it."""

    pixels: np.ndarray
    notes: dict[object, Any] = field(default_factory=dict)
    start: tuple[int, int] | None = None  # at double size, the row and column where the 2 x 2 blocks of the interface begin; None at normal size

    def place(self, area: np.ndarray) -> tuple[int, int] | None:
        """Where an area lies in the picture (its top and left) when it is a piece cut from it, as a reader is given its
        area; None for anything else, such as a copy."""
        whole = self.pixels
        if (area.ndim != whole.ndim or area.shape[2:] != whole.shape[2:] or area.strides != whole.strides or area.dtype != whole.dtype
                or not area.size):
            return None
        start, base = area.__array_interface__["data"][0], whole.__array_interface__["data"][0]
        top, rest = divmod(start - base, whole.strides[0])
        left, within = divmod(rest, whole.strides[1])
        if start < base or within or not (0 <= left and top + area.shape[0] <= whole.shape[0] and left + area.shape[1] <= whole.shape[1]):
            return None
        return int(top), int(left)


_FRAME: ContextVar[Frame | None] = ContextVar("leafpeek_frame", default=None)
_HIDDEN: Any = object()  # in place of the picture while a step runs whose answers are kept (`leafpeek.engine.kept`)


def _frame() -> Frame | None:
    """The picture being read and its notes, while `analyse` runs the readers; None outside it, and for code that runs
    elsewhere (a reader then works out alone what it needs). For the engine and the built-in readers only. A step whose answers are
    kept (`leafpeek.engine.kept`) must be given all it needs, so asking there is an error."""
    frame = _FRAME.get()
    if frame is _HIDDEN:
        raise RuntimeError("a step whose answers are kept cannot ask for the picture: give it what it needs")
    return frame


@dataclass(frozen=True)
class Unread:
    """One part that a reader could not read, and why, for the player and for whoever looks for a fault (design section 6.4).

    `part`, `code` and every word in `facts` are words that the reader's extension declares (`Extension.reasons`); any other fact is a whole
    number. So **no text read from the game can be in one**. The engine leaves out one that says anything else; nothing is checked here, since an
    error in a reader would lose all that it read."""

    part: str  # such as "stat"
    code: str  # why, such as "value_unread"
    facts: tuple[tuple[str, int | str], ...] = ()  # such as (("line", 4), ("stat", "Knockback Chance"))
    # x, y, width and height: in the reader's area, or in the picture where a panel's `locate` says it, in pixels of the interface
    place: tuple[int, int, int, int] | None = None


@dataclass(frozen=True)
class Reading:
    """A value read from a frame, or None and the reason there is none. Readers never guess.

    Values are kept and compared later, so they must be of a kind that cannot change: numbers, text, tuples, frozensets, and so on.
    `unread` says which parts did not read, also beside a value. Two readings with the same value and reason are equal whatever it says."""

    value: Any = None
    reason: str = ""
    unread: tuple[Unread, ...] = field(default=(), compare=False)

    def __post_init__(self) -> None:
        hash(self.value)  # raises TypeError for lists, arrays and other values that can change

    @classmethod
    def of(cls, value: Any, unread: tuple[Unread, ...] = ()) -> Reading:
        return cls(value=value, unread=unread)

    @classmethod
    def none(cls, reason: str, unread: tuple[Unread, ...] = ()) -> Reading:
        return cls(reason=reason, unread=unread)


@dataclass(frozen=True)
class AreaSpec:
    """A rectangle relative to its panel's place."""

    x: int
    y: int
    width: int
    height: int
    cut: bool = False  # whether it may end at the picture's right and lower edge, as for a panel whose size varies


@dataclass(frozen=True)
class PanelPlace:
    """Where a panel is in the frame."""

    x: int
    y: int


class PanelDefinition(ABC):
    name: str
    areas: Mapping[str, AreaSpec]
    # Whether `locate` asks its picture for nothing but its `shape` and pieces of it (`pixels[rows, columns]`), so that it can be given one of
    # which only those pieces are made (`leafpeek.engine.analysis._Halved`). Not part of the extension interface.
    _asks_for_pieces = False

    @abstractmethod
    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        """The panel's place, or a reading with the reason it cannot be read."""

    def _in_a_part(self, pixels: np.ndarray, found: PanelPlace) -> Sequence[PanelPlace]:
        """Where the panel can be in a picture that is black where nothing was sent (design section 6.3), when `locate` found it at `found`.
        Not part of the extension interface: only for a built-in panel whose place `locate` tells by black parts of the picture."""
        return [found]


class Reader(ABC):
    name: str
    panel: str
    area: str
    produces: Sequence[str]

    @abstractmethod
    def read(self, area: np.ndarray) -> dict[str, Reading]:
        """Every value in `produces`, from the area's pixels (blue-green-red, read-only)."""


def never(old: Any, new: Any) -> bool:
    return False


def same_or_back(old: Any, held: Any, later: Any) -> str:
    """Confirms a held change that is read again, and drops it when the old value is."""
    return "confirm" if later == held else "back" if later == old else "undecided"


@dataclass(frozen=True)
class ValueDefinition:
    """How changes of one value are accepted (design section 7.2). A value without a definition is accepted at once."""

    name: str
    # It tells characters apart (design 7.4). Only the first value marked so counts, and the engine puts the built-in ones first:
    # `character_name_folded`. An extension that reads the name itself gives that value too, not only `character_name`.
    identity: bool = False
    frequent: bool = False  # it changes many times a minute
    announced: bool = True  # its changes are events; otherwise only helpers and snapshots see it
    is_unusual: Callable[[Any, Any], bool] = never  # must a change wait for a later reading?
    resolve: Callable[[Any, Any, Any], str] = same_or_back  # "confirm", "back" or "undecided"


class GroupCheck(ABC):
    """Values from one frame that must agree, and that are accepted together. When they do not agree, all of them become None."""

    values: Sequence[str]
    frequent: bool = False  # they change many times a minute

    @abstractmethod
    def agrees(self, values: dict[str, Any]) -> bool:
        """Called only when every value was read."""

    def is_unusual(self, old: dict[str, Any], new: dict[str, Any]) -> bool:
        return False

    def resolve(self, old: dict[str, Any], held: dict[str, Any], later: dict[str, Any]) -> str:
        """"confirm", "back" or "undecided", as for a ValueDefinition."""
        return same_or_back(old, held, later)

    def complete(self, old: dict[str, Any] | None, read: dict[str, Any]) -> dict[str, Any] | None:
        """All the values, worked out from the accepted ones and those that were read, when some were not. None when that is not certain enough.
        `old` is None when nothing of the group is accepted yet. A value in the answer may be None when it is not known; the snapshot then
        leaves it out."""
        return None

    def identity_signal(self, old: dict[str, Any], new: dict[str, Any]) -> bool:
        """Whether this may be a different character. A value not read in this frame is None in `new`."""
        return False

    def continuity(self, old: dict[str, Any], new: dict[str, Any]) -> bool | None:
        """Whether this looks like the same character, or None when the values do not tell. A value not read in this frame is None in `new`."""
        return None


_WORD = re.compile(r"[a-z][a-z0-9_]{0,39}")


@dataclass(frozen=True)
class Reasons:
    """What the panels and readers of an extension may say of a part that they could not read (`Unread`)."""

    parts: Mapping[str, Collection[str]] = field(default_factory=dict)  # each part, with its codes
    facts: Mapping[str, Collection[str] | None] = field(default_factory=dict)  # each fact, with the words it can be; None for a whole number

    def __post_init__(self) -> None:
        """Refuses what could not be told apart from text of the game: a word list that is one text, or a name that is no plain word."""
        for word in (*self.parts, *(code for codes in self.parts.values() for code in _listed(codes)), *self.facts):
            if not isinstance(word, str) or not _WORD.fullmatch(word):
                raise ValueError(f"a part, a code or a fact must be a word of small letters, digits and _, not {word!r}")
        for name, words in self.facts.items():
            if words is not None and not all(isinstance(word, str) and word for word in _listed(words)):
                raise ValueError(f"the fact {name!r} must be a whole number (None) or one of a list of words")

    def allow(self, one: Unread) -> bool:
        """Whether everything this says was declared."""
        return one.code in self.parts.get(one.part, ()) and all(
            name in self.facts and (type(fact) is int if self.facts[name] is None else type(fact) is str and fact in self.facts[name])
            for name, fact in one.facts)


def _listed(words: Collection[str]) -> Collection[str]:
    if not isinstance(words, (tuple, list, set, frozenset)):
        raise ValueError(f"a list of words is needed, not {type(words).__name__}")
    return words


@dataclass(frozen=True)
class Extension:
    name: str
    panels: Sequence[PanelDefinition] = field(default_factory=tuple)
    readers: Sequence[Reader] = field(default_factory=tuple)
    checks: Sequence[GroupCheck] = field(default_factory=tuple)
    values: Sequence[ValueDefinition] = field(default_factory=tuple)
    reasons: Reasons = field(default=Reasons(), hash=False)  # what its panels and readers may say of a part they could not read

    def __post_init__(self) -> None:
        """Refuses parts without usable names, so that the mistake shows where it was made."""
        for part in self.panels:
            if not isinstance(getattr(part, "name", None), str):
                raise TypeError(f"{type(part).__name__} in extension {self.name!r} must have a `name` that is text")
        for parts, needed in ((self.readers, "produces"), (self.checks, "values")):
            for part in parts:
                names = getattr(part, needed, None)
                if not isinstance(names, (tuple, list)) or not names or not all(isinstance(n, str) for n in names):
                    raise TypeError(f"{type(part).__name__} in extension {self.name!r} must have `{needed}`, a list of names")

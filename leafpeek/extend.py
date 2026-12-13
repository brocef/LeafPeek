"""The extension interface (design section 12.6): how panels, readers and checks are added to LeafPeek.

The built-in status bar is written with exactly these classes. Every position is in pixels of a frame whose interface is drawn at
1×; other scales are not supported yet.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextvars import ContextVar
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np


_BROWSER: ContextVar[bool] = ContextVar("leafpeek_from_browser", default=False)


def from_browser() -> bool:
    """Whether the picture being read came through a browser's screen sharing, whose colours are near the game's but not
    exact. The program that supplies the pictures says so (`analyse(..., browser=True)`); outside a call of `analyse`, and
    for the Mac's own capture, it is False. A reader may use rules that tolerate near colours only when it is True.
    A cached function must not depend on it unless it is part of the cache's key."""
    return _BROWSER.get()


_FONT_SET: ContextVar[str] = ContextVar("leafpeek_font_set", default="crossover")


def font_set() -> str:
    """The font set for the text the operating system draws in the picture being read: "crossover" (the Mac's) or "windows"
    (design section 9). The program that supplies the pictures says so (`analyse(..., font_set=...)`); outside a call of
    `analyse` it is "crossover". A cached function must not depend on it unless it is part of the cache's key."""
    return _FONT_SET.get()


@dataclass(frozen=True)
class Reading:
    """A value read from a frame, or None and the reason there is none. Readers never guess.

    Values are kept and compared later, so they must be of a kind that cannot change: numbers, text, tuples, frozensets, and so on."""

    value: Any = None
    reason: str = ""

    def __post_init__(self) -> None:
        hash(self.value)  # raises TypeError for lists, arrays and other values that can change

    @classmethod
    def of(cls, value: Any) -> Reading:
        return cls(value=value)

    @classmethod
    def none(cls, reason: str) -> Reading:
        return cls(reason=reason)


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

    @abstractmethod
    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        """The panel's place, or a reading with the reason it cannot be read."""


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
    identity: bool = False  # it identifies the character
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
        return same_or_back(old, held, later)

    def complete(self, old: dict[str, Any], read: dict[str, Any]) -> dict[str, Any] | None:
        """All the values, worked out from the accepted ones and those that were read, when some were not. None when that is not certain enough."""
        return None

    def identity_signal(self, old: dict[str, Any], new: dict[str, Any]) -> bool:
        """Whether this may be a different character."""
        return False

    def continuity(self, old: dict[str, Any], new: dict[str, Any]) -> bool | None:
        """Whether this looks like the same character, or None when the values do not tell."""
        return None


@dataclass(frozen=True)
class Extension:
    name: str
    panels: Sequence[PanelDefinition] = field(default_factory=tuple)
    readers: Sequence[Reader] = field(default_factory=tuple)
    checks: Sequence[GroupCheck] = field(default_factory=tuple)
    values: Sequence[ValueDefinition] = field(default_factory=tuple)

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

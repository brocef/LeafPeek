"""Analyses that many programs need, built on the events and values (design section 8)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from leafpeek.engine.state import Accepted, Event

Emit = Callable[..., None]  # emit("level_up", old=41, new=42)


class Helper(ABC):
    name: str
    requires: Sequence[type[Helper]] = ()  # helpers whose events this one needs; turned on automatically
    produces: Mapping[str, bool]  # each kind of event it makes, and whether it happens many times a minute

    @abstractmethod
    def on_observation(self, events: Sequence[Event], state: Mapping[str, Accepted], emit: Emit) -> None:
        """Called for every observation, with its events (those of the required helpers included) and the current values. Must be quick."""


from leafpeek.helpers.deaths import Deaths  # noqa: E402
from leafpeek.helpers.exp import ExpProgress, LevelUps  # noqa: E402
from leafpeek.helpers.gains import Gains  # noqa: E402
from leafpeek.helpers.presence import Presence  # noqa: E402
from leafpeek.helpers.rates import RateTracker  # noqa: E402
from leafpeek.helpers import covered  # noqa: E402  # a module of its own: its names are too general for this namespace
from leafpeek.helpers.remembered import RememberedRow, RememberedShop  # noqa: E402
from leafpeek.helpers.shop_slots import ShopSlots  # noqa: E402
from leafpeek.helpers.stretches import Stretches  # noqa: E402

BUILT_IN: tuple[type[Helper], ...] = (LevelUps, ExpProgress, Deaths, Gains)  # in the order in which they run

__all__ = ["BUILT_IN", "Deaths", "ExpProgress", "Gains", "Helper", "LevelUps", "Presence", "RateTracker", "RememberedRow", "RememberedShop", "ShopSlots", "Stretches", "covered"]

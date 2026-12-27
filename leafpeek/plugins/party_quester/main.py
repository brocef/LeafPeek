"""In the stages of a party quest that ask for items, how many of them the player holds, how old that number is, and the same of the party that a page hands it (party.py)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from leafpeek.platform import in_a_web_page
from leafpeek.plugin import Button, Event, Input, Part, Plugin, Row, Section, State
from leafpeek.plugins.party_quester.party import Count, Handed, ago, can_count_twice, table
from leafpeek.plugins.party_quester.stacks import TAB, Etc, Number, alike
from leafpeek.tables import items

DUST, COUPON, PASS = 4001024, 4001001, 4001002
ITEMS = (DUST, COUPON, PASS)
NAMES = {item: items.by_id(item).name for item in ITEMS}
STAGES = {80004400: (DUST,), 80000000: (COUPON, PASS), 80000400: (COUPON, PASS)}  # by the map's ID
QUESTS = (range(80000000, 80000601), range(80004000, 80004901))  # Kerning City's maps, and Forgotten Hollow's
WHERE = ("Forgotten Hollow's party quest: The Dimlit Path (Glowing Dust)", "Kerning City's party quest: the first and the last stage (Coupon and Pass)")
MOST = 9999
RENEW = 60  # seconds after which the card asks to open the tab again
CURRENT = 1.0  # seconds within which a number that has just gone out of sight shows no age yet
# The same while it reads in the newest picture. At 1 picture a second, the fewest a player can choose, they come a little more than 1 second apart
STILL = 3.0
ELSEWHERE = "The party's counts are on leafpeek.app, which passes them between players."  # where `leafpeek run` shows this, since it sends nothing itself
TWICE = "Just handed over? Then it can count twice for a while"  # on the card, where it takes one line
WRONG = f"Type a whole number from 0 to {MOST:,}"


class PartyQuester:
    def __init__(self) -> None:
        self.etc = Etc(NAMES.values())
        self.asked: tuple[int, ...] | None = None  # the stage's items; None while no map was read
        self._character: str | None = None
        self._wrong: int | None = None  # the item for which something was typed that is no number
        self._now = 0.0
        self._picture: float | None = None  # when the newest picture was taken
        self._at_edge = False
        self._handed = Handed.read(None, 0.0)
        self._given: dict[str, Any] = {}

    # What happens

    def see(self, state: State) -> None:
        """Called with every state, before anything is drawn."""
        self._now, self._picture = state.time, state.picture_time
        where, who = state.values.get("map"), state.values.get("character_name_folded")
        place = None if where is None else where.value.get("id")
        if where is not None:
            self.asked = STAGES.get(place, ())
        if where is not None and not any(place in quest for quest in QUESTS if place is not None):
            self.forget()
        if who is not None and who.value != self._character:
            if self._character is not None:
                self.forget()
            self._character = who.value
        self.etc.see(state)
        self._at_edge = self._points_from_the_edge(state)

    def ended(self, event: Event) -> None:
        """Another character, whose name perhaps did not read."""
        if str(event.data.get("reason", "")).startswith("character"):
            self.forget()

    def forget(self) -> None:
        self.etc.forget()
        self._wrong = None

    def typed(self, item: int, text: str) -> None:
        found = re.fullmatch(r"\s*(\d{1,3}(?:,?\d{3})?)\s*", text, re.ASCII)
        count = int(found[1].replace(",", "")) if found else MOST + 1
        self._wrong = item if count > MOST else None
        if count <= MOST:
            self.etc.type(NAMES[item], count)

    def handed(self, data: Any) -> None:
        """What the page has of the party. It is dropped by what the page hands over next, and when the party is over."""
        self._handed = Handed.read(data, self._now)

    def _points_from_the_edge(self, state: State) -> bool:
        """Whether the mouse is on one of the stage's items, or on one that looks like it, and the game moved the description away from it, so that it
        does not say which slot is meant."""
        shown, inventory = state.values.get("descriptions"), state.values.get("inventory")
        if shown is None or not shown.visible or not shown.value or inventory is None or not inventory.visible or inventory.value["tab"] != TAB:
            return False
        first = shown.value[0]
        return bool(first["at_edge"]) and any(first["name"] in alike(NAMES[item]) for item in self.asked or ())

    # What the player sees

    def card(self) -> list[Part]:
        """The panel: on the game, in the stages that ask for items alone. The party stands first: a card shows 14 lines, and what the player is asked to do takes up to 8 of them in Kerning City."""
        return [*self._party(self.asked or (), narrow=True), *self._own(True)]

    def _own(self, buttons: bool) -> list[Part]:
        """The player's own numbers of the stage. With the party's table beside them, only those of which there is more to say than stands in it."""
        found: list[Part] = []
        in_a_party = bool(self._members())
        for item in self.asked or ():
            rows = self._rows(item, f"none {item}" if buttons else None)
            if not (in_a_party and len(rows) == 1 and self._told(item)["count"] is not None):
                found += rows
        return found

    def _members(self) -> list[tuple[str, Mapping[int, Count]]]:
        return self._handed.counts(self._now, {one["item"]: Count(one["count"], one["age"], one["how"] == "typed", one["at_least"]) for one in map(self._told, ITEMS) if one["count"] is not None})

    def _party(self, of: tuple[int, ...], narrow: bool = False) -> list[Part]:
        """The party's numbers of these items, and what the page says of the party. That dust can count twice stands on the card too, where there is one table; the two of Kerning City leave no room for it."""
        members = self._members()
        twice = [Row(TWICE, wrap=True)] if narrow and of == (DUST,) and can_count_twice(members, DUST) else []
        note = [Row(self._handed.note, tone="warning", wrap=True)] if of and self._handed.note else []
        return [*(table(members, of, NAMES, COUPON, narrow) if of else []), *twice, *note]

    def overview(self) -> list[Part]:
        return self._stage() if self.asked else [Row("Its card appears in these stages:", wrap=True), *(Row(line, wrap=True) for line in WHERE)]

    def _stage(self) -> list[Part]:
        return [*self._own(False), *self._party(self.asked or ())]

    def page(self) -> list[Part]:
        """The plugin's own page. Where no map reads, as from a browser with the game at normal size, it offers all three items."""
        party = self._party(self.asked or ITEMS)
        found: list[Part] = []
        if self._members():
            party += [Row("The numbers stand here as each player's LeafPeek says. What was handed over can count twice until both have looked at their inventory again.", wrap=True)]
        if party:
            found.append(Section("Your party", party))
        elsewhere = [] if in_a_web_page() else [Row(ELSEWHERE, wrap=True)]
        if self.asked == ():
            return [*found, *self.overview(), *elsewhere]
        for item in ITEMS if self.asked is None else self.asked:
            name = NAMES[item]
            found.append(Section(name, [*self._rows(item, None), Input(f"typed {item}", "Set", lambda text, item=item: self.typed(item, text), placeholder=f"How many you hold: {name}"),
                                        Row(WRONG if self._wrong == item else "", Button("I have none", lambda item=item: self.typed(item, "0"), id=f"no {item}"), wrap=True)]))
        return [*found, Row("A number that is read takes the place of the one you typed.", wrap=True), *elsewhere]

    def _rows(self, item: int, button: str | None) -> list[Row]:
        """`button`: the ID of the button "I have none", or None for a list without it."""
        name, number = NAMES[item], self.etc.number(NAMES[item])
        if number is None:
            if self.etc.pointed_at(name):
                return [Row(f"{name}: open the Etc tab with the mouse off the inventory, so that its number can be read", wrap=True)]
            return [Row(self._asks(name), tone="warning", wrap=True), *([Row(Button("I have none", lambda: self.typed(item, "0"), id=button), wrap=True)] if button else [])]
        old = self._age(number)
        said = f"{name}: {number.count:,}"
        if number.typed:
            found = [Row(f"{said}, typed {ago(self._now - number.read_at)}", tone="remembered", wrap=True)]
        elif old:
            found = [Row(f"{said}, seen {ago(old)}", tone="remembered", wrap=True)]
            if old > RENEW:
                found.append(Row("Open the Etc tab to renew", wrap=True))
        else:
            found = [Row(said, tone="neutral")]
        if number.at_least:
            found.append(Row("Move the inventory away from the edge, then point again" if self._at_edge else "Another item looks the same. Point at it too", tone="warning", wrap=True))
        return found

    def _asks(self, name: str) -> str:
        if self._at_edge:
            return "Move the inventory away from the edge, then point again"
        if not items.picture_known(name):  # `leafpeek run` learns it from the mouse on it; in a web page nothing is learned
            return f"Type how many you hold on Party Quester's page: {name}" if in_a_web_page() else f"Open the Etc tab and point at your {name}, or type how many you hold on Party Quester's page"
        if self.etc.lost(name):
            return f"Not sure any more which is your {name}. Point at it again and hold the mouse still"
        return f"Open the Etc tab, point at your {name} and hold the mouse still"

    def _age(self, number: Number) -> float:
        """How many seconds ago the number was read or typed; 0 while it reads. It grows also when no more pictures come."""
        old = max(0.0, self._now - number.read_at)
        reads = not number.typed and self._picture is not None and number.read_at >= self._picture
        return old if old >= (STILL if reads else CURRENT) else 0.0

    # What programs and pages get, such as one that passes the numbers on to a party

    def data(self) -> dict[str, Any]:
        """Each item's number as it is on the card, with its age in whole seconds and whether it can be more; `count` None means that there is none.
        The kit asks for this before the drawing, whose state it is to be of, so `give` fills it in then."""
        self._given = {}
        return self._given

    def give(self) -> None:
        self._given["party_quest"] = {"asked": None if self.asked is None else list(self.asked), "counts": [self._told(item) for item in ITEMS]}

    def _told(self, item: int) -> Mapping[str, Any]:
        number = self.etc.number(NAMES[item])
        if number is None:
            return {"item": item, "name": NAMES[item], "count": None, "age": None, "how": None, "at_least": False}
        return {"item": item, "name": NAMES[item], "count": number.count, "age": int(self._age(number)), "how": "typed" if number.typed else "read", "at_least": number.at_least}


plugin, quester = Plugin(), PartyQuester()


@plugin.draw
def draw(state: State) -> list[Part]:
    quester.see(state)
    quester.give()
    return quester.card()


plugin.on("stint_ended")(quester.ended)
plugin.on_handed(quester.handed)
plugin.web_panel(lambda state: quester.page())
plugin.overview(lambda state: quester.overview())
plugin.data(quester.data)

if __name__ == "__main__":
    plugin.run()

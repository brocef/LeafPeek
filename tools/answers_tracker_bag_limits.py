"""Sequences of the tracker's counting rule written by hand, for answers_tracker.py: each limit in `bag.py` from both sides. The book has all of them."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

TOP, END, WHOLE = 15, 166, "whole"
FILLING = {20: ["Firewood", 3], 21: ["Squishy Liquid", 4], 22: ["Snail Shell", 5], 23: ["Orange Potion", 6]}


class Tab:
    """The steps for one tab. A place is a name with a count, 0 when it is empty, "?" without a name, None when it is covered."""

    def __init__(self, tab: str, start: float = 0.0) -> None:
        self.given: dict[str, Any] = {"tab": tab, "start": start, "steps": []}
        self.steps, self.places, self.shown = self.given["steps"], [0] * 30, [None] * 30

    def look(self, time: float, places: dict[int, Any] | None = None, part: Any = WHOLE, times: int = 1, every: float = 0.5) -> Tab:
        for place, thing in (places or {}).items():
            self.places[place] = thing
        for i in range(times):
            self.steps.append(["look", round(time + i * every, 3), part, {str(i): thing for i, thing in enumerate(self.places) if thing != self.shown[i]}])
            self.shown = list(self.places)
        return self

    def told(self, time: float, name: str = "Leaf", count: int = 1) -> Tab:
        self.steps.append(["told", time, name, count])
        return self

    def then(self, *step: Any) -> Tab:
        self.steps.append(list(step))
        return self

    def half(self, time: float, all_places: list[Any], down: int, part: Any, times: int = 2) -> Tab:
        """One half of a larger tab, whose handle lies `down` rows further."""
        return self.look(time, dict(enumerate(all_places[down * 5:down * 5 + 30])), part, times)


def limits() -> Iterator[tuple[str, dict[str, Any]]]:
    for name, tab in every_limit():
        yield name, tab.given


def every_limit() -> Iterator[tuple[str, Tab]]:
    # A thing without a name got one while others changed: any of them may be the one
    for other, new in {"another thing": ["Horny Mushroom Cap", 1], "a thing without a name": "?", "nothing": 0, "the same": ["Tree Branch", 2]}.items():
        tab = Tab("etc").look(0.0, {0: "?", 1: ["Tree Branch", 2], 2: ["Rusty Key", 3]}, times=7)
        yield f"a thing gets its name while another place has {other}", tab.look(4.0, {0: ["Leaf", 1], 1: new, 2: ["Rusty Key", 5]}, times=3).told(6.0, "Rusty Key", 2).look(7.0, times=2)

    for rise in (4, 5, 6):
        for told in (1.5, 3.0, 5.0):
            tab = Tab("etc").look(0.0, {0: ["Leaf", 10]}, times=2).look(1.0, {0: ["Leaf", 10 + rise]}, times=2)
            yield f"{rise} more while the first look settles, told at {told}", tab.told(told, count=rise).look(max(told, 2.0) + 0.5, times=2)

    # A stack that left, and of which nearly as many are missing, came back or are told
    for stack in (9, 10, 11, 19, 20, 22):
        for less in range(4):
            tab = Tab("etc").look(0.0, {0: ["Leaf", stack]}).look(0.5, {0: 0, 1: ["Leaf", stack - less]} if stack > less else {0: 0}, times=2)
            yield f"a stack of {stack} left before the first look, and {less} fewer lie elsewhere", tab.told(3.0, count=less or 1).look(4.0, times=2)
            for kind in ("etc", "use"):
                begun = Tab(kind).look(0.0, {0: ["Leaf", stack], 1: ["Leaf", 40]}, times=6)
                yield f"{kind}: a stack of {stack} left, and {less} came elsewhere", begun.look(3.0, {0: 0, 1: ["Leaf", 40 + less]}, times=3).told(6.0, count=stack).look(7.0, times=2)
        for told in range(-3, 4):
            for kind in ("etc", "use"):
                tab = Tab(kind).look(0.0, {0: ["Leaf", stack]}, times=6).look(3.0, {0: 0}, times=3)
                yield f"{kind}: a stack of {stack} is gone, and {told:+} are told", tab.told(6.0, count=stack + told).look(6.5, {0: ["Leaf", stack]}, times=2)
    for count in (1, 2, 3):
        tab = Tab("etc").look(0.0, {0: ["Leaf", count], 1: ["Leaf", 7]}, times=6).look(3.0, {0: 0})
        yield f"{count} that left are told before a second picture lacks them", tab.told(3.25, count=count).look(3.5, {0: ["Leaf", count]}, times=2).look(5.0, {0: ["Leaf", count + 1]}, times=2)

    for later in (3.75, 3.9, 4.0, 4.1, 4.5, 7.0):
        tab = Tab("etc").look(0.0, {0: ["Leaf", 1], 1: ["Tree Branch", 1]}, times=5).look(2.5, {0: ["Leaf", 2]}, times=2)
        yield f"a message of the time before another rise that was seen {later} s later", tab.look(3.0 + later - 0.25, {1: ["Tree Branch", 2]}, times=2, every=0.25).told(3.5).look(12.0, times=2)

    for covered in (9.5, 9.9, 10.0, 10.2, 10.5, 11.0):
        tab = Tab("etc").look(0.0, {0: ["Leaf", 1], 1: ["Tree Branch", 1]}, times=6).look(3.0, {0: ["Leaf", 2]}, times=2).told(3.5).look(3.75, {1: None}, times=2)
        yield f"a place that a hand covers for {covered} s", tab.then("ending").look(3.5 + covered - 0.1, times=2, every=0.1).look(20.0, {1: ["Tree Branch", 1]}, times=2)

    # A message for the stretch before the last one
    tab = Tab("etc").look(0.0, {0: ["Leaf", 1], 1: ["Tree Branch", 1]}, times=5).look(2.5, {0: ["Leaf", 3]}, times=2, every=0.1).then("forget", False)
    tab.look(2.7, times=2, every=0.1).then("closed").look(3.0, {1: ["Tree Branch", 5], 0: ["Leaf", 4]}, times=2, every=0.1).then("forget", False)
    yield "a message for the time before two pauses", tab.look(3.3, times=2, every=0.1).told(3.5, count=2).told(3.75, "Tree Branch", 3).look(4.0, times=2)

    for opened in (1.9, 1.95, 2.0, 2.1):
        tab = Tab("etc").look(0.0, {0: ["Leaf", 1], 1: ["Tree Branch", 1]}, times=6).then("closed").then("ending").look(5.0, {0: ["Leaf", 2], 1: None}, times=2)
        yield f"after End a tab under a hand, open for {opened} s", tab.look(5.0 + opened)
    for places in (9, 10, 11):
        tab = Tab("etc").look(0.0, {0: ["Leaf", 1]}, times=6).then("ending").look(3.0, {0: ["Leaf", 2], **{i: None for i in range(10, 10 + places)}}, times=2)
        yield f"after End {places} places are covered", tab.look(6.0, times=2)
    for under in ({5: 0}, {5: 0, 1: 0}, {5: 0, 6: 0, 1: ["Tree Branch", 3]}):
        lay = {0: ["Leaf", 1], 1: ["Tree Branch", 3], 2: "?"} if len(under) == 3 else {0: ["Leaf", 1], 1: ["Tree Branch", 3]}
        for new in ("?", ["Leaf", 4], ["Tree Branch", 2]):
            tab = Tab("etc").look(0.0, lay, times=6).then("ending").look(3.0, {**{i: None for i in under}, 9: new}, times=2)
            yield f"after End {len(under)} places are covered and {new} lies in an empty one", tab.look(6.0, times=2).look(8.0, {i: lay.get(i, 0) for i in under}, times=2)

    for lost in (1.5, 1.95, 2.0, 2.05, 2.25):
        tab = Tab("etc").look(0.0, {0: ["Leaf", 5]}, times=7).look(3.25, {0: "?"}, times=2, every=0.25)
        yield f"a name is lost for {lost} s", tab.look(3.0 + lost, {}).look(8.0, {0: ["Leaf", 6]}, times=2).told(8.75).look(9.0, times=2)

    for seconds, fewest in ((0.25, 4), (0.5, 4), (1.0, 9), (2.5, 24), (3.0, 29), (5.0, 49)):
        for went in range(fewest, fewest + 5):
            tab = Tab("use").look(0.0, {0: ["Leaf", 90]}, times=6).look(2.5 + seconds, {0: ["Leaf", 90 - went]}, times=2)
            yield f"{went} left a stack in {seconds} s", tab.told(5.0 + seconds, count=went).look(6.0 + seconds, {0: ["Leaf", 90]}, times=2)

    for late in (1.9, 2.0, 2.05, 2.1, 3.0):
        begun = Tab("etc").look(0.0, {0: ["Leaf", 1]}, times=6)
        yield f"a gain told {late} s after it was seen", begun.look(3.0, {0: ["Leaf", 2]}, times=2).told(3.5 + late).look(8.0, times=2)
        two = Tab("etc").look(0.0, {0: ["Leaf", 1]}, times=6).look(3.0, {0: ["Leaf", 2]}, times=2, every=0.25).look(3.5, {0: ["Leaf", 3]}, times=2, every=0.25)
        yield f"of two gains one is told {late} s later", two.told(3.75 + late).look(8.0, times=2)

    # One late message with a name that the game shortened, of two things that both rose: it can be of one alone
    ten, sixty = "Overall Armor DEX Scroll 10%", "Overall Armor DEX Scroll 60%"
    for late in (1.0, 2.5):
        tab = Tab("etc").look(0.0, {0: [ten, 1], 1: [sixty, 1]}, times=6).look(3.0, {0: [ten, 2], 1: [sixty, 2]}, times=2)
        yield f"a shortened name of two things, told {late} s after both rose", tab.told(3.5 + late, "Overall Armor DE...").told(3.6 + late, "Overall Armor DE...").look(8.0, times=2)

    yield from of_halves()


def of_halves() -> Iterator[tuple[str, Tab]]:
    def larger(rows: int, **more: Any) -> list[Any]:
        """A tab with things in common to both halves, and one in each half alone."""
        places: list[Any] = [0] * (30 + rows * 5)
        for i, (name, count) in enumerate(FILLING.values()):
            places[20 + i] = [name, count]
        places[0], places[-1] = ["Tree Branch", 1], ["Rusty Key", 1]
        for place, thing in more.items():
            places[int(place[1:])] = thing
        return places

    for kind in ("etc", "use"):
        for change in (-7, -6, -5, -4, -1, 0, 4, 5, 6, 7):
            before, now = larger(2, p25=["Leaf", 20]), larger(2, p25=["Leaf", 20 + change])
            tab = Tab(kind).half(0.0, before, 0, TOP).half(2.0, now, 2, END)
            yield f"{kind}: a stack has {change:+} in the other half", tab.half(6.0, now, 0, TOP).half(8.0, now, 2, END).told(9.0, count=abs(change) or 1).half(10.0, now, 2, END)

    for rows in (1, 2, 5):
        for place in (rows * 5 + 9, 29, 30, 31, 34):
            # The same with a gain in each place around the end of the first half
            if place < 30 + rows * 5 and place not in FILLING:
                before, now = larger(rows, **{f"p{place}": ["Leaf", 3]}), larger(rows, **{f"p{place}": ["Leaf", 4]})
                tab = Tab("etc").half(0.0, before, 0, TOP).half(2.0, before, rows, END).half(5.0, before, 0, TOP)
                yield f"{rows} rows: one more in place {place}", tab.half(7.0, now, rows, END).half(9.0, now, 0, TOP).half(11.0, now, rows, END).told(12.0).half(12.5, now, rows, END)

    # A hand over one half after End: nothing is laid together from it
    for half, down in ((TOP, 0), (END, 2)):
        lay = larger(2, p25=["Leaf", 3], p12=["Leaf", 2])
        more = larger(2, p25=["Leaf", 4], p12=None)
        tab = Tab("etc").half(0.0, lay, 0, TOP).half(2.0, lay, 2, END).then("closed").then("ending")
        tab.half(5.0, more, down, half, 6)
        yield f"after End a hand over the half at {half}", tab.half(8.5, larger(2, p25=["Leaf", 4], p12=["Leaf", 2]), 2 - down, TOP + END - half)

    # Something left the same place of the other half, and a thing got its name again while the halves are looked at
    for first, second in (("Leaf", "Tree Branch"), ("Leaf", "Leaf")):
        lay = larger(2, p5=["Leaf", 4], p15=[second, 6], p26=["Leaf", 9])
        gone = larger(2, p5=0, p15=[second, 6], p26=["Leaf", 9])
        both = larger(2, p5=0, p15=0, p26=["Leaf", 9])
        tab = Tab("etc").half(0.0, lay, 0, TOP).half(2.0, lay, 2, END).half(4.0, lay, 0, TOP).half(5.0, gone, 0, TOP, 1).half(5.5, gone, 2, END).half(6.5, both, 2, END)
        yield f"{first} left a place in one half, and {second} the same place in the other", tab.told(6.25, count=4).half(7.5, both, 0, TOP).told(8.75, count=4).half(9.0, both, 0, TOP)
    for between in ("?", ["Snail Shell", 9], ["Leaf", 8], None):
        lay = larger(2, p25=["Leaf", 9])
        other = larger(2, p25=between)
        tab = Tab("etc").half(0.0, lay, 0, TOP).half(1.0, other, 0, TOP, 1).half(1.5, lay, 0, TOP).half(2.5, lay, 2, END)
        yield f"a place has {between} for one picture before the other half is shown", tab.half(4.0, larger(2, p25=["Leaf", 10]), 2, END).told(5.0).half(5.5, larger(2, p25=["Leaf", 10]), 2, END)
        tab = Tab("etc").half(0.0, other, 0, TOP, 1).half(0.5, lay, 0, TOP).half(1.5, lay, 2, END)
        yield f"a place has {between} in the first picture and then a thing", tab.half(4.0, larger(2, p25=["Leaf", 10]), 2, END).told(5.0).half(5.5, larger(2, p25=["Leaf", 10]), 2, END)
    # What was seen to leave its place keeps the halves apart, and a thing that only got its name does not
    for kind in ("etc", "use"):
        for first in ([["Rain Boots", 2]], ["?"], [None], [["Rain Boots", 2], ["Rain Boots", 2], "?"], [["Leaf", 4], ["Leaf", 4], "?"], ["?", "?"]):
            end = larger(2, p25=["Leaf", 9])
            tab = Tab(kind).half(0.0, end, 0, TOP).then("closed").half(1.0, end, 2, END)
            for i, thing in enumerate(first):
                tab.half(2.0 + i / 2, larger(2, p25=["Leaf", 9], p5=thing), 0, TOP, 1)
            time = 2.0 + len(first) / 2
            tab.half(time, larger(2, p25=["Leaf", 9], p5=["Leaf", 4]), 0, TOP, 3).told(time + 2, count=1)
            yield f"{kind}: a place of the top has {first} and then a thing, after the end was seen", tab.half(time + 2.5, larger(2, p25=["Leaf", 10], p5=["Leaf", 4]), 0, TOP)

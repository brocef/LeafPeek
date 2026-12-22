"""Items in tables in every way that a cell can name one, with made-up prices (tests/plugins/item_table/plugin.yaml). "Leaf" has no
icon, since several items have that name and their pictures differ, and "Not read" names no item."""

from __future__ import annotations

from leafpeek.plugin import Button, Cell, Plugin, Section, Table, TableRow

plugin = Plugin()
clicks = 0


def clicked() -> None:
    global clicks
    clicks += 1


def named(name: str, **more) -> Cell:
    return Cell(name, item=name, **more)


def parts() -> list:
    return [
        Table(["Item", "Each", "Deal"], [
            [named("Spear Attack Scroll: Greater"), Cell(price=1380000), Cell("-12%", tone="good", mark="down")],
            [Cell("Fork on a Stick", item=1432001), Cell(price=98000), Cell("+31%", tone="bad", mark="up")],
            [named("Stone Golem Hand Chair", note="Setup", hint="A chair"), Cell(price=5400000), "-3%"],
            [named("Leaf"), Cell(price=120), "–"],
            [Cell("Not read", tone="unknown"), "", ""],
            [named("Bunny Umbrella", tone="good", chip=True), Cell(price=2250000), Cell("-8%", tone="good", mark="down")],
            TableRow([named("Meat"), Cell(price=300), "+90%"], tone="bad"),
            TableRow([named("Mithril Ore"), Cell(price=5200), f"clicked {clicks} times"], id="ore", action=clicked,
                     detail=[Table(["Made into", "Each"], [[named("Scimitar"), Cell(price=61000)]])]),
            [Cell(button=Button("Shumi's Coin", clicked, id="coin"), item="Shumi's Coin"), Cell(price=1), ""],
        ], title="This shop"),
        Table(["Item", "Each"], [[named("Mithril Ore"), Cell(price=5200)], [named("Blue Elf Shoes"), Cell(price=88000)]], tone="warning"),
        Section("Folded: its icon is asked for when it is opened", [
            Table(["Item", "Each"], [[named("Smiley Headgear"), Cell(price=910000)]]),
        ], folded=True),
        Table(["Without items", "Each"], [["Meat", Cell(price=300)], ["Leaf", Cell(price=120)]], title="As before"),
    ]


@plugin.draw
def draw(state):
    return parts()


if __name__ == "__main__":
    plugin.run()

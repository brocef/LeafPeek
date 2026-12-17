"""Every kind of part, for the web app's tests and for QA (tests/plugins/every_part/plugin.yaml). The paged table answers
Earlier and Later, the chips choose which monsters are listed, and the search box filters the paged table.

With the setting `many_rows` on, a table and a chart are added that bring the whole drawing to just under every limit of a
drawing at once (leafpeek/host/plugins.py, MOST_PANEL, MOST_LETTERS, MOST_POINTS and MOST_IDS), for timing a view at the
limits. tests/test_web_page.py counts the drawing against the real limits."""

from __future__ import annotations

from leafpeek.plugin import (Band, Button, Cell, Chart, Chips, Choice, Input, Notice, Pairs, Plugin, Progress, Reference, Row,
                             Section, Series, Stat, Table, TableRow, TimeRange)

START = 1765807392  # the charts' first time, fixed so that a drawing's size does not change from run to run
PAGE = 50  # rows of the paged table at a time
ITEMS = [f"Item {n}" for n in range(1, 1241)]
MONSTERS = {"all": "All", "small": "Small", "large": "Large"}
KILLS = [("Snail", 3, "small"), ("Slime", 10, "small"), ("Mushroom", 5, "small"), ("Stump", 7, "large")]

# With many_rows on. Counted with check_panel and a Count, with the every-part parts above, on 2026-12-17: 1,499 panel entries
# (at most 1,500), 19,664 letters (20,000), 3,963 chart points (4,000) and 198 ids (200).
MANY_ROWS = 434  # rows of the two-column table: 3 entries each (the row and its two cells)
WITH_IDS = 187  # of them, the first ones have an id
HANGUL = "가나다라마바사아자차카타파하"  # letters of the kind players' names use: three bytes each in UTF-8
LETTERS_PER_CELL = 21
POINTS = 3950  # of the second chart's one series

plugin = Plugin()
shown = {"offset": 50, "chosen": "all", "search": ""}


def page(offset: int) -> None:
    shown["offset"] = max(0, offset)


def chosen(choice: str) -> None:
    shown["chosen"] = choice


def searched(text: str) -> None:
    shown.update(search=text, offset=0)


def reset() -> None:
    shown.update(offset=50, chosen="all", search="")


def hangul(number: int) -> str:
    """Text of `LETTERS_PER_CELL` letters, mostly Hangul, different for each number."""
    start = str(number)
    return (start + HANGUL * 2)[:LETTERS_PER_CELL]


def many() -> list:
    rows = [TableRow([hangul(n), hangul(n + 100000)], id=f"r{n}" if n < WITH_IDS else None, action=(lambda: None) if n < WITH_IDS else None)
            for n in range(MANY_ROWS)]
    points = [(START + 60 * n, float(n % 97)) for n in range(POINTS)]
    return [Table(["이름", "값"], rows, title="Many rows"), Chart([Series("Many points", points)], title="Many points")]


def parts(many_rows: bool) -> list:
    """Everything the plugin draws, with `many_rows` as set."""
    found = [notice for notice in [Notice(f"Searched for {shown['search']}", tone="info")] if shown["search"]]
    items = [item for item in ITEMS if shown["search"].lower() in item.lower()]
    offset = min(shown["offset"], max(0, len(items) - 1) // PAGE * PAGE)
    monsters = [m for m in KILLS if shown["chosen"] in ("all", m[2])]
    detail = [Row("Seen in Henesys and Ellinia")]
    found += [
        Stat("Kills", Cell(number=1240, note="this session"), tone="good"),
        Stat("EXP per hour", Cell(number=52000, unit="EXP")),
        Stat("Trend", Cell(spark=[3, 5, 4, 8, 6, 9], text="Rising")),
        Stat("Mesos", Cell(price=1380000)),
        Notice("Prices are a week old.", tone="warning"),
        Pairs([("Map", "Henesys"), ("Channel", Cell(number=4)), ("Since", Cell(time=START, time_form="age"))]),
        Progress("Level 63", 0.412, "41.2%"),
        Progress("Not known yet", None),
        Table(["Item", "Price"], [[name, Cell(price=1000 * (n + 1))] for n, name in enumerate(items[offset:offset + PAGE], offset)],
              title="Listings", id="listings", total=len(items), offset=offset, page=page, empty="Nothing matches"),
        Table(["Monster", "Kills"], [TableRow([name, Cell(number=kills)], id=name.lower(), detail=detail if name == "Mushroom" else (),
                                              tone="good" if kills > 6 else None, action=lambda: None)
                                     for name, kills, _ in monsters], title="Monsters", sort=1, descending=True),
        Chart([Series("Sold", [(START, 900000), (START + 3600, 1380000), (START + 7200, 9000000)], tone="good"),
               Series("Listed", [(START + 1800, 1200000), (START + 5400, 1500000)], style="dots", tone="info")],
              title="Prices", kind="price", band=Band("Usual", [(START, 800000, 1000000), (START + 7200, 900000, 1200000)]),
              references=[Reference("Usual price", 1000000)], ranges=[TimeRange("1 hour", 3600), TimeRange("All", None)], range=1,
              end=START + 7200, clip=(None, 2000000)),
        Chips([Choice(key, text, count=sum(1 for m in KILLS if key in ("all", m[2]))) for key, text in MONSTERS.items()],
              chosen=shown["chosen"], action=chosen),
        Input("search", "Search", searched, placeholder="Item name", value=shown["search"] or None),
        Section("More", [Table(["Note"], [["Folded at first"]]), Row("A row with ", Button("Reset", reset), tone="neutral")], folded=True),
        Row("Kills  12   ", Button("Reset all", reset)),  # today's row: monospaced, its spaces kept
    ]
    return found + (many() if many_rows else [])


@plugin.draw
def draw(state):
    return parts(bool(plugin.settings.get("many_rows")))


if __name__ == "__main__":
    plugin.run()

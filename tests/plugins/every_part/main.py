"""Every kind of part, for the web app's tests and for QA (tests/plugins/every_part/plugin.yaml). The paged table answers
Earlier and Later, the chips choose which monsters are listed, and the search box filters the paged table.

With the setting `many_rows` on, a table, a chart and data are added that bring the whole drawing to just under every limit
of a drawing at once (leafpeek/host/plugins.py, MOST_PANEL, MOST_LETTERS, MOST_POINTS, MOST_IDS and MOST_DATA), with ids at
their longest and numbers at their widest, for timing a view near its worst case. tests/test_web_page.py counts the drawing
against the real limits."""

from __future__ import annotations

from functools import cache

from leafpeek.plugin import (Band, Button, Cell, Chart, Chips, Choice, Input, Notice, Pairs, Plugin, Progress, Reference, Row,
                             Section, Series, Stat, Table, TableRow, TimeRange)

START = 1765807392  # the charts' first time, fixed so that a drawing's size does not change from run to run
PAGE = 50  # rows of the paged table at a time
ITEMS = [f"Item {n}" for n in range(1, 1241)]
MONSTERS = {"all": "All", "small": "Small", "large": "Large"}
KILLS = [("Snail", 3, "small"), ("Slime", 10, "small"), ("Mushroom", 5, "small"), ("Stump", 7, "large")]

# With many_rows on: the view near its worst case, for timing it. The parts item measured 992,352 bytes at every limit, 2,000
# shapes included; here the plugin's data stands in for the shapes, which would cover the game. Counted with check_panel and a
# Count, with the every-part parts above, on 2026-12-17: 1,494 panel entries (at most 1,500), 19,702 letters (20,000), 3,990
# chart points (4,000), 198 ids (200), 193,920 bytes of data (200,000); the line written is 945,316 bytes (1,000,000). At least
# 200 letters are left for a search's notice, the input's value and later pages' longer names: the most, searching "Item 11"
# and turning to its second page, is 19,828. tests/test_web_page.py checks each count, those states, and that the view is at
# least 900,000 bytes.
COLUMNS = ["이름", "가격", "범위", "값", "끝"]  # of the table of many rows; each row is 6 entries (the row and its five cells)
MANY_ROWS = 216  # rows of that table
WITH_IDS = 187  # of them, the first ones have an id, at ID_LETTERS letters
ID_LETTERS = 101
HANGUL = "가나다라마바사아자차카타파하"  # letters of the kind players' names use: six bytes each in the view's JSON (\uac00)
TRIPLES = 3975  # of the band of the chart of many points: three numbers each
DATA_LETTERS = 65000  # of Hangul in the plugin's data, which the view holds too
TINY = 1e-300  # numbers at their widest as JSON writes them: 17 digits and an exponent, as in 1.0001002707309735e-300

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


def hangul(number: int, letters: int) -> str:
    """Text of `letters` letters, mostly Hangul, different for each number."""
    start = str(number)
    return (start + HANGUL * (letters // len(HANGUL) + 1))[:letters]


def wide(number: int, sign: int = 1) -> float:
    """A number at its widest as JSON writes it, different for each number."""
    return sign * (1 + number / 9973) * TINY


@cache
def many() -> list:
    """The table of many rows and the chart of many points, made once: the plugin draws on every step."""
    rows = [TableRow([Cell(price_range=(wide(n), wide(n) * 2), approx=True, tone="good", strength=3, mark="auto", chip=True)
                      for _ in COLUMNS],
                     id=hangul(n, ID_LETTERS) if n < WITH_IDS else None, action=(lambda: None) if n < WITH_IDS else None)
            for n in range(MANY_ROWS)]
    band = Band("Many triples", [(START + 60 * n + n / 7, wide(n, -1), wide(n)) for n in range(TRIPLES)])
    points = [(START + 60 * n + n / 7, wide(n, -1)) for n in range(2)]
    return [Table(COLUMNS, rows, title="Many rows"), Chart([Series("Many points", points)], title="Many points", band=band)]


@cache
def many_data() -> list:
    """The plugin's data with many_rows on: Hangul, which the view's JSON writes at six bytes a letter."""
    return [hangul(n, 100) for n in range(DATA_LETTERS // 100)]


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


@plugin.data
def data():
    return many_data() if plugin.settings.get("many_rows") else None


if __name__ == "__main__":
    plugin.run()

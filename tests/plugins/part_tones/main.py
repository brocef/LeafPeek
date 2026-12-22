"""Every tone on every part that draws one, a section for each tone, with made-up data (tests/plugins/part_tones/plugin.yaml).
The first section has no tone, to compare the others with. The line "Own tone" has a tone of its own, which it keeps."""

from __future__ import annotations

from leafpeek.plugin import TONES, Cell, Chart, Input, Pairs, Plugin, Progress, Section, Series, Stat, Table, TableRow

START = 1765807392  # the chart's first time
PRICES = [5000, 5600, 4900, 5900]

plugin = Plugin()


def section(tone: str) -> Section:
    points = [(START + 86400 * day, price) for day, price in enumerate(PRICES)]
    return Section("No tone" if tone == "neutral" else f"Tone: {tone}", [
        Pairs([("EXP an hour", Cell(number=48200)), ("Mesos", Cell(price=744000)), ("Own tone", Cell("level up", tone="good"))], tone=tone),
        Table(["Item", "Price"], [["Opal Ore", Cell(price=5200)], TableRow(["Steel Ore", Cell(price=1300)], tone=tone)], title="Listed now",
              tone=tone),
        Table(["Item", "Price"], [["Opal Ore", Cell(price=5200)]], tone=tone),
        Chart([Series("Median", points)], title="Price, 4 days", kind="price", tone=tone),
        Input(f"search-{tone}", "Search", lambda text: None, placeholder="Item name", tone=tone),
        Stat("Kills", Cell(number=312), tone=tone),
        Progress("Potions left", 0.4, "40%", tone=tone),
    ], tone=tone)


def parts() -> list:
    return [section(tone) for tone in ("neutral", *(tone for tone in TONES if tone != "neutral"))]


@plugin.draw
def draw(state):
    return parts()


if __name__ == "__main__":
    plugin.run()

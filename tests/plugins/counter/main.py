"""Counts the states and the clicks it is given, so that a test can see that a plugin hidden on the overlay still gets them."""

from __future__ import annotations

from leafpeek.plugin import Button, Plugin, Row, Text
plugin, times, clicks = Plugin(), set(), [0]
plugin.data(lambda: {"states": len(times), "clicks": clicks[0]})
@plugin.draw
def draw(state):
    times.add(state.time)  # a click draws again with the same state, so only new times count
    return [Text(1, 2, "counter on the game"), Row(f"states {len(times)} clicks {clicks[0]}", Button("Count", lambda: clicks.__setitem__(0, clicks[0] + 1)))]
plugin.run()

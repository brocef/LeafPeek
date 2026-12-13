"""Draws the stint of the last event it got, so that a test can see a plugin is told each event's stint."""

from __future__ import annotations

from leafpeek.plugin import Plugin, Text
plugin, last = Plugin(), []
plugin.on("level_up")(last.append)
@plugin.draw
def draw(state):
    return [Text(1, 2, str(last[-1].stint) if last else "none")]
plugin.run()

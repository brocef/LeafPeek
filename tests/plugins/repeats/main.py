from __future__ import annotations

from leafpeek.plugin import Button, Plugin, Row

plugin = Plugin()


def fail():
    raise ValueError("the same mistake")


plugin.draw(lambda state: [Row(Button("Fail", fail))])
plugin.run()

from __future__ import annotations

import json
from leafpeek.plugin import Plugin, Row
plugin, told, hello = Plugin(), [], []
plugin.on_start(lambda: hello.append(dict(plugin.settings)))
plugin.on_settings(lambda settings: told.append(dict(settings)))
@plugin.draw
def draw(state):
    return [Row("hello " + json.dumps(hello[0] if hello else None)), Row("now " + json.dumps(dict(plugin.settings))), Row(f"told {len(told)}"),
            Row(f"text size {state.text_size}")]
plugin.run()

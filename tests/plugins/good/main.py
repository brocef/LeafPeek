from __future__ import annotations

import json, os
from leafpeek.plugin import Button, Plugin, Row, Text
plugin, seen = Plugin(), []
plugin.on("exp_received")(lambda e: seen.append(e.data["amount"]))
@plugin.on_end
def end():
    (plugin.data_folder / "saved.json").write_text(json.dumps(seen), encoding="utf-8")
@plugin.draw
def draw(state):
    print("this must not get between the messages")
    return [Text(1, 2, str(state.values["level"].value)), Row(f"seen {sum(seen)}", Button("Clear", seen.clear))]
plugin.run()

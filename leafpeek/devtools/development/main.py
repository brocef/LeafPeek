"""The Development plugin (docs/recordings.md, "Collection tasks"): the tasks in the repository's tasks/ folder, one at a time,
with buttons that ask the host to record or capture for them."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from leafpeek.devtools.development.tasks import Panel
from leafpeek.plugin import Plugin, State

REPOSITORY = Path(__file__).resolve().parents[3]  # leafpeek/devtools/development/main.py


class DevelopmentPlugin(Plugin):
    """The kit's Plugin, with `collect`, which only this plugin may send, and the host's answers to it. It uses the kit's own
    `_out` and `_send_drawing`, which a plugin outside LeafPeek should not; this one is part of LeafPeek and changes with the kit."""

    def __init__(self) -> None:
        super().__init__()
        self.panel = Panel(REPOSITORY / "tasks", None)
        self.panel.send = self.collect

    def collect(self, message: Mapping[str, Any]) -> None:
        print(json.dumps(dict(message)), file=self._out, flush=True)

    def receive(self, message: Mapping[str, Any]) -> None:
        kind = message["type"]
        if kind == "hello":
            folder = message.get("tasks_folder")
            self.panel = Panel(REPOSITORY / "tasks", Path(folder) if isinstance(folder, str) else None)  # read again at each start
            self.panel.send = self.collect
            super().receive(message)
            if self.panel.results is not None:
                # Only this plugin can record, so a task recording still running was left by a run of it that crashed: it ends.
                self.collect({"type": "collect", "task": "", "kind": "stop"})
        elif kind == "collected":
            self.panel.answered(message, self.panel.now)
            self._send_drawing()
        else:
            super().receive(message)


plugin = DevelopmentPlugin()


@plugin.draw
def draw(state: State) -> list:
    plugin.panel.tick(state.time)
    return plugin.panel.rows(state.time)


if __name__ == "__main__":
    plugin.run()

"""The Debugger is off until the player turns it on. A test that needs it calls this before it makes the host."""

from __future__ import annotations

from pathlib import Path


def debugger_on(folder: Path) -> None:
    """The player whose host keeps its files in `folder` has turned the Debugger on."""
    file = Path(folder) / "settings" / "plugins" / "debugger.yaml"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("started: true\n", encoding="utf-8")

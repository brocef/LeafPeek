"""Python's settings files with what Rust does otherwise on purpose (the epic's `spec/wanted-differences.md`), so that the books of `answers_host.py` and
`answers_host_plugins.py` hold everything else about such a file as Python answers it."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

from leafpeek.host import settings


@contextlib.contextmanager
def as_in_rust() -> Iterator[None]:
    """An empty file is a damaged one, and the player is told the name under which a damaged file is kept."""
    parse, move, refresh = settings.parse, settings._move, settings.File._refresh
    kept: list[str] = []

    def parsed(data: bytes) -> tuple[dict | None, str]:
        return parse(data) if data else (None, "it is empty")

    def moved(source: Path, target: Path) -> None:
        move(source, target)
        kept.append(target.name)

    def refreshed(self: Any, data: bytes | None, error: str) -> list[str]:
        kept.clear()
        return [*refresh(self, data, error), *(f"{self.label} cannot be read, so it is kept as {name}" for name in kept)]

    with mock.patch.object(settings, "parse", parsed), mock.patch.object(settings, "_move", moved), mock.patch.object(settings.File, "_refresh", refreshed):
        yield

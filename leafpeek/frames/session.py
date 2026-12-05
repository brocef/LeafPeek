"""Session files for `leafpeek collect` (milestone 0 spec, "leafpeek collect").

A session file is YAML, kept in the repository under `sessions/`. It names its purpose, the collection set its
recording belongs to, and its steps. See `sessions/example.yaml` for every field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from leafpeek.frames.sampling import DEFAULT_THRESHOLD

SETS = ("building", "checking", "none")
UI_SIZES = ("default", "ideal")


class SessionError(ValueError):
    pass


@dataclass(frozen=True)
class Step:
    id: str
    instructions: str
    settings: dict[str, Any]
    window: tuple[int, int] | None = None
    full_screen: bool = False
    duration: float = 30.0
    rate: float = 4.0
    sample: str = "distinct"


@dataclass(frozen=True)
class Session:
    path: Path
    purpose: str
    set: str
    steps: list[Step] = field(default_factory=list)
    threshold: float = DEFAULT_THRESHOLD


def _step(raw: Any, number: int) -> Step:
    where = f"step {number}"
    if not isinstance(raw, dict):
        raise SessionError(f"{where} must be a mapping of fields")
    for needed in ("id", "instructions"):
        if not raw.get(needed):
            raise SessionError(f"{where} needs '{needed}'")
    where = f"step '{raw['id']}'"
    settings = dict(raw.get("settings") or {})
    settings.setdefault("ui_size", "default")
    settings.setdefault("filter", None)
    if settings["ui_size"] not in UI_SIZES:
        raise SessionError(f"{where}: settings.ui_size must be one of {', '.join(UI_SIZES)}, not {settings['ui_size']!r}")
    if settings["filter"] not in (True, False, None):
        raise SessionError(f"{where}: settings.filter must be true, false or left out")
    window = raw.get("window")
    if window is not None:
        try:
            window = (int(window["width"]), int(window["height"]))
        except (KeyError, TypeError, ValueError):
            raise SessionError(f"{where}: window must be {{width: <number>, height: <number>}}") from None
    sample = raw.get("sample", "distinct")
    if sample not in ("all", "distinct"):
        raise SessionError(f"{where}: sample must be 'all' or 'distinct'")
    rate = float(raw.get("rate", 4))
    if not 0 < rate <= 10:
        raise SessionError(f"{where}: rate must be above 0 and at most 10")
    duration = float(raw.get("duration", 30))
    if duration <= 0:
        raise SessionError(f"{where}: duration must be above 0")
    return Step(id=str(raw["id"]), instructions=str(raw["instructions"]).strip(), settings=settings, window=window,
                full_screen=bool(raw.get("full_screen", False)), duration=duration, rate=rate, sample=sample)


def load(path: str | Path) -> Session:
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise SessionError(f"{path} could not be read: {error}") from error
    if not isinstance(raw, dict):
        raise SessionError(f"{path} must be a mapping with purpose, set and steps")
    chosen = raw.get("set", "none")
    if chosen not in SETS:
        raise SessionError(f"{path}: set must be one of {', '.join(SETS)}")
    steps = [_step(s, n) for n, s in enumerate(raw.get("steps") or [], start=1)]
    if not steps:
        raise SessionError(f"{path} must have at least one step")
    ids = [s.id for s in steps]
    if len(set(ids)) != len(ids):
        raise SessionError(f"{path}: step ids must be different from each other")
    return Session(path=path, purpose=str(raw.get("purpose", "")).strip(), set=chosen, steps=steps,
                   threshold=float(raw.get("threshold", DEFAULT_THRESHOLD)))

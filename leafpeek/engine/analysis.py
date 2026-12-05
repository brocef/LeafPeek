"""Everything that can be read from one frame (design sections 6.3 to 6.6)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from leafpeek.extend import AreaSpec, Extension, GroupCheck, PanelDefinition, PanelPlace, Reader, Reading


def _locate(panel: PanelDefinition, pixels: np.ndarray) -> PanelPlace | Reading:
    try:
        place = panel.locate(pixels)
    except Exception:  # an extension's mistake must not stop the others
        return Reading.none("failed")
    return place if isinstance(place, (PanelPlace, Reading)) else Reading.none("failed")


def _agrees(check: GroupCheck, values: dict) -> bool:
    try:
        return bool(check.agrees(values))
    except Exception:  # without an answer, the values are not trusted
        return False


def _size(place: PanelPlace, spec: AreaSpec, pixels: np.ndarray) -> tuple[int, int]:
    if not spec.cut:
        return spec.width, spec.height
    return max(0, min(spec.width, pixels.shape[1] - place.x - spec.x)), max(0, min(spec.height, pixels.shape[0] - place.y - spec.y))


def _read(reader: Reader, panels: dict[str, PanelDefinition], places: dict[str, PanelPlace | Reading],
          pixels: np.ndarray) -> dict[str, Reading]:
    try:
        place = places[reader.panel]
        if not isinstance(place, PanelPlace):
            return {name: place for name in reader.produces}
        spec = panels[reader.panel].areas[reader.area]
        x, y = place.x + spec.x, place.y + spec.y
        width, height = _size(place, spec, pixels)
        if x < 0 or y < 0 or y + height > pixels.shape[0] or x + width > pixels.shape[1]:
            return {name: Reading.none("off_screen") for name in reader.produces}
        found = dict(reader.read(pixels[y:y + height, x:x + width]))
    except Exception:  # an extension's mistake must not stop the others
        found = {}
    return {name: found[name] if isinstance(found.get(name), Reading) else Reading.none("failed") for name in reader.produces}


def _scale(pixels: np.ndarray) -> int:
    """2 when the game draws its interface at double size, as it does in tall windows under UI Size Ideal. Each pixel is then repeated exactly, which the
    status bar's place at the bottom shows."""
    height, width = pixels.shape[:2]
    if height < 1440 or height % 2 or width % 2:
        return 1
    bar = pixels[height - 48:, max(0, width // 2 - 790):width // 2 + 790]  # only the bar itself: the game's world beside it is not doubled
    doubled = (bar[::2, ::2] == bar[1::2, 1::2]).all(axis=-1).mean() > 0.95
    return 2 if doubled and bar.max() > 40 else 1  # a black bar of full screen looks doubled too


@dataclass(frozen=True)
class ReadArea:
    """Where a reader looked in a frame, and why it read nothing, if so."""

    x: int
    y: int
    width: int
    height: int
    reason: str
    scale: int = 1  # how many pixels of the picture one pixel of the interface takes


def analyse(pixels: np.ndarray, extensions: Iterable[Extension], areas: dict[str, ReadArea] | None = None) -> dict[str, Reading]:
    """Every value the extensions produce. All of them describe this one frame. `areas` is filled with where each reader looked, when its panel was found.
    Extensions always see the interface at its normal size."""
    scale = _scale(pixels)
    pixels = pixels.view() if scale == 1 else np.ascontiguousarray(pixels[::scale, ::scale])
    pixels.flags.writeable = False
    readings: dict[str, Reading] = {}
    extensions = list(extensions)
    panels = {panel.name: panel for extension in extensions for panel in extension.panels}
    places = {name: _locate(panel, pixels) for name, panel in panels.items()}
    for extension in extensions:
        for reader in extension.readers:
            readings.update(_read(reader, panels, places, pixels))
    for extension in extensions:
        for check in extension.checks:
            values = {name: readings[name].value for name in check.values if name in readings}
            if len(values) == len(check.values) and all(v is not None for v in values.values()) and not _agrees(check, values):
                readings.update({name: Reading.none("disagree") for name in check.values})
    for reader in (r for extension in extensions for r in extension.readers if areas is not None):
        place = places.get(reader.panel)
        spec = panels[reader.panel].areas.get(reader.area) if isinstance(place, PanelPlace) else None
        if spec is not None:
            reason = next((readings[n].reason for n in reader.produces if n in readings and readings[n].value is None), "")
            areas[reader.name] = ReadArea(*(scale * n for n in (place.x + spec.x, place.y + spec.y, *_size(place, spec, pixels))), reason, scale)
    return readings

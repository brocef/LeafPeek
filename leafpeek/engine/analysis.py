"""Everything that can be read from one frame (design sections 6.3 to 6.6)."""

from __future__ import annotations

import logging
from collections.abc import Collection, Iterable
from dataclasses import dataclass

import cv2
import numpy as np

from leafpeek import extend
from leafpeek.engine.glyphs import FONT_SETS
from leafpeek.engine.kept import Kept, remembering
from leafpeek.extend import AreaSpec, Extension, GroupCheck, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread
from leafpeek.frames.parts import Parts, Place

log = logging.getLogger("leafpeek")
_told: set[tuple[str, str]] = set()  # (reader, kind of error) already logged: a reader that fails does so on every frame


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
    except Exception as error:  # an extension's mistake must not stop the others
        told = (str(getattr(reader, "name", type(reader).__name__)), type(error).__name__)
        if told not in _told:
            _told.add(told)
            log.exception("the reader %s failed (%s); its values are given as failed, and this is said once", *told)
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


NOT_NEEDED = "not_needed"  # the reason of a panel that was found and not read, since nobody needs what stands in it
STATUS_BAR = "status_bar"  # the panel whose place tells the interface's size, as in `_scale`
STARTS = ((0, 0), (1, 0), (0, 1), (1, 1))  # where the 2 x 2 blocks of a doubled interface can start: row, column


ABOVE = 8  # how far above the status bar's badge `_spread` begins to measure, in pixels of the interface


def _spread(pixels: np.ndarray, top: int, left: int, down: int, across: int) -> float:
    """How much the pixels differ inside 2 x 2 blocks that start at (down, across), around the status bar found at (top, left) in the halved picture."""
    y, x = 2 * max(0, top - ABOVE) + down, 2 * max(0, left) + across
    area = pixels[y:y + 60, x:x + 1120]
    area = area[:area.shape[0] // 2 * 2, :area.shape[1] // 2 * 2].astype(np.int16)
    if not area.size:
        return float("inf")
    # The mean distance of each value from its block's mean, in whole numbers: with s the block's sum, |a - s/4| = |4a - s| / 4. Each
    # distance is a whole number of quarters and the area holds at most 201,600 values, so a sum of them in floating point is exact in
    # any order: the mean of the distances, as NumPy took it before (one division of that sum by their number), is k / 4 / n. About three
    # times as fast (work item 2026-12-21-find-the-panels-faster-in-browser-pictures-look-near-where-each-was-last-and-search-for-the-description).
    corners = area[0::2, 0::2], area[0::2, 1::2], area[1::2, 0::2], area[1::2, 1::2]
    total = corners[0] + corners[1] + corners[2] + corners[3]
    k = sum(int(np.abs(4 * one - total).sum(dtype=np.int64)) for one in corners)
    return k / 4 / area.size


class _Halved:
    """The picture `_halved` gives for a start, of which only the pieces asked for are made. The status bar is looked for in a few corners
    of the picture, at each of the four starts, and only the picture of one start is read."""

    def __init__(self, pixels: np.ndarray, down: int, across: int) -> None:
        self._pixels, self._down, self._across = pixels, down, across
        self.shape = (pixels.shape[0] - down) // 2, (pixels.shape[1] - across) // 2, *pixels.shape[2:]

    def __getitem__(self, piece: tuple[slice, slice]) -> np.ndarray:
        (top, bottom, _), (left, right, _) = (along.indices(length) for along, length in zip(piece, self.shape))
        if bottom <= top or right <= left:
            return np.zeros((max(0, bottom - top), max(0, right - left), *self.shape[2:]), self._pixels.dtype)
        down, across = self._down, self._across
        return _halved(self._pixels[down + 2 * top:down + 2 * bottom, across + 2 * left:across + 2 * right], 0, 0)

    def whole(self) -> np.ndarray:
        found = _halved(self._pixels, self._down, self._across)
        found.flags.writeable = False
        return found


def _doubled(pixels: np.ndarray, panel: PanelDefinition) -> tuple[np.ndarray, tuple[int, int], PanelPlace] | None:
    """The picture with each 2 x 2 block averaged into one pixel, where the blocks start, and where the status bar is in it, when it is
    found; or None.
    A browser's pictures are near copies only, and one can be a row lower than the next. Finding the status bar cannot tell where the blocks
    start, as its artwork is found at either row; how much the pixels around it differ inside the blocks tells clearly (about 1.3 at the right
    start in Chrome's pictures, 9 or more at the others). Whether the picture is doubled is decided by the status bar being found, not by that
    measure: an interface at normal size differs only a little more inside the blocks (about 4.0)."""
    if min(pixels.shape[:2]) < 4:  # too small to halve from every start
        return None
    found = []
    for start in STARTS:
        halved = _Halved(pixels, *start)
        place = _locate(panel, halved if getattr(panel, "_asks_for_pieces", False) else halved.whole())
        if isinstance(place, PanelPlace):
            found.append((start, halved, place))
    if not found:
        return None
    first = found[0][2]
    start, halved, place = min(found, key=lambda one: _spread(pixels, first.y, first.x, *one[0]))
    return halved.whole(), start, place


def _halved(pixels: np.ndarray, down: int, across: int) -> np.ndarray:
    """Each 2 x 2 block, starting at that row and column, averaged into one pixel."""
    height, width = (pixels.shape[0] - down) // 2, (pixels.shape[1] - across) // 2
    return cv2.resize(pixels[down:down + 2 * height, across:across + 2 * width], (width, height), interpolation=cv2.INTER_AREA)


def _every_other(pixels: np.ndarray) -> np.ndarray:
    """`pixels[::2, ::2]` as an array of its own. OpenCV's nearest pixel of a picture halved exactly is each block's first one, and it takes 0.1 ms at
    2560 x 1440 where NumPy takes 2.4 (measured 2026-12-25). A side with an odd number of pixels is not halved exactly."""
    height, width = pixels.shape[:2]
    if height % 2 or width % 2 or not pixels.size:
        return pixels[::2, ::2].copy()
    return cv2.resize(pixels, (width // 2, height // 2), interpolation=cv2.INTER_NEAREST)


@dataclass(frozen=True)
class Decided:
    """The size a full-size picture shows the interface at, and the picture with it at its normal size."""

    pixels: np.ndarray
    start: tuple[int, int] | None  # the row and column where the 2 x 2 blocks of a doubled interface begin; None at normal size
    exact: bool  # every other pixel was taken, and not each block's average (`ReadArea.exact`)
    bar: PanelPlace | Reading | None  # where the status bar is in `pixels`, or why it is not there; None when that was not looked for


def decided_start(pixels: np.ndarray, status_bar: PanelDefinition | None) -> Decided:
    """Whether the interface is doubled in this full-size picture, and where its blocks begin. Without the status bar's panel only an exact
    double is known."""
    if _scale(pixels) == 2:
        return Decided(_every_other(pixels), (0, 0), True, None)
    normal = pixels.view()
    normal.flags.writeable = False
    if pixels.shape[0] < 1440 or status_bar is None:
        return Decided(normal, None, False, None)
    # The status bar first: when it is found only in the halved picture, the other panels are looked for there alone.
    bar = _locate(status_bar, normal)
    doubled = None if isinstance(bar, PanelPlace) else _doubled(pixels, status_bar)  # perhaps near copies, as a browser sends them
    return Decided(normal, None, False, bar) if doubled is None else Decided(*doubled[:2], False, doubled[2])


@dataclass(frozen=True)
class ReadArea:
    """Where a reader looked in a frame, and why it read nothing, if so."""

    x: int
    y: int
    width: int
    height: int
    reason: str
    scale: int = 1  # how many pixels of the picture one pixel of the interface takes
    down: int = 0  # at scale 2, the row and column where the 2 x 2 blocks start
    across: int = 0
    browser: bool = False  # the picture came through a browser's screen sharing (`leafpeek.extend.from_browser`)
    # At scale 2, whether the readers were given every other pixel, as when `_scale` finds the status bar an exact double; otherwise each
    # 2 x 2 block was averaged (`_doubled`). The game's world beside the panels is not doubled, so there the two pictures differ.
    exact: bool = False


@dataclass(frozen=True)
class UnreadPart:
    """What a reader, or the search for its panel, said of a part that it could not read (`leafpeek.extend.Unread`), with its place in the picture."""

    reader: str  # its name; for a panel that cannot be read, that of the panel's first reader
    part: str
    code: str
    facts: tuple[tuple[str, int | str], ...] = ()
    place: tuple[int, int, int, int] | None = None  # x, y, width and height in the picture's own pixels


def _unread(reader: str, readings: Iterable[Reading], reasons: Reasons, corner: tuple[int, int], size: tuple[int, int, int]) -> list[UnreadPart]:
    """What is passed on of what these readings say, each part once: all that `reasons` allow. `corner`: where the places are counted from, in the
    interface's pixels. `size`: the interface's scale, and the row and column where its blocks begin. It never raises, and that something was left out is told
    once, without the words."""
    found, (scale, down, across) = [], size

    def passed(one: Unread) -> UnreadPart:
        if not reasons.allow(one):
            raise ValueError("not declared")
        place = None
        if one.place is not None:
            x, y, width, height = map(int, one.place)
            place = scale * (corner[0] + x) + across, scale * (corner[1] + y) + down, scale * width, scale * height
        return UnreadPart(reader, one.part, one.code, tuple((name, fact) for name, fact in one.facts), place)

    for reading in readings:
        try:
            for one in reading.unread:
                try:
                    if (part := passed(one)) not in found:
                        found.append(part)
                except Exception:
                    _undeclared(reader)
        except Exception:  # not even a list
            _undeclared(reader)
    return found


def _says(reading: Reading) -> bool:
    """Whether it says anything of unread parts. What is not even a tuple counts, and `_unread` leaves it out: some things have no truth value."""
    return not isinstance(reading.unread, tuple) or len(reading.unread) > 0


def _undeclared(reader: str) -> None:
    """Says it once for each reader. What is wrong may be text of the game, so neither that nor the error is logged."""
    if (told := (reader, "unread")) not in _told:
        _told.add(told)
        log.warning("the reader %s says something of an unread part that its extension does not declare; it is left out, and this is said once", reader)


def interface(pixels: np.ndarray, area: ReadArea) -> np.ndarray:
    """The picture as the readers saw it, with the interface at its normal size: what an area's coordinates, less its block start and divided by
    its scale, point into. At scale 2 that is every other pixel when the readers were given those (`ReadArea.exact`), and each 2 x 2 block
    averaged otherwise. The two differ where blocks are not exact copies, as over the game's world."""
    if area.scale == 1:
        return pixels
    return _every_other(pixels[area.down:, area.across:]) if area.exact else _halved(pixels, area.down, area.across)


def corner(area: ReadArea) -> tuple[int, int]:
    """Where an area starts in the picture `interface` gives for it."""
    return (area.x - area.across) // area.scale, (area.y - area.down) // area.scale


def _in_its_place(place: PanelPlace, areas: Iterable[AreaSpec], filled: Place, pixels: np.ndarray) -> bool:
    """Whether a panel's areas lie wholly in the part of the picture that was sent for it. What lies off the picture does not count."""
    left, top, width, height = filled
    for spec in areas:
        x, y = place.x + spec.x, place.y + spec.y
        if (max(0, x) < left or max(0, y) < top or min(pixels.shape[1], x + spec.width) > left + width
                or min(pixels.shape[0], y + spec.height) > top + height):
            return False
    return True


def panels_by_name(extensions: Iterable[Extension]) -> dict[str, PanelDefinition]:
    """Each panel by its name. Two different panels with one name are refused: the later one would take the other's place, and
    that panel's readers would read the wrong part of the picture."""
    panels: dict[str, PanelDefinition] = {}
    for extension in extensions:
        for panel in extension.panels:
            if panels.setdefault(panel.name, panel) is not panel:
                raise ValueError(f"two panels are named {panel.name!r}; the one of extension {extension.name!r} needs another name")
    return panels


def analyse(pixels: np.ndarray, extensions: Iterable[Extension], areas: dict[str, ReadArea] | None = None, browser: bool = False,
            font_set: str = "crossover", parts: Parts | None = None, unseen: set[str] | None = None,
            lost: set[str] | None = None, kept: Kept | None = None, unread: list[UnreadPart] | None = None,
            needed: Collection[str] | None = None) -> dict[str, Reading]:
    """Every value the extensions produce. All of them describe this one frame. `areas` is filled with where each reader looked, when its panel was found.
    Extensions always see the interface at its normal size. The areas are at the given picture's own coordinates. `browser` says that the
    picture came through a browser's screen sharing; extensions can ask `leafpeek.extend.from_browser()` while they read it. `font_set`
    is the letters of the text the operating system draws there (design section 9); extensions ask `leafpeek.extend.font_set()`.
    `parts` is how the picture was made, when it was sent in parts: the interface's size is then not searched for, and only the panels it
    names are looked for, each in its place. `unseen` is filled with the values of the other panels, which were not looked for (their reason
    is `not_looked_for`), and `lost` with the named panels that were not found in their places. `kept` is the memory of an engine that reads one picture after
    another (`leafpeek.engine.kept`): with it the answers are the same, and come sooner where the pixels are. `unread` is filled with the parts that the
    readers say they could not read, also of panels that could not be read as a whole. `needed` names the panels whose contents somebody needs, None for
    all. The others are looked for like these, and no reader of theirs runs: their values, and their areas, have the reason `not_needed` where the
    panel was found, and else the reason why it was not."""
    if font_set not in FONT_SETS:
        raise ValueError(f"unknown font set {font_set!r}; known: {', '.join(FONT_SETS)}")
    with extend._reading_as(browser, font_set), remembering(kept):
        return _analyse(pixels, extensions, areas, browser, parts, needed, set() if unseen is None else unseen, set() if lost is None else lost,
                        [] if unread is None else unread)


def _analyse(pixels: np.ndarray, extensions: Iterable[Extension], areas: dict[str, ReadArea] | None, browser: bool, parts: Parts | None,
             needed: Collection[str] | None, unseen: set[str], lost: set[str], unread: list[UnreadPart]) -> dict[str, Reading]:
    extensions = list(extensions)
    panels = panels_by_name(extensions)
    unneeded = set() if needed is None else panels.keys() - set(needed)

    def located(picture: np.ndarray, known: dict[str, PanelPlace | Reading]) -> dict[str, PanelPlace | Reading]:
        picture.flags.writeable = False
        return {name: known[name] if name in known else _locate(panel, picture) for name, panel in panels.items()}

    known: dict[str, PanelPlace | Reading] = {}
    unnamed: set[str] = set()  # the panels not looked for
    if parts is not None:
        scale, (down, across), exact = 1 if parts.start is None else 2, parts.start or (0, 0), parts.exact
        height, width = (pixels.shape[0] - down) // scale * scale, (pixels.shape[1] - across) // scale * scale  # whole blocks
        pixels = pixels[down:down + height:scale, across:across + width:scale]
        pixels = pixels.view() if scale == 1 else np.ascontiguousarray(pixels)
        unnamed = set() if parts.places is None else panels.keys() - parts.places.keys()
        known = {name: Reading.none("not_looked_for") for name in unnamed}
    else:
        decided = decided_start(pixels, panels.get(STATUS_BAR))
        pixels, scale, (down, across), exact = decided.pixels, 1 if decided.start is None else 2, decided.start or (0, 0), decided.exact
        if decided.bar is not None:
            known[STATUS_BAR] = decided.bar
    places = located(pixels, known)
    if parts is not None and parts.places is not None:
        for name in panels.keys() & parts.places.keys():
            specs = [panels[name].areas[r.area] for e in extensions for r in e.readers if r.panel == name and r.area in panels[name].areas]
            if isinstance(places[name], PanelPlace):
                inside = [place for place in panels[name]._in_a_part(pixels, places[name]) if _in_its_place(place, specs, parts.places[name], pixels)]
                places[name] = inside[0] if len(inside) == 1 else Reading.none("moved")
            else:  # its own reason, such as `not_open`, would speak of the whole picture
                places[name] = Reading.none("not_in_its_place")
            if not isinstance(places[name], PanelPlace):
                lost.add(name)
    readings: dict[str, Reading] = {}
    size = scale, down, across
    for name, place in places.items():
        if isinstance(place, Reading) and _says(place) and name not in unneeded:
            of = next(extension for extension in extensions if any(panel is panels[name] for panel in extension.panels))
            unread += _unread(next((r.name for e in extensions for r in e.readers if r.panel == name), name), [place], of.reasons, (0, 0), size)
    # What readers work out from this picture, once (`leafpeek.extend._frame`)
    shared = extend._FRAME.set(extend.Frame(pixels, start=(down, across) if scale == 2 else None))
    try:
        for extension in extensions:
            for reader in extension.readers:
                place, left_out = places.get(reader.panel), reader.panel in unneeded
                found = (dict.fromkeys(reader.produces, Reading.none(NOT_NEEDED)) if left_out and isinstance(place, PanelPlace)
                         else _read(reader, panels, places, pixels))
                if isinstance(place, PanelPlace):  # otherwise the panel's own were taken above
                    if said := [reading for reading in found.values() if _says(reading)]:
                        spec = panels[reader.panel].areas[reader.area]
                        unread += _unread(reader.name, said, extension.reasons, (place.x + spec.x, place.y + spec.y), size)
                if unnamed and reader.panel in unnamed:  # a value that a named panel gives too was looked for there
                    unseen.update(found.keys() - readings.keys())
                    readings = found | readings
                elif left_out:  # nor does it take away a value that a needed panel gives too
                    readings = found | readings
                else:
                    readings.update(found)
                    unseen.difference_update(found)
    finally:
        extend._FRAME.reset(shared)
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
            width, height = _size(place, spec, pixels)
            areas[reader.name] = ReadArea(scale * (place.x + spec.x) + across, scale * (place.y + spec.y) + down, scale * width, scale * height,
                                          reason, scale, down, across, browser, exact)
    return readings

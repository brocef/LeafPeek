"""The built-in status bar: level, EXP, HP, MP, character name and job, at 1× (design sections 6.3 to 6.6).

It is an extension like any other. Positions are relative to the top-left corner of the "LV." badge.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin.exp_need import EXACT, NEED_FELL, NEXT, NOT_TOLD, SAME, compare_needs, need, relation
from leafpeek.frames import pictures
from leafpeek.engine.glyphs import TEMPLATES, Font, columns, overlaid, per_set
from leafpeek.extend import AreaSpec, Extension, GroupCheck, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition

LABELS = {"lv": (0, 0, 27, 13), "hp": (207, -6, 18, 9), "mp": (316, -6, 19, 9), "exp": (428, -6, 21, 9)}  # x, y, width, height
MATCH = 0.97  # 1 is a perfect match; the same artwork at another scale reaches about 0.9
NEAR = 3  # the status bar can sit a pixel or two from its usual place
# A browser's screen sharing sends video pictures, which keep brightness for every pixel but colour only once per 2 x 2 block, so
# a colour spreads a column or a row into its neighbours. The numbers and the level are therefore told from the bar behind them by
# brightness (BT.709, the weights the browser's video uses), which comes through at normal size as well as doubled.
INK = 140  # numbers: digits 255 (196 in some dimmed frames), brackets 174 to 182, the bar behind them 93 or less
TILE = 90  # the level's two tiles are 114 to 153 bright; the gap between them is 27 to 31. A browser loses the orange of their first column.
# The level's digits are told two ways, and a pixel counts if either says so. By colour, the lowest of the three channels is above
# WHITE: in smoothed captures the digits' edges blend into the orange and are as bright as some of the digit, but not as white. By
# brightness, above DIGIT: a browser spreads the orange into the digits' edges, which stay 237 or brighter. Nothing on a tile that is
# not digit is brighter than 189 in any recording, or 153 in a browser's picture.
WHITE = 170
DIGIT = 215
STEADY = 4  # how much the bar behind a job or name may vary within one row before it counts as covered (2 in the game's own pixels)
JOBS = ("Beginner", "Swordman", "Fighter", "Page", "Spearman", "Crusader", "White Knight", "Dragon Knight", "Magician",
        "Wizard", "Cleric", "Mage", "Priest", "Archer", "Hunter", "Crossbowman", "Ranger", "Sniper", "Rogue", "Assassin",
        "Bandit", "Hermit", "Chief Bandit")


@cache
def _label(name: str) -> np.ndarray:
    return pictures.read(str(TEMPLATES / f"{name}.png"))


def expected_place(shape: tuple[int, ...]) -> tuple[int, int]:
    """Where the "LV." badge is in a frame whose interface is at 1×: the interface is 1024 wide, centred at the bottom."""
    return (shape[1] - 1024) // 2 + 125, shape[0] - 24


def _find(pixels: np.ndarray, name: str, x: int, y: int, near: int) -> tuple[float, int, int]:
    """The label's best match within `near` pixels of a place, and where."""
    label = _label(name)
    h, w = label.shape[:2]
    left, top = max(0, x - near), max(0, y - near)
    part = pixels[top:y + h + near, left:x + w + near]
    if part.shape[0] < h or part.shape[1] < w:
        return 0.0, x, y
    _, score, _, (dx, dy) = cv2.minMaxLoc(cv2.matchTemplate(part, label, cv2.TM_CCOEFF_NORMED))
    return float(score), left + dx, top + dy


def find_above_black_bar(pixels: np.ndarray) -> tuple[float, int, int]:
    """The badge in full screen under UI Size Ideal, where a picture with black bars above and below has the status bar at 1×, but higher up.
    It is still in the middle from left to right, so only its own columns are searched."""
    x, _ = expected_place(pixels.shape)
    left = max(0, x - NEAR)
    strip = pixels[:, left:x + LABELS["lv"][2] + NEAR]
    if strip.shape[0] < LABELS["lv"][3] or strip.shape[1] < LABELS["lv"][2]:
        return 0.0, 0, 0
    _, score, _, (dx, dy) = cv2.minMaxLoc(cv2.matchTemplate(strip, _label("lv"), cv2.TM_CCOEFF_NORMED))
    return float(score), left + dx, dy


# The status bar drawn at a scale LeafPeek does not read (design 6.2; work item
# 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting). UI Size Default enlarges the interface with smoothing
# by the window's height / 768, and in full screen also by the stretch of the game's resolution to the screen. Only the badge is
# looked for there, to tell such a setting from a covered bar; nothing is read.
# Every size the game offers, windowed or as a full-screen resolution (the reference project's ui_layout.py GAME_SIZES, as in
# leafpeek/platform/mac/windows.py, which a reader does not import).
GAME_SIZES = ((800, 600), (1024, 768), (1280, 720), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440), (2560, 1600),
              (2732, 1536), (3840, 2160))
# Measured on 2026-12-18 (the item's spec, "The measurements"): the badge at its right scale scores 0.973 to 0.990 in the Mac's
# 208 real Default pictures; nothing else, on either computer, scores above 0.611. The bound is midway.
OTHER_SCALE = 0.79
ANOTHER_SCALE = "another_scale"  # the reason `locate` gives then; `DisplayModeCount` turns it into a public one


WINDOW, FULL_SCREEN = "window", "full screen"


@dataclass(frozen=True)
class DefaultScale:
    """A scale at which UI Size Default can draw the interface in a picture, where the badge then is, and the ways of showing the
    game that give it: (WINDOW or FULL_SCREEN, the game's size or resolution)."""

    scale: float
    x: float
    y: float
    ways: tuple[tuple[str, tuple[int, int]], ...]


def default_scales(width: int, height: int) -> list[DefaultScale]:
    """Each scale at which UI Size Default can draw the badge in a picture of this size: windowed at the picture's own size, or
    in full screen at a resolution stretched by the smaller of the two ratios and centred. The scales LeafPeek reads, 1 and 2,
    are left out."""
    found: dict[float, DefaultScale] = {}
    for way, (w, h) in ((WINDOW, (width, height)), *((FULL_SCREEN, size) for size in GAME_SIZES)):
        if w > width or h > height:
            continue
        stretch = min(width / w, height / h)
        scale = stretch * max(1.0, h / 768)
        if abs(scale - 1) < 0.01 or abs(scale - 2) < 0.01:
            continue
        key = round(scale, 4)
        if key in found:
            found[key] = DefaultScale(found[key].scale, found[key].x, found[key].y, (*found[key].ways, (way, (w, h))))
        else:
            bottom = (height + h * stretch) / 2
            found[key] = DefaultScale(scale, width / 2 - (512 - 125) * scale, bottom - 24 * scale, ((way, (w, h)),))
    return list(found.values())


@cache
def drawn_badge(scale: float, filtered: bool) -> np.ndarray:
    """The badge enlarged with smoothing, as UI Size Default draws it; with the filter, also sharpened as design 6.2 says (the
    picture plus 1.1 times its difference from a copy blurred by 0.55 x scale)."""
    label = _label("lv")
    size = (max(1, round(label.shape[1] * scale)), max(1, round(label.shape[0] * scale)))
    drawn = cv2.resize(label, size, interpolation=cv2.INTER_LINEAR).astype(np.float32)
    if filtered:
        drawn = drawn + 1.1 * (drawn - cv2.GaussianBlur(drawn, (0, 0), 0.55 * scale))
    return np.clip(drawn, 0, 255).astype(np.uint8)


def other_scale(pixels: np.ndarray) -> tuple[float, DefaultScale | None]:
    """The badge's best score at the scales UI Size Default can give at this picture's size, and that scale (0 and None when
    none can)."""
    best: tuple[float, DefaultScale | None] = (0.0, None)
    for at in default_scales(pixels.shape[1], pixels.shape[0]):
        near = max(4, round(3 * at.scale))
        for filtered in (False, True):
            drawn = drawn_badge(round(at.scale, 4), filtered)
            h, w = drawn.shape[:2]
            left, top = max(0, round(at.x) - near), max(0, round(at.y) - near)
            part = pixels[top:round(at.y) + h + near, left:round(at.x) + w + near]
            if part.shape[0] < h or part.shape[1] < w:
                continue
            score = float(cv2.minMaxLoc(cv2.matchTemplate(part, drawn, cv2.TM_CCOEFF_NORMED))[1])
            if score > best[0]:
                best = (score, at)
    return best


# Where UI Size Ideal is Supported, by system and way of showing the game: docs/compatibility.md's Ideal column, which
# tests/test_status_bar.py compares with this table. Elsewhere it is untested, and the advice says "try".
IDEAL_SUPPORTED = {
    ("mac", WINDOW): {(1024, 768), (1280, 720), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440)},
    ("mac", FULL_SCREEN): {(1024, 768), (1280, 720), (1366, 768)},
    ("windows", WINDOW): set(),
    ("windows", FULL_SCREEN): {(2560, 1440)},
}
UNREADABLE = "LeafPeek cannot read the game at this UI Size."


def advice(system: str, at: DefaultScale | None, size: tuple[int, int]) -> str:
    """What a player is told when the interface is drawn at a scale LeafPeek does not read, in a picture of this size (width,
    height). A picture cannot tell apart the ways of showing the game that give one scale (on a wide screen, many full-screen
    resolutions do). The game at the picture's own size is the likely one, but a window and a full screen of that size give the
    same picture: "Set" only when Ideal is supported for both (each that gives the scale). With no way of the picture's own
    size, "Set" only when Ideal is supported for every way that gives the scale. "Try setting" otherwise: never "Set" where
    docs/compatibility.md does not mark Ideal supported."""
    ways = at.ways if at is not None else ()
    supported = [size_of in IDEAL_SUPPORTED.get((system, way), ()) for way, size_of in ways]
    own = [ok for (_, size_of), ok in zip(ways, supported) if size_of == size]
    known = all(own) if own else bool(supported) and all(supported)
    return f"{UNREADABLE} {'Set' if known else 'Try setting'} UI Size to Ideal in the game's options."


PICTURES = 20  # pictures in a row at another scale before the setting is called unsupported (design 6.2)


@dataclass(frozen=True)
class Counted:
    """A picture's readings with the public reasons, and what changed: `began` is the notice when the setting has just been called
    unsupported, `ended` the notice that no longer holds. `scales` are the scales tried, for the log."""

    readings: dict[str, Reading]
    began: str = ""
    ended: str = ""
    scales: tuple[float, ...] = ()


class DisplayModeCount:
    """Counts the pictures in a row in which the status bar is drawn at a scale LeafPeek does not read (design 6.2). One for each
    stream of pictures: the engine, `leafpeek read`, and each picture of browser-check. `analyse` keeps nothing between pictures;
    its `another_scale` becomes `display_mode_unknown` here, and `unsupported_display_mode` from the 20th picture on.
    A picture with nothing of the bar found neither adds nor clears; the bar found at its normal size, or a new picture size,
    clears."""

    def __init__(self, system: str) -> None:
        self.system = system
        self._count, self._size, self._notice = 0, None, ""

    def seen(self, readings: dict[str, Reading], pixels: np.ndarray) -> Counted:
        ended = self.clear() if pixels.shape[:2] != self._size else ""
        self._size = pixels.shape[:2]
        level = readings.get("level")
        if level is None:  # no status bar among the extensions
            return Counted(readings, ended=ended)
        reason = level.reason if level.value is None else ""
        began, scales = "", ()
        if reason == ANOTHER_SCALE:
            self._count += 1
            if self._count >= PICTURES and not self._notice:
                at = other_scale(pixels)[1]
                self._notice = began = advice(self.system, at, (pixels.shape[1], pixels.shape[0]))
                scales = tuple(round(one.scale, 4) for one in default_scales(pixels.shape[1], pixels.shape[0]))
        elif reason != "display_mode_unknown":
            ended = self.clear() or ended
        public = "unsupported_display_mode" if self._notice else "display_mode_unknown"
        return Counted({name: Reading.none(public) if r.reason == ANOTHER_SCALE else r for name, r in readings.items()}, began, ended, scales)

    @property
    def notice(self) -> str:
        """The notice given and still holding, or ""."""
        return self._notice

    def clear(self) -> str:
        """Starts again, and gives the notice that no longer holds, if one was given."""
        ended, self._count, self._notice = self._notice, 0, ""
        return ended


class StatusBar(PanelDefinition):
    name = "status_bar"
    areas = {"level": AreaSpec(33, 0, 34, 13), "job": AreaSpec(67, -6, 128, 11), "name": AreaSpec(67, 8, 128, 11),
             "hp": AreaSpec(224, -7, 90, 12), "mp": AreaSpec(335, -7, 90, 12), "exp": AreaSpec(451, -7, 106, 12)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        x, y = expected_place(pixels.shape)
        score, left, top = _find(pixels, "lv", x, y, NEAR)
        if score >= MATCH:
            return PanelPlace(left, top)
        if any(_find(pixels, name, x + LABELS[name][0], y + LABELS[name][1], NEAR)[0] >= MATCH for name in ("hp", "mp", "exp")):
            return Reading.none("covered")
        score, left, top = find_above_black_bar(pixels)
        if score >= MATCH:
            return PanelPlace(left, top)
        # Nothing of the bar at its normal size: drawn at another scale, or covered, or not shown (login, loading).
        return Reading.none(ANOTHER_SCALE if other_scale(pixels)[0] >= OTHER_SCALE else "display_mode_unknown")


def brightness(area: np.ndarray) -> np.ndarray:
    """How bright each pixel is, from 0 to 255 (BT.709 luma; the pictures are blue, green, red)."""
    area = area.astype(float)
    return 0.0722 * area[..., 0] + 0.7152 * area[..., 1] + 0.2126 * area[..., 2]


def number_ink(area: np.ndarray) -> np.ndarray:
    """White characters and green brackets. The EXP area also holds the bright edge at the end of the EXP bar; it spans every row,
    while characters never reach the area's top or bottom row, so columns whose ink does are left out.

    That edge is at the EXP area's columns 102 to 105. An EXP text whose ink ends at column 98 or before (up to seven digits, or
    eight with a one-digit percentage) is read whole; a longer one loses its closing bracket there, or past the area, and is
    refused. What keeps a cut-off text from reading short is the closing bracket the pattern asks for and the check that the
    first letter starts at column 3; and since the number sits left of the "%", which must also be in view, a loss at the right
    end cannot shorten it (spec of 2026-12-05-read-exp-texts-of-ten-or-more-digits)."""
    ink = brightness(area) > INK
    ink[:, ink[0] | ink[-1]] = False
    return ink


def level_tiles(area: np.ndarray) -> list[np.ndarray]:
    """The white ink of each orange tile, or none unless there are exactly two whole tiles, as at levels 10 to 99."""
    light = brightness(area)
    if columns(light > TILE) != [(0, 11), (12, 23)]:
        return []
    white = (area.min(axis=2) > WHITE) | (light > DIGIT)
    return [white[:, 0:11], white[:, 12:23]]


class _Numbers(Reader):
    panel = "status_bar"
    start = -1  # the column the first character's space begins at: a bracket keeps one empty column on its left
    pattern = ""

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        text = _numbers().read(number_ink(area), self.start)
        found = re.fullmatch(self.pattern, text or "")
        if not found:
            return {name: Reading.none("unreadable") for name in self.produces}
        return {name: Reading.of(value) for name, value in zip(self.produces, self.values(found))}

    def values(self, found: re.Match) -> list:
        return [int(part) for part in found.groups()]


@per_set
def _numbers() -> Font:
    return Font.load("numbers")


@per_set
def _names() -> Font:
    letters = Font.load("names")
    return Font({c: g for c, g in letters.glyphs.items() if c.isalnum()})


@per_set
def _names_folded() -> Font:
    """The names' letters without the capital I, which has exactly the pixels of a lowercase l: every I is read as l."""
    return Font({c: g for c, g in _names().glyphs.items() if c != "I"})


@per_set
def _levels() -> dict[str, np.ndarray]:
    stored = overlaid("level")
    return {c: np.array([[p == "#" for p in row] for row in rows]) for c, rows in stored.items()}


class Hp(_Numbers):
    name, area, produces, pattern = "hp_text", "hp", ("hp", "hp_max"), r"\[(\d+)/(\d+)\]"


class Mp(_Numbers):
    name, area, produces, pattern = "mp_text", "mp", ("mp", "mp_max"), r"\[(\d+)/(\d+)\]"


class Exp(_Numbers):
    name, area, produces = "exp_text", "exp", ("exp", "exp_percent", "exp_format")
    start, pattern = 3, r"(\d{1,3}(?:,\d{3})*)\[(\d{1,2}\.\d\d)%\]"

    def values(self, found: re.Match) -> list:
        return [int(found[1].replace(",", "")), float(found[2]), "number_and_percent"]


class Level(Reader):
    name, panel, area, produces = "level_badge", "status_bar", "level", ("level",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        digits = [next((c for c, ink in _levels().items() if np.array_equal(ink, tile)), None) for tile in level_tiles(area)]
        if not digits or None in digits:
            return {"level": Reading.none("unreadable")}
        return {"level": Reading.of(int("".join(digits)))}


# The bar's colour (blue, green, red) behind each row of the job and of the name.
BEHIND = {"job": ((90, 86, 78), (86, 80, 72), (83, 77, 68), (79, 74, 66), (76, 71, 63), (74, 69, 60), (71, 65, 58), (69, 63, 55),
                  (66, 61, 53), (64, 59, 50), (62, 57, 49)),
          "name": ((62, 57, 49), (63, 58, 49), (63, 58, 49), (63, 58, 49), (63, 58, 49), (63, 58, 49), (63, 58, 49), (63, 58, 50),
                   (63, 58, 50), (62, 57, 49), (62, 57, 49))}


def _text_ink(area: np.ndarray, text: str) -> np.ndarray | None:
    """The ink of a name or job, or None when something covers part of its area. Unlike the numbers, these texts have no closing
    bracket, and some letters differ only in their top or bottom rows, so a cover would not show in the letters. The bar behind them
    has a known colour in each row, except for a faint edge one pixel around the letters. Captures can be a little darker as a whole."""
    ink = area.min(axis=2) > 170
    near = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    behind = np.array(BEHIND[text], float)
    plain = [row[~skip] for row, skip in zip(area.astype(float), near)]
    if not all(len(row) for row in plain):
        return None
    middle = np.array([np.median(row, axis=0) for row in plain])
    darker = float(np.median(middle / behind))
    if not 0.8 < darker < 1.1 or (np.abs(middle - darker * behind) > 3).any():
        return None
    return None if any((np.abs(row - m) > STEADY).any() for row, m in zip(plain, middle)) else ink


class Job(Reader):
    name, panel, area, produces = "job_text", "status_bar", "job", ("job",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        ink = _text_ink(area, "job")
        if ink is None:
            return {"job": Reading.none("covered")}
        letters = _names()  # a job the font set cannot draw is not among those it can read
        found = [job for job in JOBS if letters.can_draw(job) and np.array_equal(letters.draw(job, ink.shape[1], start=4), ink)]
        return {"job": Reading.of(found[0]) if len(found) == 1 else Reading.none("unreadable")}


class Name(Reader):
    name, panel, area, produces = "name_text", "status_bar", "name", ("character_name",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        ink = _text_ink(area, "name")
        if ink is None:
            return {"character_name": Reading.none("covered")}
        texts = _names().texts(ink, start=4, limit=2)
        if len(texts) > 1:
            return {"character_name": Reading.none("ambiguous")}  # a capital I and a lowercase l have the same pixels
        return {"character_name": Reading.of(texts[0]) if texts else Reading.none("unreadable")}


class FoldedName(Reader):
    """The character's name with every capital I written as a lowercase l (`character_name_folded`). `character_name` is not
    read when the name has either letter, since the two have the same pixels; this value is the same whichever letters the name
    has, so a plugin can compare it with another name written the same way, such as a shop's seller. It is a value of its own so
    that `character_name`, which tells characters and stints apart, stays never guessed."""

    name, panel, area, produces = "name_folded_text", "status_bar", "name", ("character_name_folded",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        ink = _text_ink(area, "name")
        if ink is None:
            return {"character_name_folded": Reading.none("covered")}
        texts = _names_folded().texts(ink, start=4, limit=2)
        if len(texts) > 1:
            return {"character_name_folded": Reading.none("ambiguous")}
        return {"character_name_folded": Reading.of(texts[0]) if texts else Reading.none("unreadable")}


class _AtMost(GroupCheck):
    frequent = True

    def __init__(self, value: str, maximum: str) -> None:
        self.values = (value, maximum)

    def agrees(self, values: dict) -> bool:
        return values[self.values[0]] <= values[self.values[1]]


def _needs_agree(one: dict, other: dict) -> bool:
    """Whether two readings' needs say they are of the same level, whatever levels were read with them."""
    return relation({**one, "level": None}, {**other, "level": None}) == SAME


class LevelAndExp(GroupCheck):
    """The rules of design section 7.2. The check against the EXP table waits for the table.

    The group does not need the level. While it is not read, how much EXP each reading's level needs (exp_need.relation)
    tells whether two readings are of the same level, of the next one, or of neither, and the group can be accepted with
    the level as None. When the accepted values and the new reading both have a level, every rule is as it was before."""

    values = ("level", "exp", "exp_percent", "exp_format")
    frequent = True

    def agrees(self, values: dict) -> bool:
        return True

    def is_unusual(self, old: dict, new: dict) -> bool:
        if old["level"] is not None and new["level"] is not None:
            return new["level"] != old["level"] or new["exp"] < old["exp"] or new["exp_percent"] - old["exp_percent"] > 15
        if old["level"] is None and new["level"] is not None:
            return True  # the first level read: it waits to be read again
        if relation(old, new) == SAME:
            return new["exp"] < old["exp"] or new["exp_percent"] - old["exp_percent"] > 15
        return True

    def complete(self, old: dict | None, read: dict) -> dict | None:
        """The level can have a digit that was never seen, or the mouse pointer on it. How much EXP it needs then tells whether it is still the same:
        each level needs more than the one before (10% at levels 41 to 43). Two level-ups while it cannot be read can count as one, until it is read again.
        Below EXACT the need is not exact enough, so the reading waits. While the accepted level is known, so does a reading whose need is neither
        that level's nor the next one's: it is a misread, or the level has to be read. With no accepted level it is judged, without one."""
        if "level" in read or len(read) < len(self.values) - 1 or read["exp_percent"] < EXACT:
            return None
        if old is None:  # nothing accepted yet: the reading starts the group without a level, if its need can be told
            return {**read, "level": None} if need(read) is not None else None
        if old["level"] is not None and (not old["exp"] or not old["exp_percent"]):  # just after a level-up that was read
            return {**read, "level": old["level"]}
        if old["level"] is not None and old["exp_percent"] < EXACT:
            # Soon after it, the accepted need is not exact, so relation cannot tell. The needs are compared as before this
            # item, with the wide allowance of the percentage's last digit; anything else waits, as it did then.
            told = compare_needs(old, read) if read["exp"] else None
            if told == SAME:
                return {**read, "level": old["level"]}
            return {**read, "level": old["level"] + 1} if told == NEXT else None
        told = relation(old, read)  # the level is not read, so the needs decide
        if told == NOT_TOLD:
            return None
        if told == SAME:
            return {**read, "level": old["level"]}
        if old["level"] is not None:
            return {**read, "level": old["level"] + 1} if told == NEXT else None
        return {**read, "level": None}

    def resolve(self, old: dict, held: dict, later: dict) -> str:
        if old["level"] is not None and held["level"] is not None:
            return self._resolve_by_level(old, held, later)
        told = relation(old, held)
        first_level = old["level"] is None and held["level"] is not None
        if told == NOT_TOLD or (told == NEED_FELL and not first_level):
            return "back"  # nothing to wait for: the next reading is judged on its own
        if first_level:
            if later["level"] is None:
                return "undecided"
            if later["level"] != held["level"]:
                return "back"
        if told == SAME:
            if relation(old, later) != SAME:
                return "undecided"
            if held["exp"] < old["exp"]:
                return "confirm" if later["exp"] < old["exp"] else "back"
            return "confirm" if later["exp"] >= held["exp"] else "back"
        # The next level, a change the need cannot explain, or a first level read whose need is below the accepted one's. That
        # accepted value, which has no level, was then wrong: the level read twice, with the needs agreeing and the EXP not
        # falling, replaces it. The needs are compared with the levels left out, since relation compares only the levels when
        # both are read, and a held reading whose EXP was misread would otherwise be confirmed by the true one after it.
        if (relation(held, later) == SAME and _needs_agree(held, later)) and later["exp"] >= held["exp"]:
            return "confirm"
        return "back" if relation(old, later) == SAME else "undecided"

    @staticmethod
    def _resolve_by_level(old: dict, held: dict, later: dict) -> str:
        if held["level"] < old["level"]:
            return "back"  # levels never go down
        if held["level"] > old["level"]:
            if later["level"] == old["level"]:
                return "back"
            return "confirm" if later["level"] == held["level"] and later["exp"] >= held["exp"] else "undecided"
        if later["level"] != old["level"]:
            return "undecided"
        if held["exp"] < old["exp"]:
            return "confirm" if later["exp"] < old["exp"] else "back"
        return "confirm" if later["exp"] >= held["exp"] else "back"

    def identity_signal(self, old: dict, new: dict) -> bool:
        if new["exp"] is None or new["exp_percent"] is None:
            return False
        if old["level"] is not None and new["level"] is not None:
            return new["level"] < old["level"]
        return relation(old, new) == NEED_FELL  # a level that needs less EXP is a lower level

    def continuity(self, old: dict, new: dict) -> bool | None:
        if new["exp"] is None or new["exp_percent"] is None:
            return None
        if old["level"] is not None and new["level"] is not None:
            return new["level"] == old["level"] and new["exp"] >= old["exp"]
        told = relation(old, new)
        return None if told == NOT_TOLD else told == SAME and new["exp"] >= old["exp"]


EXTENSION = Extension("status_bar", panels=[StatusBar()], readers=[Level(), Exp(), Hp(), Mp(), Name(), FoldedName(), Job()],
                      checks=[LevelAndExp(), _AtMost("hp", "hp_max"), _AtMost("mp", "mp_max")],
                      values=[ValueDefinition("character_name", identity=True),
                              ValueDefinition("character_name_folded", announced=False)])  # for plugins; character_name's changes are the events

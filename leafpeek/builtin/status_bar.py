"""The built-in status bar: level, EXP, HP, MP, character name and job, at 1× (design sections 6.3 to 6.6).

It is an extension like any other. Positions are relative to the top-left corner of the "LV." badge.
"""

from __future__ import annotations

import re
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin.exp_need import EXACT, NEED_FELL, NEXT, NOT_TOLD, SAME, may_be_same, need, relation
from leafpeek.frames import pictures
from leafpeek.engine.glyphs import TEMPLATES, Font, columns, overlaid, per_set
from leafpeek.engine.kept import kept
from leafpeek.extend import AreaSpec, Extension, GroupCheck, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser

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


class StatusBar(PanelDefinition):
    name = "status_bar"
    areas = {"level": AreaSpec(33, 0, 34, 13), "job": AreaSpec(67, -6, 128, 11), "name": AreaSpec(67, 8, 128, 11),
             "hp": AreaSpec(224, -7, 90, 12), "mp": AreaSpec(335, -7, 90, 12), "exp": AreaSpec(451, -7, 106, 12)}
    _asks_for_pieces = True  # four small ones, and the badge's own columns when it is in none of them

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        x, y = expected_place(pixels.shape)
        score, left, top = _find(pixels, "lv", x, y, NEAR)
        if score >= MATCH:
            return PanelPlace(left, top)
        if any(_find(pixels, name, x + LABELS[name][0], y + LABELS[name][1], NEAR)[0] >= MATCH for name in ("hp", "mp", "exp")):
            return Reading.none("covered")
        score, left, top = find_above_black_bar(pixels)
        return PanelPlace(left, top) if score >= MATCH else Reading.none("unsupported_display_mode")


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

# In a browser's pictures a cover one or two rows high loses about half of its tint to the rows beside it, so it can look like the bar.
# A name is then read only if the letters' edge and the bar's tint show too. The game draws one colour on every pixel directly above,
# below or beside a letter (the same in all recorded names, on the Mac and on Windows), and the plain bar at the corners.
EDGE = (69, 62, 56)
BESIDE = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
# How far a pixel's brightness may be from the edge's or the bar's, which are 4.8 apart. Chrome's own pictures: up to 1.46; drawn names
# on the bar of Windows, which mixes two colours: 1.72. The nearest cover over an "l" that leaves an "i", without added noise: 2.16.
NEAR_EDGE = 2.0
# How far red less blue may be from the bar's own (-14 to -13). Chrome's own pictures: up to 1.07; drawn names on the bar of Windows: 2.89.
NEAR_TINT = 3


def _off_the_bar(area: np.ndarray, ink: np.ndarray, near: np.ndarray) -> tuple[float, float]:
    """How far a name in a browser's picture is from its edge all around it and the plain bar everywhere else: the largest difference
    in brightness, and in tint. A cover over part of a letter also hides that part's edge, or leaves an edge with no letter.
    Brightness comes through for every pixel; the tint is blended between pixels, so it is compared only away from the letters and
    from the area's left end. `near` is the ink and the pixels around it."""
    behind = np.array(BEHIND["name"], float)[:, None]
    light, plain = brightness(area), np.broadcast_to(brightness(behind), ink.shape)
    # How much darker the picture is as a whole, from the average: the bar can mix colours a step apart, and one step in a single
    # pixel or a row's middle is 1.6% of its brightness.
    darker = light[~near].mean() / plain[~near].mean()
    beside = cv2.dilate(ink.astype(np.uint8), BESIDE).astype(bool)
    edge = np.abs(light - np.where(beside, brightness(np.array(EDGE)), plain) * darker)[~ink]
    away = ~cv2.dilate(ink.astype(np.uint8), np.ones((3, 5), np.uint8)).astype(bool)
    away[:, :2] = False
    tint = np.abs(area[..., 2].astype(float) - area[..., 0] - (behind[..., 2] - behind[..., 0]) * darker)[away]
    return float(edge.max()), float(tint.max(initial=0))


def _text_ink(area: np.ndarray, text: str) -> np.ndarray | None:
    """The ink of a name or job, or None when something covers part of its area. Unlike the numbers, these texts have no closing
    bracket, and some letters differ only in their top or bottom rows, so a cover would not show in the letters. The bar behind them
    has a known colour in each row, except for a faint edge one pixel around the letters. Captures can be a little darker as a whole.
    In a browser's pictures a name's edge must show as well (`_off_the_bar`)."""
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
    uneven = np.abs(area - middle[:, None]).max(axis=2) > STEADY
    if from_browser():
        # A browser may give the first column part of the colour of the dark column beside the bar, though never its brightness. Text
        # starts at column 4, so nothing that covers this column alone hides a letter.
        uneven[:, 0] = np.abs(brightness(area[:, 0]) - brightness(middle)) > STEADY
    if (uneven & ~near).any():
        return None
    if from_browser() and text == "name":
        edge, tint = _off_the_bar(area, ink, near)
        if edge > NEAR_EDGE or tint > NEAR_TINT:
            return None
    return ink


# The job and the name look the same in nearly every picture, and nothing of the game's world shows through them, so their answers are kept
# (`leafpeek.engine.kept`): the three took a sixth of the time of a picture with nothing open.
KEPT = 4


@kept(most=KEPT)
def _job(area: np.ndarray) -> Reading:
    ink = _text_ink(area, "job")
    if ink is None:
        return Reading.none("covered")
    letters = _names()  # a job the font set cannot draw is not among those it can read
    found = [job for job in JOBS if letters.can_draw(job) and np.array_equal(letters.draw(job, ink.shape[1], start=4), ink)]
    return Reading.of(found[0]) if len(found) == 1 else Reading.none("unreadable")


@kept(most=KEPT)
def _name(area: np.ndarray, folded: bool) -> Reading:
    """The character's name; `folded`: with every capital I written as a lowercase l. A capital I and a lowercase l have the same pixels, so a name with
    either is ambiguous when it is not folded."""
    ink = _text_ink(area, "name")
    if ink is None:
        return Reading.none("covered")
    texts = (_names_folded() if folded else _names()).texts(ink, start=4, limit=2)
    if len(texts) > 1:
        return Reading.none("ambiguous")
    return Reading.of(texts[0]) if texts else Reading.none("unreadable")


class Job(Reader):
    name, panel, area, produces = "job_text", "status_bar", "job", ("job",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        return {"job": _job(area)}


class Name(Reader):
    name, panel, area, produces = "name_text", "status_bar", "name", ("character_name",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        return {"character_name": _name(area, False)}


class FoldedName(Reader):
    """The character's name with every capital I written as a lowercase l (`character_name_folded`). `character_name` is not
    read when the name has either letter, since the two have the same pixels; this value is the same whichever letters the name
    has. It tells characters and stints apart (design 7.4), and a plugin can compare it with another name written the same way,
    such as a shop's seller. It is a value of its own so that `character_name` stays never guessed."""

    name, panel, area, produces = "name_folded_text", "status_bar", "name", ("character_name_folded",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        return {"character_name_folded": _name(area, True)}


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
        if old["level"] is not None and not old["exp"]:
            # Known and left so: an EXP of 0 says nothing about the need, so any reading passes. Only a table of needs could tell.
            return {**read, "level": old["level"]}
        if old["level"] is not None and old["exp_percent"] < EXACT:
            # Just after a level-up that was read, the accepted need is known only as a range, so relation does not tell. The
            # reading is of the same level if its own range meets that one; otherwise it waits. It cannot be told as the next
            # level here: from a lower percentage to a higher one, a need that grows means an EXP that grows.
            return {**read, "level": old["level"]} if may_be_same(old, read) else None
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
                      values=[ValueDefinition("character_name_folded", identity=True, announced=False)])  # character_name's changes are the events

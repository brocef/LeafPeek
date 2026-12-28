"""Pictures on both sides of limits for which neither a test nor the odd pictures of tools/answers_messages.py have a case; that tool puts them into its book. A review
found the limits on 2026-12-27, and each pair notices when its limit is moved. All are made here from LeafPeek's own letters, and none holds anything of a recording."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import numpy as np

import test_minimap as tm
from leafpeek.builtin import gain_messages as gm
from leafpeek.builtin import minimap
from leafpeek.tables import items

ROWS, WIDTH = gm.ROWS, gm.WIDTH
ASK: list[Callable[..., Any]] = []  # answers_messages.gain_line, by which some pictures are searched for


def drawn(text, ground=0):
    f = gm.font(); ink = f.draw(text, width=WIDTH, start=WIDTH - f.advance(text))
    px = np.full((ROWS, WIDTH, 3), ground, np.uint8)
    px[gm._shadow(ink)] = 0
    px[ink] = (32, 255, 255)
    return px, ink

def of_line(px, browser=False): return "gain_line", {"pixels": px, "browser": browser, "letters": "crossover"}
def of_map(px, browser): return "minimap", {"pixels": np.ascontiguousarray(px), "browser": browser, "letters": "crossover"}

def three_like_eight(colour):
    """A 3 whose missing pixels of an 8 are as bright as `colour`, and have a shadow, but are no ink."""
    px, ink = drawn("You received EXP (+3)")
    _, eight = drawn("You received EXP (+8)")
    px[eight & ~ink] = colour
    return px

def missing_ink(share_over):
    """A phrase of whose ink as much is not yellow as 0.08 allows, or one pixel more. It is still as bright, so the strength stays 1."""
    text = "You have gained mesos (+7)"
    px, ink = drawn(text)
    layout = next(l for l in gm._layouts() if l.kind == "mesos" and l.digits == 1)
    pts = np.argwhere(layout.ink); most = int(0.08 * len(pts)) + share_over
    px[tuple(pts[:most].T)] = (200, 255, 255)
    return px

def faint_beginning(drop):
    """"Blue Snail Shell" whose first word is only `drop` brighter than what is behind it."""
    px, ink = drawn("Blue Snail Shell x3 earned. (Etc)")
    f = gm.font(); split = WIDTH - f.advance("Snail Shell x3 earned. (Etc)")
    px[:, :split] = np.where(ink[:, :split, None], drop, 0)
    return px

def bar_beside(value):
    """The minimized bar with something grey left of it, in the row that shows where the bar begins."""
    px = np.pad(tm.bar("Dungeon", "Ant Tunnel I"), ((0, 0), (3, 0), (0, 0)))
    x, y = minimap._world().places(px)[0]
    row = px[y + minimap.BAR_BELOW]
    end = x + minimap.BAR_END; left = end
    while left and row[left - 1].min() == row[left - 1].max() and row[left - 1, 0] >= 130: left -= 1
    row[left - 1] = value
    return px

def browser_title(street="Dungeon", name="Ant Tunnel I"):
    px = tm.full(street, name); px[(px == 153).all(-1)] = (204, 187, 153)
    return px

def frame_as_dark_as(colour):
    px = browser_title(); x, y = minimap._world().places(px)[0]
    icon = px[y + 19:y + 56, :x]
    cols = np.flatnonzero((icon.min(axis=2) < 30).sum(axis=0) >= 20)
    part = icon[:, :cols[-1] + 1]; part[part.min(axis=2) < 30] = colour
    return px

def soft_letter(more):
    """A title one of whose letters has just two thirds of its ink for certain, or a pixel less; the rest is as bright as a soft edge."""
    px = browser_title(); x, y = minimap._world().places(px)[0]
    letters = minimap.title_font().letters
    white = (px[y + 37:y + 48] == 255).all(-1); white[:, :48] = False
    first = np.flatnonzero(white.any(axis=0))[0]
    g = letters["A"]; assert (white[:, first:first + g.shape[1]] == g).all(), "the A is elsewhere"
    pts = np.argwhere(g); n = len(pts)
    sure = -(-2 * n // 3) - more
    for r, c in pts[sure:]: px[y + 37 + r, first + c] = 217
    return px

def of_limits():
    yield "DARKER", "a 3 with an 8's other pixels 0.1 above the limit", of_line(three_like_eight((199, 199, 199)))
    yield "DARKER", "a 3 with an 8's other pixels 0.1 below the limit", of_line(three_like_eight((199, 199, 198)))
    yield "MISSING", "as much ink missing as is allowed", of_line(missing_ink(0))
    yield "MISSING", "one pixel more missing", of_line(missing_ink(1))
    yield "FAINT", "a beginning just bright enough to be there", of_line(faint_beginning(39))
    yield "FAINT", "a beginning just too faint", of_line(faint_beginning(38))
    yield "GREY", "grey 129 beside the bar", of_map(bar_beside(129), False)
    yield "GREY", "grey 130 beside the bar", of_map(bar_beside(130), False)
    yield "N_DARK", "an icon's frame of brightness 23.6", of_map(frame_as_dark_as((24, 23, 25)), True)
    yield "N_DARK", "an icon's frame of brightness 24.4", of_map(frame_as_dark_as((24, 24, 26)), True)
    yield "SURE", "a letter with two thirds sure", of_map(soft_letter(0), True)
    yield "SURE", "a letter with a pixel less", of_map(soft_letter(1), True)


def item_line(name, count=3, cat="Etc", ground=0): return drawn(f"{gm._letters(name)} x{count} earned. ({cat})", ground)
def place(px): return minimap._world().places(px)[0]

def frame_rows(rows):
    px = tm.full("Dungeon", "Ant Tunnel I"); x, y = place(px)
    px[y + 19 + rows:y + 56, 8:44] = 100
    return px

def border_moved(by):
    """The title without an icon whose ink is `by` columns further from the border."""
    px = tm.without_icon("Dungeon", "Ant Tunnel I"); x, y = place(px)
    b = minimap._bare_border(px[:, :], 0, x, y); part = px[:, b + 3:b + 4]
    return np.concatenate([px[:, :b + 4], np.repeat(part, by, 1), px[:, b + 4:]], 1) if by > 0 else np.delete(px, range(b + 4, b + 4 - by), 1)

def border_first():
    px = tm.without_icon("Dungeon", "Ant Tunnel I"); x, y = place(px)
    return px[:, minimap._bare_border(px, 0, x, y):]

def bar_beside_colour():
    px = bar_beside(0); x, y = place(px); row = px[y + minimap.BAR_BELOW]
    left = next(c for c in range(x + minimap.BAR_END - 1, 0, -1) if row[c].max() == 0); row[left] = (200, 200, 90)
    return px

def bar_street_later():
    """The bar's street three columns further right than the game puts it, as if a space came first."""
    px = tm.bar("Dungeon", "Ant Tunnel I"); x, y = place(px)
    return np.concatenate([px[:, :4], np.repeat(px[:, 4:5], 3, 1), px[:, 4:]], 1)

def lit_c():
    """A name whose C something bright made an O by three pixels: those have no shadow."""
    f = gm.font()
    for cat in ("Etc", "Use"):
        for n in items.names(cat):
            t = gm._letters(n); wrong = t.replace("C", "O", 1)
            if t.count("C") == 1 and f.can_draw(t) and f.advance(t) < 110 and not items.known(wrong, cat):
                rest = f" x3 earned. ({cat})"; start = WIDTH - f.advance(t + rest)
                true, read = f.draw(t + rest, width=WIDTH, start=start), f.draw(wrong + rest, width=WIDTH, start=start)
                px = np.full((ROWS, WIDTH, 3), 70, np.uint8); px[gm._shadow(true)] = 0; px[read] = (32, 255, 255)
                return px

def edge_of_longer(more):
    """A name that ends one longer one, with just half of the lower right edge of that one's beginning showing, or a pixel less."""
    f = gm.font()
    for cat, name, longer in ((c, n, l) for c in ("Etc", "Use", "Equip") for n, ls in gm._names(c).longer.items() for l in ls if "..." not in n + l):
        rest = f" x3 earned. ({cat})"; long, sh = gm._letters(longer) + rest, gm._letters(name) + rest
        if f.advance(long) > WIDTH - 9: continue
        px, own = drawn(sh); ink = f.draw(long, width=WIDTH, start=WIDTH - f.advance(long)); edge = ink & ~own
        edge[:-1, :-1] &= ~ink[1:, 1:]; edge[-1] = False
        pts = np.argwhere(edge)
        if len(pts) % 2 or not len(pts): continue
        for r, c in pts[:len(pts) // 2 - more]: px[r, c] = 60
        if (ASK[0](px, False, "crossover")[0] is None) == (more == 0): return px

def only_one_longer():
    for cat in ("Etc", "Use"):
        for name, longer in gm._names(cat).longer.items():
            if len(longer) == 1 and "..." not in name + longer[0] and not gm._letters(longer[0]).count("..."): yield cat, name, longer[0]

def half_hidden(less):
    """A browser's line with a name that ends one longer one, of whose beginning just half the ink is bright, or a pixel less."""
    f = gm.font()
    for cat, name, longer in only_one_longer():
        px, _ = item_line(name, 3, cat); count_pen = WIDTH - f.advance(f" x3 earned. ({cat})")
        other, own = gm._drawing(longer), gm._drawing(name)
        start = count_pen - other.advance - gm.PAD + other.first; split = other.advance - own.advance + own.first
        begin = other.ink[:, other.first:split]; n = int(begin.sum())
        if start < 1 or n % 2 or n < 24 or begin.shape[1] < 30: continue
        for wide in range(begin.shape[1] - 10):
            over = int(begin[:, :wide].sum()) - (n // 2 - less)
            if over >= 0: break
        else: continue
        px[:, :start + wide] = 230
        for r, c in np.argwhere(begin[:, :wide])[:over]: px[r, start + c] = 0
        a = ASK[0](px, True, "crossover")
        if (a[0] is None) == (less == 0): return px

def wide_longer(pen):
    """A name that ends a longer one, which is there but faint, whose line would begin at column `pen` of the area."""
    f = gm.font()
    for cat in ("Etc", "Use", "Equip"):
        for name, longer in gm._names(cat).longer.items():
            for l in longer:
                if "..." in l + name: continue
                for count in (3, 11, 100, 111):
                    rest = f" x{count} earned. ({cat})"; long, sh = gm._letters(l) + rest, gm._letters(name) + rest
                    if WIDTH - f.advance(long) != pen: continue
                    px, own = drawn(sh); ink = f.draw(long, width=WIDTH, start=pen); px[ink & ~own] = 60
                    if (ASK[0](px, False, "crossover")[0] is None) == (pen >= 8): return px

def near_digit():
    """A digit read though another one is only three nearer."""
    f = gm.font(); r = np.random.default_rng(1); digits = gm._digits(); wide = f.advance("0")
    for _ in range(200000):
        d = str(r.integers(10)); px, ink = drawn(f"You received EXP (+{d})"); at = WIDTH - f.advance(")") - wide
        cell = digits[d]; pts, off = np.argwhere(cell), np.argwhere(~cell)
        gone, more = pts[r.permutation(len(pts))[:r.integers(0, 4)]], off[r.permutation(len(off))[:r.integers(0, 6)]]
        c = cell.copy(); c[tuple(gone.T)] = False; c[tuple(more.T)] = True
        costs = sorted((2 * int((o & ~c).sum()) + int((c & ~o).sum()), k) for k, o in digits.items())
        if costs[0][1] != d or costs[0][0] > 6 or costs[1][0] - costs[0][0] != 3: continue
        for y, x in gone: px[y, at + x] = (200, 255, 255)
        for y, x in more: px[y, at + x] = (32, 255, 255)
        a = ASK[0](px, False, "crossover")
        if a[0]: return px

def title(browser, line, column, value, from_end=False):
    """The full title with one pixel of its line changed: `column` counts from the first letter's first column, or from the last one's end."""
    px = browser_title() if browser else tm.full("Dungeon", "Ant Tunnel I"); x, y = place(px); top = y + minimap.LINES[line]
    white = np.flatnonzero((px[top:top + 11, 46:x + 30] == 255).all(-1).any(axis=0)) + 46
    px[top + 5, (white[-1] + 1 if from_end else white[0]) + column] = value
    return px

def last_column():
    px = browser_title(); x, y = place(px); px[y + 40, x + minimap.RIGHT - 1] = (216, 186, 153); return px

OFF = (216, 186, 153)  # as bright as the panel, and too far from its colour but for the outer columns
def cases():
    for rows in (20, 19): yield f"an icon with {rows} dark rows", of_map(frame_rows(rows), False)
    for by in (-1, 2, 3): yield f"no icon, the title {by} columns further from the border", of_map(border_moved(by), False)
    yield "no icon, the border in the picture's first column", of_map(border_first(), False)
    yield "a colour of equal blue and green beside the bar", of_map(bar_beside_colour(), False)
    yield "the bar's street 3 columns late", of_map(bar_street_later(), False)
    yield "a street that no map has", of_map(tm.full("Dungeot", "Ant Tunnel I"), False)
    yield "own title, a pixel two columns before", of_map(title(False, 1, -2, 140), False)
    yield "own title, a pixel one column before", of_map(title(False, 1, -1, 140), False)
    yield "own title, a pixel in the shadow's last column", of_map(title(False, 1, 1, 140, True), False)
    yield "own title, a pixel just after the shadow", of_map(title(False, 1, 2, 140, True), False)
    for column in (-6, -5, -4, -2, -1): yield f"a browser's title, a pixel {-column} columns before", of_map(title(True, 1, column, OFF), True)
    yield "a browser's title, sure ink one column before", of_map(title(True, 1, -1, 235), True)
    yield "a browser's title, a pixel in the shadow's last column", of_map(title(True, 1, 1, OFF, True), True)
    yield "a browser's title, a pixel just after the shadow", of_map(title(True, 1, 2, OFF, True), True)
    yield "a browser's title, a pixel in the last column", of_map(last_column(), True)
    yield "a C that light made an O", of_line(lit_c())
    yield "half of a longer name's edge", of_line(edge_of_longer(0))
    yield "a pixel less than half of a longer name's edge", of_line(edge_of_longer(1))
    yield "a browser's line, half of a longer name's beginning", of_line(half_hidden(0), True)
    yield "a browser's line, a pixel less than half", of_line(half_hidden(1), True)
    yield "a longer name that begins at column 8", of_line(wide_longer(8))
    yield "a longer name that begins at column 7", of_line(wide_longer(7))
    yield "a digit only 3 nearer than the next", of_line(near_digit())
    yield "an unknown name with a letter more", ("gain_alike", {"one": {"item": "Orange Potion", "category": "Use"}, "other": {"item": "Orange Potiont", "category": "Use"}, "letters": "crossover"})



def limits(ask: Callable[..., Any]) -> Iterator[tuple[str, str, dict[str, Any]]]:
    """The cases, as answers_messages has them. `ask`: its `gain_line`."""
    ASK[:] = [ask]
    for limit, name, (function, arguments) in of_limits():
        yield f"{limit}: {name}", function, arguments
    for name, (function, arguments) in cases():
        assert function == "gain_alike" or arguments["pixels"] is not None, name
        yield name, function, arguments

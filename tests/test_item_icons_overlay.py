"""Item icons on the overlay: the place each row of a column with items keeps, the icon in it, and what the overlay asks the host for (the
item-icons item, criterion 19 and plan step 9). Measured with the fake measure of the layout's tests; nothing is drawn on a screen."""

from __future__ import annotations

import random

import numpy as np
import pytest

from leafpeek import look
from leafpeek.host import overlay_layout as layout
from leafpeek.host.host import MOST_WANTED
from leafpeek.host.overlay_layout import Cards, Rect, Sizes, card_height, card_shapes, make_card
from leafpeek.host.plugins import Drawing
from leafpeek.host.screen import ASK_AGAIN, Screen
from leafpeek.host.ui_parts import read_part
from leafpeek.overlay import Button, Picture, RoundedBox, Text
from test_overlay_layout import LONG, cell_button, click, deep, measure, table_lines, texts

PIXELS = np.full((30, 26, 4), 200, np.uint8)  # 26 across, 30 down
MEAT, ORE, HAT = 2010000, 4010002, 1002005


def table(*rows, columns=("Item", "Each"), **more):
    return {"type": "table", "columns": list(columns), "rows": [row if isinstance(row, dict) else {"cells": list(row)} for row in rows], **more}


def cell(text, item, **more):
    return {"text": text, "item": item, **more}


ROWS = (cell("Meat", MEAT), "300"), ("Not read", ""), {"cells": [cell("Mithril Ore", ORE), "5,200"], "id": "ore"}, \
    {"cells": [cell("Blue Hat", HAT), "7"], "tone": "bad"}


def lines(part, icon, sizes=None, budget=30):
    """Each line's shapes, laid one below the other from (0, 0)."""
    sizes = sizes or Sizes(1, 1)
    made = make_card("one", "", [read_part(part)], Cards(sizes, measure, 1_000_000, icon), click)
    found, y = [], 0.0
    for line in made.lines:
        found.append((line, y, line.draw(0, y, made.width - 2 * sizes.card_side, budget)[0]))
        y += line.height
    return found


def there(item):
    return PIXELS


def away(item):
    return None


def pictures(shapes):
    return [s for s in deep(shapes) if isinstance(s, Picture)]


@pytest.mark.parametrize("text_size", [0.6, 1, 1.5, 2.5])
@pytest.mark.parametrize("scale", [1, 2])
def test_a_row_is_20_pixels_high_and_nothing_moves_when_its_icon_arrives(scale, text_size):
    """Criterion 19."""
    sizes, part = Sizes(scale, text_size), table(*ROWS)
    before, after = lines(part, away, sizes), lines(part, there, sizes)
    assert [(line.height, line.width, y) for line, y, _ in before] == [(line.height, line.width, y) for line, y, _ in after]
    place = 20 * text_size * scale
    assert [line.height for line, _, _ in after[1:]] == [place, place, max(place, 20 * scale), place]  # the third can be clicked
    names = []
    for (_, _, without), (_, _, with_icon) in zip(before, after):
        assert not pictures(without)
        assert [s for s in deep(without) if not isinstance(s, Button)] == [s for s in deep(with_icon) if not isinstance(s, (Button, Picture))]
        names.append([s for s in deep(with_icon) if isinstance(s, Text)][0].x)
    assert names[0] == 0 and len(set(names[1:])) == 1 and names[1] == pytest.approx(place + 6 * text_size * scale)  # the title stays at the left


def test_an_icon_fills_the_middle_of_its_place_before_the_mark_and_the_name():
    found = lines(table(*ROWS), there)
    (_, y, shapes) = found[4]  # the toned row
    icon, mark, name = [s for s in shapes if isinstance(s, (Picture, Text))][:3]
    assert mark.text == look.tone("bad").mark and name.text == "Blue Hat"
    assert (icon.width, icon.height) == (17, 20)  # 26 by 30 made to fit in 20 by 20
    assert (icon.x, icon.y) == (2, y) and icon.x + icon.width <= 20 < mark.x < name.x
    assert not pictures(found[2][2]) and pictures(found[3][2])  # "Not read" keeps an empty place; a row that can be clicked draws its own
    assert isinstance(found[3][2][0], Button)


def test_an_icon_smaller_than_its_place_keeps_its_size_and_stands_in_the_middle():
    small = np.full((10, 13, 4), 200, np.uint8)
    _, y, shapes = lines(table((cell("Meat", MEAT), "1")), lambda item: small)[1]
    icon, = pictures(shapes)
    assert (icon.x, icon.y - y, icon.width, icon.height) == (4, 5, 13, 10)  # on whole pixels


@pytest.mark.parametrize("text_size", [1, 1.5])
def test_a_table_without_items_and_every_table_with_icons_off_are_drawn_as_before(text_size):
    sizes = Sizes(1, text_size)
    plain = table(("Meat", "300"), ("Not read", ""), {"cells": ["Mithril Ore", "5,200"], "id": "ore"}, {"cells": ["Blue Hat", "7"], "tone": "bad"})

    def of(part, icon):
        return [(line.height, line.width, line.units, [replaced(s) for s in deep(shapes)]) for line, _, shapes in lines(part, icon, sizes)]

    def replaced(shape):  # a button's action is a new function each time
        return (shape.x, shape.y, shape.width, shape.height, shape.text, shape.drawn) if isinstance(shape, Button) else shape

    today = of(plain, None)
    assert of(table(*ROWS), None) == today and of(plain, there) == today and of(plain, away) == today
    assert [row[0] for row in today[1:]] == [16 * text_size, 16 * text_size, max(16 * text_size, 20), 16 * text_size]


def test_every_table_with_icons_stays_in_its_card():
    """As the layout's own test, with items: every place, text and button is inside the card and ends before the next one starts."""
    pick = random.Random(7)
    values = ["", "5", cell("Steel Ore", ORE), cell(LONG, ORE), cell("own", ORE, tone="good"), cell("sold out", ORE, chip=True),
              {**cell_button("Reset"), "item": ORE}, {"price": 1300}]
    dropped = 0
    for number in range(400):
        sizes = Sizes(pick.choice((1, 2)), pick.choice((0.6, 1, 1.5, 2.5)))
        count = pick.choice((1, 2, 3, 4, 6, 9, 12))
        part = table(*({"cells": [pick.choice(values) for _ in range(count)], "tone": pick.choice(("neutral", *look.TONES)),
                        **pick.choice(({}, {"id": "r"}))} for _ in range(3)), columns=[pick.choice(("", "Item", LONG)) for _ in range(count)])
        room = make_card("one", "", [read_part(part)], Cards(sizes, measure, 1_000_000, there), click).width - 2 * sizes.card_side
        found = lines(part, there, sizes)
        for _, _, shapes in found:
            if len(shapes) == 1 and isinstance(shapes[0], Button) and shapes[0].action() == "r":
                shapes = shapes[0].drawn
            ends = 0.0
            for s in shapes:
                wide = measure(s.text, s.size, face=s.face, weight=s.weight) if isinstance(s, Text) and s.text else getattr(s, "width", 0)
                assert ends - 1e-6 <= s.x and s.x + wide <= room + 1e-6, (number, s, ends, room)
                ends = ends if isinstance(s, RoundedBox) else s.x + wide
        named = any(isinstance(c, dict) and "item" in c for row in part["rows"] for c in row["cells"])
        if named and not any(pictures(shapes) for _, _, shapes in found):
            dropped += 1  # so many columns that names show alone
            assert count >= 6
    assert dropped


def test_a_table_with_too_many_columns_for_the_places_is_drawn_without_and_asks_for_nothing():
    asked = []
    part = table([cell("words", ORE)] * 12, columns=[""] * 12)
    assert not pictures(lines(part, lambda item: asked.append(item) or PIXELS)[0][2]) and asked == []
    assert [texts(shapes) for _, _, shapes in lines(part, there)] == [texts(shapes) for _, _, shapes in lines(part, None)]


def test_a_place_is_kept_for_a_row_that_is_not_shown():
    """Rows change places from one drawing to the next: names would jump if only those shown counted."""
    part = table(*[(f"row {i}", "1") for i in range(9)], (cell("Meat", MEAT), "1"))
    asked = []
    found = lines(part, lambda item: asked.append(item) or PIXELS)
    assert found[1][0].height == 20 and asked == []


def test_a_faint_card_s_icons_are_faint():
    icon = Picture(0, 0, 20, 20, PIXELS)
    held = Button(0, 0, 40, 20, "", lambda: None, drawn=(icon,))
    faint, button = layout.dimmed([icon, held])
    assert faint.opacity == button.drawn[0].opacity == look.DIMMED


# What the overlay asks for


class Shown(Screen):
    """The overlay's screen over a view the test changes, remembering what it sent, on a clock the test moves."""

    def __init__(self, panel, icons, pixels=lambda item: PIXELS, **more):
        self.sent, self.time = [], 0.0
        super().__init__(self.sent.append, clock=lambda: self.time, pixels=pixels, **more)
        self.measure = measure
        self.view = {"picture": [1366, 768], "scale": 1, "status_bar": None, "settings": {}, "icons": icons,
                     "plugins": [{"name": "items", "title": "Items", "on": True, "problem": "",
                                  **Drawing.of({"shapes": [], "panel": panel}).to_json()}]}

    def draw(self, **changed):
        self.view.update(changed)
        return self.shapes(self.view)

    def asked(self):
        found, self.sent[:] = [m["ids"] for m in self.sent if m["type"] == "icons"], []
        return found


def test_the_overlay_asks_once_for_what_it_draws_and_draws_it_when_it_is_ready():
    fetched = []
    screen = Shown([table(*ROWS)], {}, lambda item: fetched.append(item) or PIXELS)
    assert not pictures(screen.draw()) and screen.asked() == [[MEAT, ORE, HAT]]
    assert not pictures(screen.draw()) and screen.asked() == [] and fetched == []
    found = pictures(screen.draw(icons={str(ORE): "0000aaaa"}))
    assert len(found) == 1 and found[0].pixels is PIXELS and screen.asked() == []
    screen.draw()
    assert fetched == [ORE]  # kept: not fetched again at each drawing
    screen.draw(icons={str(ORE): "0000bbbb"})
    assert fetched == [ORE, ORE]  # a changed icon


def test_a_missing_icon_is_asked_for_again_after_a_minute_and_at_once_when_icons_are_turned_on_again():
    screen = Shown([table(*ROWS)], {str(MEAT): "0000aaaa"})
    screen.draw()
    assert screen.asked() == [[ORE, HAT]]
    screen.time = ASK_AGAIN - 0.1
    screen.draw()
    assert screen.asked() == []
    screen.time = ASK_AGAIN
    screen.draw()
    assert screen.asked() == [[ORE, HAT]]
    screen.draw(icons=None)
    assert screen.asked() == []
    screen.draw(icons={})
    assert screen.asked() == [[MEAT, ORE, HAT]]


def test_what_a_card_does_not_show_is_not_asked_for():
    """Rows past the eighth, lines behind "more", a folded section, a row's detail, and a folded, hidden or not shown card."""
    many = table(*[(cell(f"item {i}", 2000000 + i), "1") for i in range(12)])
    lines_before = [{"colour": "#ffffff", "parts": [{"text": f"line {i}"}]} for i in range(13)]
    screen = Shown([many], {})
    screen.draw()
    assert screen.asked() == [[2000000 + i for i in range(8)]]
    behind = Shown([*lines_before, table((cell("Meat", MEAT), "1"), (cell("Ore", ORE), "1"), columns=("", ""))], {})
    behind.draw()
    assert behind.asked() == [[MEAT]]  # the fourteenth line, the last before "more"
    next(s for s in behind.draw() if isinstance(s, Button) and "more" in s.text).press()
    behind.draw()
    assert behind.asked() == [[ORE]]
    inside = [{"type": "section", "title": "Folded", "folded": True, "parts": [table((cell("Meat", MEAT), "1"))]},
              table({"cells": ["more", ""], "id": "r", "detail": [table((cell("Ore", ORE), "1"))]})]
    screen = Shown(inside, {})
    screen.draw()
    assert screen.asked() == []
    for hide in (lambda s: s.fold("items"), lambda s: setattr(s, "hidden", True), lambda s: s._own.shown.update({s.view["plugins"][0]["name"]: False})):
        screen = Shown([table(*ROWS)], {})
        hide(screen)
        screen.draw()
        assert screen.asked() == []


def test_off_an_older_host_and_an_overlay_without_pixels_show_names_alone_and_ask_for_nothing():
    def look_of(screen):
        return [s if not isinstance(s, Button) else (s.x, s.y, s.width, s.height, s.text, s.drawn) for s in screen.draw()]

    plain = look_of(Shown([table(("Meat", "300"), ("Not read", ""), {"cells": ["Mithril Ore", "5,200"], "id": "ore"},
                                 {"cells": ["Blue Hat", "7"], "tone": "bad"})], None))
    older = Shown([table(*ROWS)], None)
    del older.view["icons"]
    elsewhere = Shown([table(*ROWS)], {str(MEAT): "0000aaaa"}, pixels=None)  # `leafpeek overlay`: the icons are on the host's computer
    for screen in (Shown([table(*ROWS)], None), Shown([table(*ROWS)], ["not", "a", "map"]), older, elsewhere):
        assert look_of(screen) == plain and screen.asked() == []


def test_an_icon_turned_off_between_the_view_and_the_drawing_leaves_its_place_empty():
    screen = Shown([table(*ROWS)], {str(MEAT): "0000aaaa", str(ORE): "1", str(HAT): "2"}, lambda item: None)
    assert not pictures(screen.draw()) and screen.asked() == []


def test_more_items_than_one_message_may_hold_go_in_several():
    shown = [table(*[(cell("x", 2000000 + 8 * t + i), "1") for i in range(8)]) for t in range(70)]
    drawing = [read_part(part) for part in shown]
    screen = Shown([], {})
    screen._versions = {}
    cards = Cards(Sizes(1, 1), measure, 0, screen._icon)
    made = make_card("one", "", drawing, cards, click)
    card_shapes(made, Sizes(1, 1), measure, Rect(0, 0, made.width, card_height(made, Sizes(1, 1), 9999, False)), 9999, False, False, 30,
                print, print, None)
    screen._ask(0.0)
    assert [len(ids) for ids in screen.asked()] == [MOST_WANTED, 560 - MOST_WANTED]


def test_leafpeek_run_gives_the_overlay_its_icons(tmp_path):
    from leafpeek.engine.inputs import PushInput
    from leafpeek.frames.clips import Clips
    from leafpeek.tools import run

    host, _, screen = run.build(Clips(PushInput()), False, tmp_path / "leafpeek", tmp_path / "data")
    try:
        assert screen._pixels == host._icons.pixels
    finally:
        host._icons.close()

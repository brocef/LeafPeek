"""The Windows overlay's pictures, drawn by the pure module (part 3, acceptance criterion 2). Runs on any computer: text comes from
fakes, each letter a cell 8 pixels wide and `size` tall, fully covered except a 1-pixel edge."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.overlay import Box, Button, Dialog, Line, Text
from leafpeek.platform.win import drawing

SIZE = (400, 300)


def measure(text, font, size):
    return 8 * len(text), size


def coverage(text, font, size):
    cell = np.zeros((size, 8), np.uint8)
    cell[1:-1, 1:-1] = 255
    return np.tile(cell, (1, len(text))) if text else np.zeros((size, 0), np.uint8)


def picture(*shapes, scale=1.0):
    return drawing.picture(shapes, SIZE, scale, measure, coverage)


def controls(*shapes, scale=1.0, floor=0):
    return drawing.controls(shapes, SIZE, scale, measure, coverage, floor)


def bgra(colour, alpha=1.0):
    """A colour as the bitmap holds it: blue, green, red premultiplied by alpha, then alpha."""
    red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(round(v * alpha) for v in (blue, green, red, 255))


def over(top, alpha, under):
    """`top` at `alpha` laid over the premultiplied pixel `under`, rounded as the module rounds."""
    return tuple(a + round(b * (1 - alpha)) for a, b in zip(bgra(top, alpha), under))


def nothing(pixel):
    return tuple(pixel) == (0, 0, 0, 0)


def premultiplied(pixels):
    return (pixels[..., :3] <= pixels[..., 3:]).all()


def test_a_box_is_a_one_pixel_outline_in_its_colour_and_nothing_else():
    pixels = picture(Box(10, 10, 20, 10, "#ff0000"))
    red = bgra("#ff0000")
    for x, y in ((10, 10), (30, 10), (10, 20), (30, 20), (20, 10), (20, 20), (10, 15), (30, 15)):
        assert tuple(pixels[y, x]) == red, (x, y)
    assert nothing(pixels[15, 20]) and nothing(pixels[10, 31]) and nothing(pixels[9, 10])
    assert (pixels[..., 3] > 0).sum() == 2 * 21 + 2 * 9  # the outline, and nothing outside it


def test_a_box_follows_the_scale():
    pixels = picture(Box(10, 10, 20, 10, "#ff0000"), scale=2.0)
    assert tuple(pixels[20, 20]) == bgra("#ff0000") and tuple(pixels[40, 60]) == bgra("#ff0000") and nothing(pixels[10, 10])


def test_a_line_covers_its_ends_and_one_pixel_a_step_between_them():
    pixels = picture(Line(5, 5, 50, 20, "#00ff00"))
    assert tuple(pixels[5, 5]) == bgra("#00ff00") and tuple(pixels[20, 50]) == bgra("#00ff00")
    assert (pixels[..., 3] > 0).sum() == 46  # one pixel for each column from 5 to 50
    upright = picture(Line(7, 30, 7, 10))
    assert (upright[10:31, 7, 3] == 255).all() and (upright[..., 3] > 0).sum() == 21


def test_a_text_has_its_dark_see_through_backing_under_its_letters_at_its_top_left():
    pixels = picture(Text(10, 20, "ab", "#ffff00", 12))
    assert tuple(pixels[25, 13]) == bgra("#ffff00")  # coverage 255: the text's colour, solid
    assert tuple(pixels[20, 10]) == bgra("#000000", 0.65)  # coverage 0, the cell's edge: the backing alone
    assert tuple(pixels[31, 25]) == bgra("#000000", 0.65)  # the backing's bottom-right pixel
    assert nothing(pixels[32, 25]) and nothing(pixels[25, 26]) and nothing(pixels[19, 10]) and nothing(pixels[25, 9])


def test_a_text_with_a_background_has_it_solid():
    pixels = picture(Text(10, 20, "ab", "#ffffff", 12, background="#0000ff"))
    assert tuple(pixels[20, 10]) == bgra("#0000ff") and tuple(pixels[25, 13]) == bgra("#ffffff")


def test_a_text_on_the_right_has_its_top_right_corner_there():
    pixels = picture(Text(100, 20, "ab", "#ffffff", 12, right=True))
    assert not nothing(pixels[20, 84]) and not nothing(pixels[20, 99])
    assert nothing(pixels[20, 83]) and nothing(pixels[20, 100])


def test_the_drawing_window_draws_no_button_or_dialog_and_the_controls_window_no_free_box_line_or_text():
    free = (Box(5, 5, 10, 10), Line(0, 50, 30, 50), Text(5, 80, "x"))
    held = (Button(200, 10, 50, 20, "go", lambda: None), Dialog(200, 100, 100, 100))
    assert (picture(*held)[..., 3] == 0).all()
    assert (controls(*free)[..., 3] == 0).all()
    assert (picture(*free, *held)[..., 3] > 0).any() and (controls(*free, *held)[..., 3] > 0).any()


def test_a_button_is_dark_with_a_light_border_and_its_text_in_the_middle():
    pixels = controls(Button(100, 100, 200, 20, "ab", lambda: None))
    assert tuple(pixels[101, 101]) == bgra("#202830", 0.85)  # inside, away from the text
    assert tuple(pixels[100, 150]) == bgra("#a0b0c0") and tuple(pixels[119, 299]) == bgra("#a0b0c0")  # the border, inside its edges
    assert nothing(pixels[120, 150]) and nothing(pixels[110, 300])
    white = [x for x in range(100, 300) if tuple(pixels[110, x]) == bgra("#ffffff")]
    assert white and min(white) >= 190 and max(white) <= 209  # 16 pixels of letters, around the middle (200)


def test_a_button_with_a_detail_has_its_text_at_the_left_and_the_detail_at_the_right():
    pixels = controls(Button(100, 100, 200, 20, "ab", lambda: None, detail="cd"))
    white = [x for x in range(100, 300) if tuple(pixels[110, x]) == bgra("#ffffff")]
    assert white and min(white) >= 104 and max(white) < 296  # 4 pixels in from each edge
    assert any(x < 120 for x in white) and any(x > 280 for x in white)
    assert not any(190 <= x <= 210 for x in white)  # nothing in the middle


def test_a_button_s_text_is_cut_to_the_button():
    pixels = controls(Button(100, 100, 20, 20, "a long text", lambda: None))
    assert nothing(pixels[110, 99]) and nothing(pixels[110, 120])


def test_of_two_overlapping_buttons_the_first_lies_on_top_as_on_the_mac():
    pixels = controls(Button(100, 100, 50, 20, "", lambda: None), Button(110, 100, 50, 20, "", lambda: None))
    assert drawing.TOP_FIRST
    assert tuple(pixels[110, 149]) == bgra("#a0b0c0")  # the first's right border, over the second's background
    assert tuple(pixels[110, 110]) == over("#202830", 0.85, bgra("#a0b0c0"))  # the second's left border, under the first's background
    assert tuple(pixels[110, 159]) == bgra("#a0b0c0")  # where only the second lies


def test_a_dialog_lies_above_a_button_under_it_with_its_contents_where_they_are_and_cut_to_it():
    dialog = Dialog(100, 100, 200, 100, (Text(105, 140, "ab", "#ffffff", 12, background="#ff0000"), Box(280, 180, 50, 50, "#00ff00"),
                                         Button(120, 170, 60, 20, "", lambda: None)))
    pixels = controls(Button(90, 110, 50, 20, "", lambda: None), dialog)
    assert tuple(pixels[150, 150]) == bgra("#202830", 0.92)  # its background
    assert tuple(pixels[100, 200]) == bgra("#a0b0c0") and tuple(pixels[199, 299]) == bgra("#a0b0c0")  # its border
    assert tuple(pixels[115, 120]) == over("#202830", 0.92, bgra("#202830", 0.85))  # over the button beneath it
    assert tuple(pixels[115, 95]) == bgra("#202830", 0.85)  # the part of that button outside the dialog
    assert tuple(pixels[140, 105]) == bgra("#ff0000")  # its text, at the text's own place in the game's picture
    assert tuple(pixels[180, 280]) == bgra("#00ff00") and nothing(pixels[180, 300]) and nothing(pixels[229, 280])  # cut to it
    assert tuple(pixels[170, 150]) == bgra("#a0b0c0") and tuple(pixels[175, 150]) == over("#202830", 0.85, bgra("#202830", 0.92))  # its button, on top


@pytest.mark.parametrize("floor", [0, 1])
def test_every_pixel_is_premultiplied(floor):
    shapes = (Text(10, 10, "abc", "#80ff40", 14), Box(5, 5, 100, 30, "#123456"), Line(0, 0, 399, 299, "#fedcba"),
              Text(20, 15, "zz", "#ffffff", 12, background="#336699"), Button(50, 50, 100, 30, "ok", lambda: None, detail="1"),
              Dialog(150, 100, 200, 150, (Text(160, 110, "in", "#ff8800"), Button(160, 200, 80, 20, "b", lambda: None))))
    assert premultiplied(picture(*shapes)) and premultiplied(controls(*shapes, floor=floor))


def test_with_the_drag_floor_every_pixel_has_at_least_its_alpha_and_the_shapes_are_unchanged():
    shapes = (Button(50, 50, 100, 30, "ok", lambda: None), Dialog(150, 100, 200, 150, (Text(160, 110, "in"),)))
    without, floored = controls(*shapes), controls(*shapes, floor=1)
    assert (floored[..., 3] >= 1).all()
    drawn = without[..., 3] > 0
    assert (floored[drawn] == without[drawn]).all() and (floored[~drawn] == (0, 0, 0, 1)).all()
    assert (controls(floor=3)[..., 3] == 3).all()


# Drawing only what changed (lp-mac's decision after step 7)


def same(a, b):
    return a == b


def old_outline(target, left, top, width, height, colour, clip):
    """The outline as it was drawn before: one mask the size of the whole rectangle."""
    mask = np.zeros((height, width), np.float32)
    mask[0, :] = mask[-1, :] = mask[:, 0] = mask[:, -1] = 1.0
    drawing._blend(target, left, top, mask, colour, 1.0, clip)


@pytest.mark.parametrize("width, height", [(1, 1), (1, 2), (1, 5), (2, 1), (2, 2), (3, 3), (7, 4), (40, 30)])
def test_an_outline_in_four_strips_is_the_outline_drawn_as_one_mask(width, height):
    under = np.full((50, 60, 4), (10, 20, 30, 128), np.uint8)
    for clip in [(0, 0, 60, 50), (3, 2, 20, 9), (12, 11, 60, 50)]:
        strips, mask = under.copy(), under.copy()
        drawing._outline(strips, 10, 10, width, height, "#a0b0c0", clip)
        old_outline(mask, 10, 10, width, height, "#a0b0c0", clip)
        assert np.array_equal(strips, mask), clip


def test_the_area_drawn_again_is_exactly_the_union_of_the_old_and_new_shapes_that_differ():
    box, line, text = Box(10, 10, 30, 20), Line(100, 100, 140, 90), Text(200, 50, "abc", size=12)
    moved = Text(220, 60, "abcd", size=12)
    assert drawing.changed([box, line, text], [box, line, text], 1.0, measure, same) is None
    # one text changed: its old rectangle (200..224 x 50..62) and its new one (220..252 x 60..72)
    assert drawing.changed([box, line, text], [box, line, moved], 1.0, measure, same) == (200, 50, 252, 72)
    # a shape added at the end, and one taken away: only that shape
    assert drawing.changed([box], [box, line], 1.0, measure, same) == (100, 90, 141, 101)
    assert drawing.changed([box, line], [box], 1.0, measure, same) == (100, 90, 141, 101)
    # two shapes changing places: both, old and new places, since what lies on top may change
    assert drawing.changed([box, line], [line, box], 1.0, measure, same) == (10, 10, 141, 101)
    # a box's outline reaches one pixel past its far corner; at scale 2 everything doubles
    assert drawing.changed([], [box], 1.0, measure, same) == (10, 10, 41, 31)
    assert drawing.changed([], [box], 2.0, measure, same) == (20, 20, 81, 61)
    # buttons and the dialog: their rectangles (contents are cut to them)
    button, dialog = Button(5, 5, 50, 20, "b", lambda: None), Dialog(100, 100, 200, 150, (Text(120, 120, "in"),))
    assert drawing.changed([button], [button, dialog], 1.0, measure, same) == (100, 100, 300, 250)
    assert drawing.bounds(Text(300, 40, "xy", size=10, right=True), 1.0, measure) == (284, 40, 300, 50)


def test_an_old_shape_s_area_is_the_rectangle_it_was_painted_in_never_measured_again():
    text, box = Text(200, 50, "abc", size=12), Box(10, 10, 30, 20)
    kept = drawing.rects([text, box], 1.0, measure)
    assert kept == [(200, 50, 224, 62), (10, 10, 41, 31)]

    def wider(words, font, size):  # the same text now measures wider, as a font that changed meanwhile could
        return 20 * len(words), size

    # the text is taken away: its old area is the kept one, not a new measure (200..260)
    assert drawing.compare([text, box], kept, [box], 1.0, wider, same)[0] == (10, 10, 224, 62)
    # unchanged shapes keep their rectangles and are not measured; a changed one gets its new rectangle
    calls = []

    def counted(words, font, size):
        calls.append(words)
        return measure(words, font, size)

    area, now = drawing.compare([text, box], kept, [text, Box(10, 10, 31, 20)], 1.0, counted, same)
    assert calls == [] and now == [(200, 50, 224, 62), (10, 10, 42, 31)] and area == (10, 10, 42, 31)


def _drawings(rng):
    """A random list of drawings of both windows' shapes: each drawing changes, adds, takes away or moves a few shapes."""
    def shape(kind):
        x, y = int(rng.integers(-20, 380)), int(rng.integers(-20, 280))
        if kind == 0:
            return Box(x, y, int(rng.integers(0, 120)), int(rng.integers(0, 90)), "#33cc66")
        if kind == 1:
            return Line(x, y, x + int(rng.integers(-60, 60)), y + int(rng.integers(-60, 60)), "#ff8800")
        if kind == 2:
            return Text(x, y, "t" * int(rng.integers(0, 9)), size=int(rng.integers(8, 20)),
                        background="#102030" if rng.random() < 0.3 else None, right=bool(rng.random() < 0.3))
        return Button(x, y, int(rng.integers(10, 90)), int(rng.integers(10, 30)), "b" * int(rng.integers(0, 6)), lambda: None,
                      detail="d" if rng.random() < 0.3 else "")

    def dialog():
        x, y = int(rng.integers(0, 200)), int(rng.integers(0, 150))
        return Dialog(x, y, int(rng.integers(40, 220)), int(rng.integers(40, 160)),
                      tuple(shape(int(rng.integers(0, 4))) for _ in range(int(rng.integers(0, 6)))))

    shapes = [shape(int(rng.integers(0, 4))) for _ in range(12)]
    found = []
    for _ in range(25):
        shapes = list(shapes)
        for _ in range(int(rng.integers(0, 4))):
            what = rng.random()
            if what < 0.5 and shapes:
                shapes[int(rng.integers(0, len(shapes)))] = shape(int(rng.integers(0, 4)))
            elif what < 0.7:
                shapes.insert(int(rng.integers(0, len(shapes) + 1)), shape(int(rng.integers(0, 4))))
            elif what < 0.85 and shapes:
                shapes.pop(int(rng.integers(0, len(shapes))))
            elif len(shapes) > 1:
                i, j = (int(v) for v in rng.choice(len(shapes), 2, replace=False))
                shapes[i], shapes[j] = shapes[j], shapes[i]
        with_dialog = [s for s in shapes if not isinstance(s, Dialog)]
        if rng.random() < 0.5:
            with_dialog.insert(int(rng.integers(0, len(with_dialog) + 1)), dialog())
        found.append(with_dialog)
    return found


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_a_picture_drawn_again_only_where_it_changed_equals_one_drawn_whole(seed, scale):
    rng = np.random.default_rng(seed)
    kept_picture, kept_controls, last = None, None, None
    for shapes in _drawings(rng):
        plain = [s for s in shapes if isinstance(s, (Box, Line, Text))]
        controls_shapes = [s for s in shapes if isinstance(s, (Button, Dialog))]
        floor = 1 if rng.random() < 0.2 else 0
        whole_picture = drawing.picture(plain, SIZE, scale, measure, coverage)
        whole_controls = drawing.controls(controls_shapes, SIZE, scale, measure, coverage, floor)
        if last is None:
            kept_picture, kept_controls = whole_picture.copy(), whole_controls.copy()
        else:
            area = drawing.changed(last[0], plain, scale, measure, same)
            if area is not None:
                drawing.picture(plain, SIZE, scale, measure, coverage, into=kept_picture, area=area)
            area = drawing.changed(last[1], controls_shapes, scale, measure, same) if floor == last[2] else (0, 0, *SIZE)
            if area is not None:
                drawing.controls(controls_shapes, SIZE, scale, measure, coverage, floor, into=kept_controls, area=area)
        assert np.array_equal(kept_picture, whole_picture)
        assert np.array_equal(kept_controls, whole_controls)
        last = (plain, controls_shapes, floor)


def test_drawing_again_inside_an_area_leaves_every_pixel_outside_it_as_it_was():
    kept = np.full((SIZE[1], SIZE[0], 4), 7, np.uint8)
    drawing.picture([Box(0, 0, 399, 299)], SIZE, 1.0, measure, coverage, into=kept, area=(50, 40, 120, 90))
    outside = np.ones(kept.shape[:2], bool)
    outside[40:90, 50:120] = False
    assert (kept[outside] == 7).all() and (kept[40:90, 50:120] == 0).all()  # the box's outline lies outside the area

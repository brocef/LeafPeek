"""The Windows overlay's pictures, drawn by the pure module (part 3, acceptance criterion 2). Runs on any computer: text comes from
fakes, each letter a cell 8 pixels wide and `size` tall, fully covered except a 1-pixel edge."""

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
    """	op at lpha laid over the premultiplied pixel under, rounded as the module rounds."""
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

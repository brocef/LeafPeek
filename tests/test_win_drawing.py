"""The Windows overlay's pictures, drawn by the pure module (part 3, acceptance criterion 2). Runs on any computer: text comes from
fakes, each letter a cell 8 pixels wide and `size` tall, fully covered except a 1-pixel edge."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek import look
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, Text
from leafpeek.platform.win import drawing

SIZE = (400, 300)


def measure(text, font, size):
    return 8 * len(text), size


def coverage(text, font, size):
    cell = np.zeros((size, 8), np.uint8)
    cell[1:-1, 1:-1] = 255
    return np.pad(np.tile(cell, (1, len(text))), ((0, 0), (drawing.overhang(size),) * 2)) if text else np.zeros((size, 0), np.uint8)


def test_ink_past_the_measured_width_is_drawn_and_the_backing_and_the_place_stay():
    def spilling(text, font, size):
        found = coverage(text, font, size)
        found[:, 0], found[:, -1] = 255, 255  # the farthest columns there may be
        return found

    for right in (False, True):
        shape = Text(30 if not right else 46, 20, "ab", size=12, colour="#ffffff", right=right)
        found = drawing.picture([shape], SIZE, 1.0, measure, spilling)
        margin = drawing.overhang(12)
        columns = np.flatnonzero(found[20:32, :, 3].any(axis=0))
        assert (columns[0], columns[-1]) == (30 - margin, 46 + margin - 1)
        assert tuple(found[25, 30 - margin]) == tuple(found[25, 46 + margin - 1]) == bgra("#ffffff")
        assert np.array_equal(found[20:32, 30:46], picture(shape)[20:32, 30:46])
        # taken away again, nothing of it is left
        dirty = drawing.changed([shape], [], 1.0, measure, same)
        drawing.picture([], SIZE, 1.0, measure, spilling, into=found, area=dirty)
        assert not found.any()


def test_ink_past_a_button_s_edge_is_cut_to_the_button():
    def full(text, font, size):
        return np.full_like(coverage(text, font, size), 255)

    found = drawing.controls([Button(20, 20, 16, 14, "ab", lambda: None)], SIZE, 1.0, measure, full)
    columns = np.flatnonzero(found[..., 3].any(axis=0))
    assert (columns[0], columns[-1]) == (20, 35)


def picture(*shapes, scale=1.0):
    return drawing.picture(shapes, SIZE, scale, measure, coverage)


def controls(*shapes, scale=1.0, floor=0):
    return drawing.controls(shapes, SIZE, scale, measure, coverage, floor)


# The canvas's own colours, from the shared look (the new overlay layout's criterion 12): a backing and a framed dialog on glass, a
# button on Understory with a Bark border.
GLASS = (look.colour("glass").hex, look.colour("glass").opacity)
UNDERSTORY = (look.colour("understory").hex, look.colour("understory").opacity)
BARK = look.colour("bark").hex
VELLUM = look.colour("vellum").hex  # a button's text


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
    assert tuple(pixels[20, 10]) == bgra(*GLASS)  # coverage 0, the cell's edge: the backing alone
    assert tuple(pixels[31, 25]) == bgra(*GLASS)  # the backing's bottom-right pixel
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


def test_a_button_is_on_understory_with_a_bark_border_and_its_text_in_the_middle():
    pixels = controls(Button(100, 100, 200, 20, "ab", lambda: None))
    assert tuple(pixels[101, 101]) == bgra(*UNDERSTORY)  # inside, away from the text
    assert tuple(pixels[100, 150]) == bgra(BARK) and tuple(pixels[119, 299]) == bgra(BARK)  # the border, inside its edges
    assert nothing(pixels[120, 150]) and nothing(pixels[110, 300])
    white = [x for x in range(100, 300) if tuple(pixels[110, x]) == bgra(VELLUM)]
    assert white and min(white) >= 190 and max(white) <= 209  # 16 pixels of letters, around the middle (200)


def test_a_button_with_a_detail_has_its_text_at_the_left_and_the_detail_at_the_right():
    pixels = controls(Button(100, 100, 200, 20, "ab", lambda: None, detail="cd"))
    white = [x for x in range(100, 300) if tuple(pixels[110, x]) == bgra(VELLUM)]
    assert white and min(white) >= 104 and max(white) < 296  # 4 pixels in from each edge
    assert any(x < 120 for x in white) and any(x > 280 for x in white)
    assert not any(190 <= x <= 210 for x in white)  # nothing in the middle


def test_a_button_s_text_is_cut_to_the_button():
    pixels = controls(Button(100, 100, 20, 20, "a long text", lambda: None))
    assert nothing(pixels[110, 99]) and nothing(pixels[110, 120])


def test_of_two_overlapping_buttons_the_first_lies_on_top_as_on_the_mac():
    pixels = controls(Button(100, 100, 50, 20, "", lambda: None), Button(110, 100, 50, 20, "", lambda: None))
    assert drawing.TOP_FIRST
    assert tuple(pixels[110, 149]) == bgra(BARK)  # the first's right border, over the second's background
    assert tuple(pixels[110, 110]) == over(*UNDERSTORY, bgra(BARK))  # the second's left border, under the first's background
    assert tuple(pixels[110, 159]) == bgra(BARK)  # where only the second lies


def test_a_dialog_lies_above_a_button_under_it_with_its_contents_where_they_are_and_cut_to_it():
    dialog = Dialog(100, 100, 200, 100, (Text(105, 140, "ab", "#ffffff", 12, background="#ff0000"), Box(280, 180, 50, 50, "#00ff00"),
                                         Button(120, 170, 60, 20, "", lambda: None)))
    pixels = controls(Button(90, 110, 50, 20, "", lambda: None), dialog)
    assert tuple(pixels[150, 150]) == bgra(*GLASS)  # its background
    assert tuple(pixels[100, 200]) == bgra(BARK) and tuple(pixels[199, 299]) == bgra(BARK)  # its border
    assert tuple(pixels[115, 120]) == over(*GLASS, bgra(*UNDERSTORY))  # over the button beneath it
    assert tuple(pixels[115, 95]) == bgra(*UNDERSTORY)  # the part of that button outside the dialog
    assert tuple(pixels[140, 105]) == bgra("#ff0000")  # its text, at the text's own place in the game's picture
    assert tuple(pixels[180, 280]) == bgra("#00ff00") and nothing(pixels[180, 300]) and nothing(pixels[229, 280])  # cut to it
    assert tuple(pixels[170, 150]) == bgra(BARK) and tuple(pixels[175, 150]) == over(*UNDERSTORY, bgra(*GLASS))  # its button, on top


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
    assert drawing.changed([box, line, text], [box, line, moved], 1.0, measure, same) == (200 - 4, 50, 252 + 4, 72)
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
    assert drawing.bounds(Text(300, 40, "xy", size=10, right=True), 1.0, measure) == (284 - 3, 40, 300 + 3, 50)  # and the room for ink past its width


def test_an_old_shape_s_area_is_the_rectangle_it_was_painted_in_never_measured_again():
    text, box = Text(200, 50, "abc", size=12), Box(10, 10, 30, 20)
    kept = drawing.rects([text, box], 1.0, measure)
    assert kept == [(200 - 4, 50, 224 + 4, 62), (10, 10, 41, 31)]

    def wider(words, font, size):  # the same text now measures wider, as a font that changed meanwhile could
        return 20 * len(words), size

    # the text is taken away: its old area is the kept one, not a new measure (196..264)
    assert drawing.compare([text, box], kept, [box], 1.0, wider, same)[0] == (10, 10, 224 + 4, 62)
    # unchanged shapes keep their rectangles and are not measured; a changed one gets its new rectangle
    calls = []

    def counted(words, font, size):
        calls.append(words)
        return measure(words, font, size)

    area, now = drawing.compare([text, box], kept, [text, Box(10, 10, 31, 20)], 1.0, counted, same)
    assert calls == [] and now == [(196, 50, 228, 62), (10, 10, 42, 31)] and area == (10, 10, 42, 31)


KINDS = 8  # boxes, lines, texts, buttons, rounded boxes, dots, thick or dashed boxes and lines, texts with the new fields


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
        if kind == 3:
            return Button(x, y, int(rng.integers(10, 90)), int(rng.integers(10, 30)), "b" * int(rng.integers(0, 6)), lambda: None,
                          detail="d" if rng.random() < 0.3 else "",
                          drawn=(RoundedBox(x + 2, y + 1, 30, 12, "#405060", 0.9, 6, 2), Dot(x + 8, y + 7, 7, ring="#ffffff"))
                          if rng.random() < 0.3 else ())
        if kind == 4:
            return RoundedBox(x, y, int(rng.integers(0, 120)), int(rng.integers(0, 90)), "#203040" if rng.random() < 0.7 else None,
                              float(rng.choice([1, 0.9, 0.4])), float(rng.integers(0, 14)), float(rng.integers(0, 5)),
                              "#a0b0c0" if rng.random() < 0.6 else None, float(rng.choice([1, 1.5, 2])))
        if kind == 5:
            return Dot(x, y, float(rng.choice([4, 7, 9.5])), "#40ff80" if rng.random() < 0.6 else None, float(rng.choice([1, 0.4])),
                       "#ffffff" if rng.random() < 0.5 else None, 1.5)
        if kind == 6:
            thickness, dash = rng.choice([None, 1, 2, 3]), float(rng.choice([0, 0, 3, 2.5]))
            if rng.random() < 0.5:
                return Box(x, y, int(rng.integers(0, 120)), int(rng.integers(0, 90)), "#e080ff", thickness, dash, 0.7)
            return Line(x, y, x + int(rng.integers(-60, 60)), y + int(rng.integers(-60, 60)), "#ff8800", thickness, dash)
        return Text(x, y, "w" * int(rng.integers(0, 9)), size=int(rng.integers(8, 20)), face=str(rng.choice(["system", "mono"])),
                    weight=int(rng.choice([400, 600, 700])), backed=bool(rng.random() < 0.5), line=float(rng.choice([0, 8, 16, 30])),
                    opacity=float(rng.choice([1, 0.4])))

    def dialog():
        x, y = int(rng.integers(0, 200)), int(rng.integers(0, 150))
        return Dialog(x, y, int(rng.integers(40, 220)), int(rng.integers(40, 160)),
                      tuple(shape(int(rng.integers(0, KINDS))) for _ in range(int(rng.integers(0, 6)))), framed=bool(rng.random() < 0.7))

    shapes = [shape(int(rng.integers(0, KINDS))) for _ in range(12)]
    found = []
    for _ in range(25):
        shapes = list(shapes)
        for _ in range(int(rng.integers(0, 4))):
            what = rng.random()
            if what < 0.5 and shapes:
                shapes[int(rng.integers(0, len(shapes)))] = shape(int(rng.integers(0, KINDS)))
            elif what < 0.7:
                shapes.insert(int(rng.integers(0, len(shapes) + 1)), shape(int(rng.integers(0, KINDS))))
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


@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_a_picture_drawn_again_only_where_it_changed_equals_one_drawn_whole(seed, scale):
    def full(text, font, size):  # ink everywhere, in the room at both ends too
        return np.full_like(coverage(text, font, size), 255)

    rng = np.random.default_rng(seed)
    kept_picture, kept_controls, last = None, None, None
    for shapes in _drawings(rng):
        plain = [s for s in shapes if isinstance(s, (Box, Line, Text, RoundedBox, Dot))]
        controls_shapes = [s for s in shapes if isinstance(s, (Button, Dialog))]
        floor = 1 if rng.random() < 0.2 else 0
        whole_picture = drawing.picture(plain, SIZE, scale, measure, full)
        whole_controls = drawing.controls(controls_shapes, SIZE, scale, measure, full, floor)
        if last is None:
            kept_picture, kept_controls = whole_picture.copy(), whole_controls.copy()
        else:
            area = drawing.changed(last[0], plain, scale, measure, same)
            if area is not None:
                drawing.picture(plain, SIZE, scale, measure, full, into=kept_picture, area=area)
            area = drawing.changed(last[1], controls_shapes, scale, measure, same) if floor == last[2] else (0, 0, *SIZE)
            if area is not None:
                drawing.controls(controls_shapes, SIZE, scale, measure, full, floor, into=kept_controls, area=area)
        assert np.array_equal(kept_picture, whole_picture)
        assert np.array_equal(kept_controls, whole_controls)
        last = (plain, controls_shapes, floor)


def test_drawing_again_inside_an_area_leaves_every_pixel_outside_it_as_it_was():
    kept = np.full((SIZE[1], SIZE[0], 4), 7, np.uint8)
    drawing.picture([Box(0, 0, 399, 299)], SIZE, 1.0, measure, coverage, into=kept, area=(50, 40, 120, 90))
    outside = np.ones(kept.shape[:2], bool)
    outside[40:90, 50:120] = False
    assert (kept[outside] == 7).all() and (kept[40:90, 50:120] == 0).all()  # the box's outline lies outside the area


# The new shapes (overlay canvases item, plan step 2)


def alpha(pixels):
    return pixels[..., 3].astype(float) / 255


SURFACE = dict(fill="#336699", opacity=0.9, large=10, small=2)


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_a_rounded_surface_covers_exactly_its_size_with_two_radii_its_fill_and_a_border_not_rounded(scale):
    """Criterion 2."""
    pixels = picture(RoundedBox(10, 10, 100, 40, **SURFACE, border="#ffffff", border_width=1), scale=scale)
    left, top, right, bottom = round(10 * scale), round(10 * scale), round(110 * scale), round(50 * scale)
    covered = np.argwhere(pixels[..., 3] > 0)
    assert (covered.min(axis=0).tolist(), covered.max(axis=0).tolist()) == ([top, left], [bottom - 1, right - 1])
    assert right - left == round(100 * scale) and bottom - top == round(40 * scale)
    corners = [pixels[top, left], pixels[top, right - 1], pixels[bottom - 1, right - 1], pixels[bottom - 1, left]]
    assert corners[0][3] == 0 and corners[2][3] == 0  # the large corners
    if scale > 1:
        assert all(c[3] == 0 for c in corners)
    else:  # a 2-pixel radius leaves about a third of its corner pixel covered, as any smoothed drawing does (the Mac's too)
        assert corners[1][3] < 0.7 * pixels[top, right - 3, 3] and corners[3][3] < 0.7 * pixels[bottom - 1, left + 2, 3]
    size = int(np.ceil(10 * scale))
    assert alpha(pixels[top:top + size, left:left + size]).sum() < alpha(pixels[top:top + size, right - size:right]).sum()
    middle = pixels[(top + bottom) // 2, (left + right) // 2]
    assert tuple(middle) == bgra("#336699", 0.9)
    assert premultiplied(pixels)
    border = alpha(picture(RoundedBox(10, 10, 100, 40, large=10, small=2, border="#ffffff", border_width=1), scale=scale))
    across = (left + right) // 2, (top + bottom) // 2
    edges = [border[top:across[1], across[0]], border[across[1]:bottom, across[0]], border[across[1], left:across[0]],
             border[across[1], across[0]:right]]
    for edge in edges:
        assert abs(edge.sum() - scale) < 0.1, (edge.sum(), scale)


def test_a_radius_is_cut_to_half_the_shorter_side_and_an_empty_surface_draws_nothing():
    pill = alpha(picture(RoundedBox(10, 10, 60, 10, "#ffffff", large=50, small=50)))
    assert pill[15, 40] == 1 and pill[10, 10] == 0 and pill[10, 69] == 0 and pill[15, 10] > 0.4  # its ends are half circles
    assert (picture(RoundedBox(10, 10, 0, 10, "#ffffff", border="#ffffff"))[..., 3] == 0).all()
    assert (picture(RoundedBox(10, 10, 10, 10))[..., 3] == 0).all()  # neither fill nor border


def ring_row(scale, **given):
    pixels = alpha(picture(Dot(50, 50, 7, **given), scale=scale))
    return pixels, pixels[int(50 * scale)]


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_dots_rings_and_both(scale):
    """Criterion 4, the Windows half (the Mac compares its own with these in tests/test_mac_overlay.py)."""
    filled, row = ring_row(scale, fill="#40ff80")
    assert abs(filled.sum() / (np.pi * (3.5 * scale) ** 2) - 1) < 0.02  # a circle's area
    ring, row = ring_row(scale, ring="#ffffff", ring_width=1.5)
    assert abs(row.sum() - 2 * 1.5 * scale) < 0.1, row.sum()  # 1.5 pixels at scale 1: not rounded
    centre = int(50 * scale)
    assert ring[centre, centre] == 0  # its middle is see-through
    both, _ = ring_row(scale, fill="#000000", ring="#ffffff", ring_width=1.5)
    assert np.array_equal(both > 0, filled > 0)  # the ring lies inside the fill's edge
    assert premultiplied(picture(Dot(50, 50, 7, "#40ff80", 0.4, "#ffffff", 1.5), scale=scale))


def runs_along(row):
    """Lengths of the drawn and empty runs along a row, from its first drawn pixel."""
    drawn = list(row > 0)
    start = drawn.index(True)
    found, last = [], None
    for value in drawn[start:]:
        if value == last:
            found[-1] += 1
        else:
            found.append(1)
        last = value
    return found


def test_a_dashed_box_has_runs_of_its_dash_from_its_top_left_rounded_half_up():
    """Criterion 5."""
    pixels = picture(Box(10, 10, 40, 20, "#ffffff", dash=3))
    assert pixels[10, 10, 3] == 255 and runs_along(pixels[10, 10:50, 3])[:6] == [3, 3, 3, 3, 3, 3]
    wide = picture(Box(10, 10, 40, 20, "#ffffff", dash=3), scale=1.5)
    assert wide[15, 15, 3] == 255 and runs_along(wide[15, 15:75, 3])[:5] == [5, 5, 5, 5, 5]  # 4.5, rounded half up
    assert (pixels[11:30, 11:50, 3] == 0).all()  # still an outline: nothing inside


def test_lines_and_boxes_are_as_thick_as_asked_and_without_a_thickness_exactly_today_s():
    """Criterion 5."""
    def across(shape, scale):
        return int((picture(shape, scale=scale)[:, int(30 * scale), 3] > 0).sum())

    assert across(Line(10, 50, 50, 50, thickness=2), 1.0) == 2 and across(Line(10, 50, 50, 50, thickness=2), 2.0) == 4
    assert across(Line(10, 50, 50, 50, thickness=3), 1.5) == 5
    assert across(Line(10, 50, 50, 50), 2.0) == 1  # one screen pixel at every scale
    for scale in (1.0, 1.5, 2.0):
        for today, same_again in ((Box(10, 10, 20, 10, "#ff0000"), Box(10, 10, 20, 10, "#ff0000", None, 0, 1)),
                                  (Line(5, 5, 50, 20), Line(5, 5, 50, 20, "#00ff00", None, 0, 1))):
            assert np.array_equal(picture(today, scale=scale), picture(same_again, scale=scale))
    thick = picture(Box(10, 10, 20, 10, "#ff0000", thickness=3))
    assert (thick[9:12, 15, 3] == 255).all() and thick[12, 15, 3] == 0 and thick[8, 15, 3] == 0  # grown by half its width
    assert drawing.bounds(Box(10, 10, 20, 10, thickness=3), 1.0, measure) == (9, 9, 32, 22)


def test_shapes_are_see_through_by_their_opacity():
    """Criterion 10's opacity, and every other shape's."""
    for shape in (Box(10, 10, 20, 10, "#ffffff", opacity=0.4), Line(10, 10, 30, 10, "#ffffff", opacity=0.4),
                  Box(10, 10, 20, 10, "#ffffff", 2, 3, 0.4), RoundedBox(10, 10, 20, 10, "#ffffff", 0.4)):
        assert set(picture(shape)[..., 3].ravel()) == {0, round(0.4 * 255)}, shape
    solid, dim = picture(Text(10, 20, "ab", "#ffffff", 12, backed=False)), picture(Text(10, 20, "ab", "#ffffff", 12, backed=False, opacity=0.4))
    assert dim[25, 13, 3] == round(0.4 * solid[25, 13, 3])
    backed = picture(Text(10, 20, "ab", "#ffffff", 12, opacity=0.4))
    assert tuple(backed[20, 10]) == bgra(GLASS[0], GLASS[1] * 0.4)


def test_text_without_a_backing_and_text_centred_in_its_line():
    """Criterion 10."""
    bare = picture(Text(10, 20, "ab", "#ffff00", 12, backed=False))
    assert tuple(bare[25, 13]) == bgra("#ffff00") and nothing(bare[20, 10])  # the letters alone
    lined = picture(Text(10, 20, "ab", "#ffff00", 12, line=16))
    rows = np.argwhere(lined[..., 3] > 0)[:, 0]
    assert (rows.min(), rows.max()) == (20, 35)  # its backing fills the 16-pixel line
    letters = np.argwhere((lined[..., 2] > 200) & (lined[..., 1] > 200))[:, 0]
    assert (letters.min(), letters.max()) == (23, 32)  # the 12-pixel letters (a 1-pixel edge each side) 2 pixels down
    assert drawing.bounds(Text(10, 20, "ab", size=12, line=16), 1.0, measure) == (10 - 4, 20, 26 + 4, 36)
    assert drawing.bounds(Text(10, 20, "ab", size=12, line=8), 1.0, measure) == (10 - 4, 18, 26 + 4, 30)  # letters taller than the line


def test_a_text_s_face_and_weight_reach_its_font():
    asked = []

    def measured(text, font, size):
        asked.append(font)
        return measure(text, font, size)

    def covered(text, font, size):
        asked.append(font)
        return coverage(text, font, size)

    drawing.picture([Text(1, 1, "a"), Text(1, 1, "a", face="system", weight=600)], SIZE, 1.0, measured, covered)
    drawing.controls([Button(1, 1, 50, 20, "b", lambda: None), Button(1, 1, 50, 20, "b", lambda: None, face="mono", weight=700)],
                     SIZE, 1.0, measured, covered)
    assert set(asked) == {("Consolas", 500), ("Segoe UI Semibold", 600), ("Segoe UI", 500), ("Consolas", 700)}


def test_the_font_table():
    table = {("system", 400): ("Segoe UI", 400), ("system", 500): ("Segoe UI", 500), ("system", 600): ("Segoe UI Semibold", 600),
             ("system", 650): ("Segoe UI Semibold", 600), ("system", 700): ("Segoe UI", 700), ("system", 900): ("Segoe UI", 700),
             ("mono", 400): ("Consolas", 400), ("mono", 500): ("Consolas", 500), ("mono", 600): ("Consolas", 700),
             ("mono", 700): ("Consolas", 700), ("system", 100): ("Segoe UI", 400)}
    assert {given: drawing.font_for(*given) for given in table} == table
    assert drawing.FIXED == ("Consolas", 500) and drawing.PLAIN == ("Segoe UI", 500)  # today's fonts


def test_semibold_below_14_pixels_is_asked_for_in_bold():
    """Segoe UI Semibold draws lighter than regular at 11 to 13 screen pixels; every other font, and semibold from 14, is kept."""
    semibold = ("Segoe UI Semibold", 600)
    assert [drawing.at_size(semibold, size) for size in (1, 11, 13, 14, 21)] == [("Segoe UI", 700)] * 3 + [semibold] * 2
    for font in (("Segoe UI", 400), ("Segoe UI", 700), ("Consolas", 700), ("Segoe UI Symbol", 400)):
        assert drawing.at_size(font, 12) == font


def test_halves_round_up_whatever_the_whole_part():
    assert [drawing.half_up(v) for v in (1.5, 2.5, 4.5, 4.49, 0.5, 0.2)] == [2, 3, 5, 4, 1, 0]


def test_a_letter_moves_to_the_fallback_only_when_the_main_font_lacks_it_and_the_fallback_has_it():
    assert drawing.runs("ok ✓", [1, 1, 1, 0], [0, 0, 1, 1]) == [("ok ", False), ("✓", True)]
    assert drawing.runs("a✓▲b", [1, 0, 0, 1], [1, 1, 1, 0]) == [("a", False), ("✓▲", True), ("b", False)]
    assert drawing.runs("메이플 枫叶", [0, 0, 0, 1, 0, 0], [0, 0, 0, 1, 0, 0]) == [("메이플 枫叶", False)]  # font linking draws these
    assert drawing.runs("", [], []) == []


def test_the_corner_masks_kept_are_capped_by_their_pixels_and_cannot_be_changed(monkeypatch):
    monkeypatch.setattr(drawing, "CORNER_PIXELS_KEPT", 250)
    drawing._corners.clear()
    monkeypatch.setattr(drawing, "_corner_pixels", 0)
    first = drawing._corner(10.0, 0.0)  # 100 pixels
    assert drawing._corner(10.0, 0.0) is first and not first[0].flags.writeable and not first[1].flags.writeable
    drawing._corner(10.0, 1.5)  # 100 more: both kept
    assert drawing._corner(1.0, 2.0) is None  # no rounding left: kept, as 1 pixel
    assert len(drawing._corners) == 3 and drawing._corner_pixels == 201
    drawing._corner(8.0, 0.0)  # 64 more is over the cap: the kept ones go
    assert len(drawing._corners) == 1 and drawing._corner_pixels == 64
    drawing._corner(1000.5, 0.0)  # larger than the cap alone: worked out, not kept
    assert len(drawing._corners) == 0 and drawing._corner_pixels == 0
    drawing._corners.clear()


def test_the_surface_masks_kept_are_capped_by_their_pixels_and_cannot_be_changed(monkeypatch):
    monkeypatch.setattr(drawing, "SURFACE_PIXELS_KEPT", 2500)
    drawing._surfaces.clear()
    monkeypatch.setattr(drawing, "_surface_pixels", 0)
    first = drawing._surface(40, 30, (10, 2, 10, 2), 0.0)
    assert drawing._surface(40, 30, (10, 2, 10, 2), 0.0) is first and not first.flags.writeable
    drawing._surface(40, 30, (10, 2, 10, 2), 1.5)  # 1200 + 1200 pixels: both kept
    assert len(drawing._surfaces) == 2
    drawing._surface(40, 30, (3, 3, 3, 3), 0.0)  # over the cap: the kept ones go
    assert len(drawing._surfaces) == 1 and drawing._surface_pixels == 1200
    drawing._surface(60, 50, (3, 3, 3, 3), 0.0)  # larger than the cap alone: worked out, not kept
    assert len(drawing._surfaces) == 0 and drawing._surface_pixels == 0
    drawing._surfaces.clear()


def test_a_part_of_a_surface_s_mask_is_that_part_of_the_whole_mask():
    for radii, inset in (((10, 2, 10, 2), 0.0), ((10, 2, 10, 2), 1.5), ((3.5, 3.5, 0, 0), 2.25), ((0, 0, 0, 0), 1.0)):
        whole = drawing._masked(40, 30, radii, inset)
        for part in ((0, 0, 11, 11), (29, 0, 40, 11), (5, 25, 38, 30), (0, 0, 40, 30), (15, 10, 20, 12)):
            assert np.array_equal(drawing._masked(40, 30, radii, inset, part), whole[part[1]:part[3], part[0]:part[2]]), (radii, part)


def test_a_button_drawn_from_shapes_shows_only_them_and_takes_its_whole_rectangle():
    """Criterion 9, Windows."""
    drawn = (RoundedBox(100, 100, 60, 20, "#405060", 1, 10, 10), Dot(150, 110, 7, "#40ff80"), Line(90, 105, 200, 105, "#ff0000"))
    pixels = controls(Button(100, 100, 60, 20, "ab", lambda: None, drawn=drawn))
    alone = picture(*drawn)
    region, under = pixels[100:120, 100:160], alone[100:120, 100:160]
    assert (region[..., 3] >= 1).all()
    empty = under[..., 3] == 0
    assert empty.any() and (region[empty] == (0, 0, 0, 1)).all() and (region[~empty] == under[~empty]).all()
    assert not (pixels[..., :3] == 255).all(axis=-1).any()  # no white text, no light border
    assert (pixels[:, :100, 3] == 0).all() and (pixels[:, 160:, 3] == 0).all()  # the line is cut to the button


def test_a_dialog_without_a_frame_paints_only_its_contents_and_still_takes_its_rectangle():
    """Criterion 9."""
    surface = RoundedBox(100, 100, 200, 100, "#203040", 0.9, 14, 4, "#a0b0c0")
    pixels = controls(Dialog(100, 100, 200, 100, (surface,), framed=False))
    alone = picture(surface)
    region, under = pixels[100:200, 100:300], alone[100:200, 100:300]
    empty = under[..., 3] == 0
    assert empty.any() and (region[empty] == (0, 0, 0, 1)).all() and (region[~empty] == under[~empty]).all()
    assert tuple(controls(Dialog(100, 100, 200, 100, framed=False))[150, 150]) == (0, 0, 0, 1)
    assert (pixels[:100, :, 3] == 0).all() and (pixels[200:, :, 3] == 0).all()


@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_every_new_shape_s_pixels_are_premultiplied(scale):
    shapes = (RoundedBox(5, 5, 100, 40, "#80ff40", 0.9, 12, 3, "#fedcba", 1.5, 0.5), Dot(150, 50, 9, "#336699", 0.4, "#ffeedd", 1.5),
              Box(10, 60, 100, 30, "#123456", 2, 3, 0.7), Line(0, 100, 300, 200, "#abcdef", 3, 2.5, 0.6),
              Text(20, 150, "zz", "#ffffff", 12, face="system", weight=700, backed=True, line=16, opacity=0.4))
    button = Button(50, 200, 100, 30, "ok", lambda: None, drawn=shapes[:2])
    assert premultiplied(picture(*shapes, scale=scale)) and premultiplied(controls(button, Dialog(200, 150, 100, 100, shapes, framed=False), scale=scale))


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_a_surface_drawn_in_parts_is_the_surface_drawn_with_its_whole_masks(scale):
    """The speed-up of plan step 2: corners, edge strips and a plain middle give the same pixels, over something already drawn."""
    rng = np.random.default_rng(int(scale * 10))
    for _ in range(40):
        shape = RoundedBox(float(rng.integers(0, 40)), float(rng.integers(0, 40)), float(rng.integers(1, 160)), float(rng.integers(1, 120)),
                           "#336699" if rng.random() < 0.8 else None, float(rng.choice([1, 0.9, 0.4])), float(rng.integers(0, 20)),
                           float(rng.choice([0, 2, 3.5])), "#ffeedd" if rng.random() < 0.7 else None, float(rng.choice([1, 1.5, 2, 6])),
                           float(rng.choice([1, 0.55])))
        under = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
        under[::3, ::2] = (20, 10, 5, 40)  # something beneath, premultiplied
        parts, whole = under.copy(), under.copy()
        clip = (0, 0, *SIZE)
        drawing._rounded(parts, shape, scale, clip)
        rect = drawing._rounded_rect(shape, scale)
        if rect is not None:
            width, height = rect[2] - rect[0], rect[3] - rect[1]
            most = min(width, height) / 2
            radii = (min(shape.large * scale, most), min(shape.small * scale, most)) * 2
            outer = drawing._surface(width, height, (radii[0], radii[1], radii[0], radii[1]), 0.0)
            if shape.fill:
                drawing._blend(whole, rect[0], rect[1], outer, shape.fill, shape.opacity, clip)
            if shape.border:
                inner = drawing._surface(width, height, (radii[0], radii[1], radii[0], radii[1]), min(shape.border_width * scale, most))
                drawing._blend(whole, rect[0], rect[1], np.maximum(outer - inner, 0), shape.border, shape.border_opacity, clip)
        assert np.array_equal(parts, whole), shape


def test_a_scroll_area_takes_the_mouse_across_its_rectangle_and_a_button_in_it_keeps_its_pixels():
    """The Development panel item, spec criterion 16: alpha 1 of 255 across a scroll area's empty pixels, a button inside it
    painted as it is without the area, and nothing taken where a card without one lies."""
    from leafpeek.overlay import ScrollArea
    area = ScrollArea(10, 40, 200, 150, print)
    inside = Button(20, 60, 60, 20, "go", lambda: None)
    pixels, alone = controls(area, inside), controls(inside)
    assert (pixels[40:190, 10:210, 3] >= 1).all()
    assert (pixels[60:80, 20:80] == alone[60:80, 20:80]).all()
    empty = alone[40:190, 10:210, 3] == 0
    assert (pixels[40:190, 10:210][empty] == (0, 0, 0, 1)).all()
    assert (pixels[:40, :, 3] == 0).all() and (pixels[190:, :, 3] == 0).all() and (pixels[:, 210:, 3] == 0).all()
    card = RoundedBox(10, 40, 200, 150, "#203040", 1, 8, 2)
    assert (controls(card, inside)[..., 3] == alone[..., 3]).all()  # a card without a scroll area takes nothing more
    assert (picture(card, area) == picture(card)).all()  # and the drawing window draws nothing for it


# LeafPeek's own pictures: items' icons (the item-icons item, criterion 20)


def icon(columns=32, rows=32):
    """An uneven generated picture: every pixel another colour, some half clear and one row wholly clear."""
    across, down = np.meshgrid(np.arange(columns), np.arange(rows))
    pixels = np.stack([across * 9 % 256, down * 11 % 256, (across + down) * 7 % 256, np.where(across % 5 == 2, 128, 255)], axis=-1).astype(np.uint8)
    pixels[1] = 0
    return pixels


@pytest.mark.parametrize("scale", [1.0, 1.25, 1.5, 2.0])
@pytest.mark.parametrize("side", [20, 32])
def test_a_picture_fills_its_rectangle_and_nothing_else(scale, side):
    shape = Picture(12, 8, side, side, icon())
    pixels = picture(shape, scale=scale)
    rect = left, top, right, bottom = [round(v * scale) for v in (12, 8, 12 + side, 8 + side)]
    assert drawing.bounds(shape, scale, measure) == tuple(rect)
    assert (pixels[top:bottom, left:right] == shape.at(right - left, bottom - top)).all()
    pixels[top:bottom, left:right] = 0
    assert not pixels.any()


@pytest.mark.parametrize("ground", ["#101820", "#f4f0e0"])
def test_a_picture_is_laid_over_what_is_beneath_by_its_opacity(ground):
    under = RoundedBox(0, 0, 60, 60, ground)
    for opacity in (1, 0.4):
        pixels = picture(under, Picture(10, 10, 32, 32, icon(), opacity))[10:42, 10:42].astype(float)
        over = Picture(0, 0, 32, 32, icon()).at(32, 32) * opacity
        assert np.abs(pixels - (over + np.array(bgra(ground)) * (1 - over[..., 3:] / 255))).max() <= 1
        assert (pixels[1] == bgra(ground)).all()  # a clear row leaves the ground as it was
    faint = picture(Picture(10, 10, 32, 32, icon(), 0.4))
    assert premultiplied(faint) and faint[10, 10, 3] == round(0.4 * 255)


def test_a_picture_in_a_button_is_cut_to_it_and_leaves_no_pixel_without_the_mouse():
    pixels = controls(Button(100, 100, 40, 20, "", lambda: None, drawn=(Picture(104, 96, 32, 32, icon()),)))
    assert nothing(pixels[99, 110]) and nothing(pixels[120, 110])
    assert (pixels[100:120, 100:140, 3] >= 1).all()
    assert tuple(pixels[100, 104]) == tuple(Picture(0, 0, 32, 32, icon()).at(32, 32)[4, 0])


def test_only_the_place_of_a_picture_that_arrived_or_changed_is_drawn_again():
    ground, first, other = RoundedBox(0, 0, 200, 100, "#203040"), icon(), icon()[::-1].copy()
    old = [ground, Picture(10, 10, 20, 20, first)]
    same = lambda a, b: a == b  # noqa: E731
    assert drawing.changed(old, [ground, Picture(10, 10, 20, 20, first.copy())], 1.5, measure, same) is None
    new = [ground, Picture(10, 10, 20, 20, other)]
    area = drawing.changed(old, new, 1.5, measure, same)
    assert area == (15, 15, 45, 45)
    again = drawing.picture(new, SIZE, 1.5, measure, coverage, into=picture(*old, scale=1.5), area=area)
    assert (again == picture(*new, scale=1.5)).all()
    part = drawing.picture(new, SIZE, 1.5, measure, coverage, into=picture(*new, scale=1.5), area=(20, 17, 31, 40))
    assert (part == again).all()


def test_a_picture_too_small_to_see_draws_nothing():
    for width in (0, 0.2):
        shape = Picture(5, 5, width, 10, icon())
        assert drawing.bounds(shape, 1.0, measure) is None and not picture(shape).any()

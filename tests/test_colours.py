"""Near colours put onto the game's exact ones, for pictures from a browser."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.builtin import shop
from leafpeek.engine import colours
from leafpeek.engine.colours import snapped


def picture(*pixels):
    return np.array([pixels], np.uint8)


def test_a_near_pixel_takes_its_nearest_colour_and_a_far_one_is_kept():
    colours = [(51, 51, 51), shop.PLAIN]
    near, far = (55, 47, 60), (120, 120, 120)
    assert snapped(picture(near, far), colours, 12).tolist() == [[[51, 51, 51], [120, 120, 120]]]


def test_where_two_colours_are_both_within_the_limit_the_nearer_one_wins():
    colours = [shop.SELECTED[0], shop.BUTTON_COLOURS[0]]  # 15 apart
    nearer_selected = (38, 153, 228)
    nearer_button = (30, 154, 219)
    assert snapped(picture(nearer_selected, nearer_button), colours, 12).tolist() == [[list(shop.SELECTED[0]), list(shop.BUTTON_COLOURS[0])]]


def test_a_pixel_equally_near_two_colours_is_kept():
    assert snapped(picture((10, 10, 10)), [(0, 0, 0), (20, 20, 20)], 12).tolist() == [[[10, 10, 10]]]


def test_any_size_and_the_original_is_not_changed():
    area = np.full((3, 7, 3), 254, np.uint8)
    assert (snapped(area, [(255, 255, 255)], 2) == 255).all() and (area == 254).all()
    assert snapped(area, [(255, 255, 255)], 0).tolist() == area.tolist()


# A faster `snapped` from FEWEST_PIXELS (work item 2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time): it must give
# the copy this one, the function as it was before, gives.
def snapped_before(area, colours, limit):
    palette = np.array(list(colours), np.int16)
    distance = np.abs(area[..., None, :].astype(np.int16) - palette).max(axis=-1)
    order = np.argsort(distance, axis=-1, kind="stable")
    nearest = np.take_along_axis(distance, order[..., :1], -1)[..., 0]
    second = np.take_along_axis(distance, order[..., 1:2], -1)[..., 0] if len(palette) > 1 else np.full(nearest.shape, np.iinfo(np.int16).max)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[order[..., 0][chosen]].astype(area.dtype)
    return result


def both_sizes(*pixels):
    """The pixels as a small area, read the way small areas are, and repeated into one of FEWEST_PIXELS or more."""
    small = picture(*pixels)
    copies = -(-colours.FEWEST_PIXELS // len(pixels)) + 1
    return [small, np.tile(small, (1, copies, 1))]


def same(area, palette, limit):
    got = snapped(area, palette, limit)
    assert got.dtype == area.dtype and got.shape == area.shape
    assert np.array_equal(got, snapped_before(area, palette, limit))
    return got


@pytest.mark.parametrize("big", [False, True])
def test_the_close_cases_are_decided_as_before(big):
    cases = [
        ([(0, 0, 0), (20, 20, 20)], 12, [(10, 10, 10), (9, 10, 11)]),  # two colours equally near; one nearer in a channel
        ([(100, 100, 100), (112, 100, 100)], 12, [(106, 100, 100), (105, 100, 100)]),  # equally near, then the second just inside
        ([(100, 100, 100), (113, 100, 100)], 12, [(101, 100, 100), (100, 100, 100)]),  # the second nearest just outside the limit
        ([(50, 60, 70), (50, 60, 70)], 12, [(52, 60, 70), (50, 60, 70)]),  # the same colour twice: always a tie, always kept
        ([(50, 60, 70), (90, 90, 90), (50, 60, 70)], 12, [(52, 60, 70), (88, 90, 90)]),  # twice, with another between
        ([(200, 200, 200)], 12, [(212, 200, 200), (213, 200, 200), (188, 200, 200), (187, 200, 200)]),  # at the limit, past it; one colour
        ([(0, 0, 0)], 0, [(0, 0, 0), (1, 0, 0)]),  # a limit of 0
        ([(255, 255, 255), (0, 0, 0)], 254, [(127, 127, 127), (128, 128, 128), (0, 0, 255)]),  # the largest limit the fast way takes
    ]
    for palette, limit, pixels in cases:
        same(both_sizes(*pixels)[big], palette, limit)


def test_random_areas_on_both_sides_of_the_size_are_as_before():
    rng = np.random.default_rng(5)
    for trial in range(400):
        palette = [tuple(int(v) for v in rng.integers(0, 256, 3)) for _ in range(rng.integers(1, 14))]
        if trial % 4 == 0:
            palette.append(palette[0])
        height, width = rng.integers(1, 40, 2)
        area = rng.integers(0, 256, (height, width, 3), np.uint8)
        if trial % 2:  # most pixels near a colour, as in the game's windows
            base = np.array(palette[rng.integers(len(palette))], np.int16)
            area = np.clip(base + rng.integers(-15, 16, area.shape), 0, 255).astype(np.uint8)
        for limit in (0, 4, 12, 24, 254):
            same(area, palette, int(limit))
    sizes = {h * w for h in range(1, 40) for w in range(1, 40)}
    assert min(sizes) < colours.FEWEST_PIXELS < max(sizes)


def test_a_view_of_a_larger_picture_an_empty_area_and_one_pixel():
    rng = np.random.default_rng(6)
    larger = rng.integers(0, 256, (60, 80, 3), np.uint8)
    palette = [tuple(int(v) for v in larger[3, 5]), tuple(int(v) for v in larger[40, 70]), (255, 255, 255)]
    view = larger[5:55, 7:70:2]  # not contiguous
    assert not view.flags.c_contiguous and view.shape[0] * view.shape[1] >= colours.FEWEST_PIXELS
    same(view, palette, 30)
    assert (larger == np.random.default_rng(6).integers(0, 256, (60, 80, 3), np.uint8)).all()  # the picture is not changed
    same(np.zeros((0, 0, 3), np.uint8), palette, 12)
    same(np.zeros((0, 300, 3), np.uint8), palette, 12)
    same(np.array([[[250, 251, 252]]], np.uint8), palette, 12)


def test_what_the_fast_way_cannot_hold_is_done_as_before():
    rng = np.random.default_rng(7)
    area = rng.integers(0, 256, (20, 20, 3), np.uint8)
    palette = [(0, 0, 0), (255, 255, 255)]
    same(area, palette, 255)  # a limit the 8-bit cap cannot hold
    same(area, palette, 400)
    same(area.astype(np.int16), palette, 12)  # not 8-bit


def _restored_pixel_by_pixel(area, its, light):
    """`restored` as its rule reads, with every pixel's brightness and channels worked out. The brightness channel by channel, in 32 bits: a
    matrix product can round it otherwise, which would show at the limits of these made-up colours."""
    def bright(pixels):
        return sum(np.float32(pixels[..., n]) * colours.LIGHT[n] for n in range(3))

    out = np.full_like(area, colours.NO_COLOUR)
    for colour, limit in its:
        fits = (np.abs(bright(area) - bright(np.array(colour))) <= light) & (np.abs(area.astype(int) - colour).max(-1) <= limit)
        out[fits] = colour
    return out


def _in_inks_pixel_by_pixel(area, inks, sender):
    out, nearest = np.full_like(area, colours.NO_COLOUR), np.full(area.shape[:2], 256)
    for ink in inks:
        channel = np.abs(area.astype(int) - ink.colour).max(-1)
        fits = (channel <= ink.channel) & (channel < nearest) & (colours.light_off(area, ink.colour, sender) <= ink.light)
        if ink.redder:
            fits &= area[..., 2] > area[..., 0]
        out[fits], nearest[fits] = ink.colour, channel[fits]
    return out


def test_testing_the_channels_first_changes_no_pixel():
    """Pixels at and round every limit, pieces cut out of a picture, colours that overlap, and areas of no pixels."""
    rng = np.random.default_rng(4)
    inks = [colours.Ink((0, 102, 255), 3, 140, redder=True), colours.Ink((85, 102, 119), 3, 38), colours.Ink((90, 100, 125), 6, 60), colours.Ink((255,) * 3, 9, 60)]
    found = 0
    for turn in range(120):
        near = np.array(inks[turn % 4].colour) + rng.integers(-(4, 12, 60, 150)[turn // 4 % 4], (5, 13, 61, 151)[turn // 4 % 4], (17, 43, 3))
        area = np.clip(near, 0, 255).astype(np.uint8)[turn % 3:, turn % 5:]
        for sender in (None, *colours.SENDERS):
            got = colours.in_inks(area, inks, sender)
            assert np.array_equal(got, _in_inks_pixel_by_pixel(area, inks, sender))
            found += int((got != colours.NO_COLOUR).any(-1).sum())
        its = [(ink.colour, ink.channel) for ink in inks]
        assert np.array_equal(colours.restored(area, its, 4), _restored_pixel_by_pixel(area, its, 4))
        for limit in (0, 12):
            expected = np.any([np.abs(area.astype(int) - ink.colour).max(-1) <= limit for ink in inks], axis=0)
            assert np.array_equal(colours.near(area, [ink.colour for ink in inks], limit), expected)
    assert found > 10_000
    nothing = np.zeros((0, 5, 3), np.uint8)
    assert colours.in_inks(nothing, inks).shape == colours.restored(nothing, [((0, 0, 0), 3)], 4).shape == (0, 5, 3)
    assert colours.within(nothing, (0, 0, 0)).shape == (0, 5)


# Pixels whose brightness is exactly 3 from ORANGE's: by the weights of Chrome on Windows (LIGHT) and on a Mac. Worked out as a matrix product,
# each fitted alone and not among others, or the other way round (on a Mac, with Apple's Accelerate).
ORANGE = colours.Ink((0, 170, 255), 3, 170)
AT_THE_LIMIT = [((9, 208, 187), colours.LIGHT, False), ((37, 172, 247), colours.LIGHT, False), ((16, 199, 202), colours.LIGHT, True),
                ((42, 251, 90), colours.LIGHT, True), ((167, 154, 238), colours.LIGHT_MAC, False), ((75, 180, 210), colours.LIGHT_MAC, True)]


def _alone_and_among_others(pixel):
    """The pixel alone, and at one place of larger areas: the only one in them whose channels fit, and among others like it."""
    for shape in ((1, 1), (1, 2), (2, 1), (1, 7), (11, 40)):
        for others in ((255, 0, 0), pixel):
            area = np.full((*shape, 3), others, np.uint8)
            at = shape[0] // 2, shape[1] // 2
            area[at] = pixel
            yield area, at


@pytest.mark.parametrize("pixel, sender, fits", AT_THE_LIMIT)
def test_a_pixel_exactly_at_a_limit_is_told_the_same_alone_and_among_others(pixel, sender, fits):
    expected = list(ORANGE.colour if fits else colours.NO_COLOUR)
    for area, at in _alone_and_among_others(pixel):
        assert colours.in_inks(area, (ORANGE,), sender)[at].tolist() == expected, area.shape
        assert bool(colours.light_off(area, ORANGE.colour, sender)[at] <= ORANGE.light) is fits, area.shape


@pytest.mark.parametrize("pixel", [(43, 236, 99), (83, 241, 94), (118, 225, 92)])
def test_a_pixel_exactly_at_a_limit_is_restored_the_same_alone_and_among_others(pixel):
    for area, at in _alone_and_among_others(pixel):
        assert colours.restored(area, [(ORANGE.colour, ORANGE.channel)], ORANGE.light)[at].tolist() == list(colours.NO_COLOUR), area.shape

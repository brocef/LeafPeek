"""Near colours put onto the game's exact ones, for pictures from a browser."""

from __future__ import annotations

import numpy as np

from leafpeek.builtin import shop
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

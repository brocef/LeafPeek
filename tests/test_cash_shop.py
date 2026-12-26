"""The Cash Shop's own screen (work item 2026-12-26-the-world-stays-known-during-a-visit-to-the-cash-shop-at-2560-x-1440)."""

from __future__ import annotations

from itertools import combinations, product

import cv2
import login_screens as screens
import numpy as np
import pytest
from cash_shop_screen import cash_shop_screen
from chrome_like import chrome_like, windows_like
from test_before_play import doubled, framed, large

from leafpeek.builtin import before_play, cash_shop
from leafpeek.frames.parts import _full_size

STARTS = list(product((0, 1), (0, 1)))


def sent_small(pixels, start, every_other):
    """As from the server's page: halved, sent, and made full size again."""
    down, across = start
    rest = pixels[down:, across:]
    rest = rest[:rest.shape[0] // 2 * 2, :rest.shape[1] // 2 * 2]
    small = rest[::2, ::2].copy() if every_other else cv2.resize(rest, (rest.shape[1] // 2, rest.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return _full_size(small, start, pixels.shape[1], pixels.shape[0])


@pytest.mark.parametrize("picture", [105, 118, 131])
def test_each_recorded_picture_is_recognised(picture):
    shop = cash_shop_screen(picture)
    assert cash_shop.in_sight(shop) and before_play.book_at(shop) is None
    for made in (chrome_like(shop), windows_like(shop), framed(shop), chrome_like(framed(shop)), doubled(shop), doubled(framed(shop)), (shop * 0.1).astype(np.uint8)):
        assert cash_shop.in_sight(made)


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("every_other", [False, True])
def test_a_picture_that_was_sent_small_is_recognised(start, every_other):
    assert cash_shop.in_sight(sent_small(cash_shop_screen(), start, every_other))


def test_one_mark_may_be_covered_and_not_two():
    assert all(cash_shop.in_sight(cash_shop_screen(without=(number,))) for number in range(4))
    assert not any(cash_shop.in_sight(cash_shop_screen(without=two)) for two in combinations(range(4), 2))


def test_the_screens_before_play_are_not_the_cash_shop():
    for made in (screens.login(), screens.channels(27), screens.channels(3, box=True), screens.characters()):
        assert not cash_shop.in_sight(large(made)) and not cash_shop.in_sight(made)


@pytest.mark.parametrize("made", [
    lambda shop: np.random.default_rng(2).integers(0, 256, shop.shape, np.uint8),
    np.zeros_like,
    lambda shop: np.full_like(shop, 200),
    lambda shop: np.roll(shop, 8, 0),
    lambda shop: np.roll(shop, 8, 1),
    lambda shop: cv2.resize(shop, (1366, 768), interpolation=cv2.INTER_AREA),
    lambda shop: cv2.resize(shop, (1920, 1080), interpolation=cv2.INTER_AREA),
    lambda shop: cv2.copyMakeBorder(cv2.resize(shop, (1920, 1080), interpolation=cv2.INTER_AREA), 180, 180, 320, 320, cv2.BORDER_CONSTANT),
    lambda shop: shop[..., 0],
    lambda shop: np.dstack([shop, shop[..., 0]]),
    lambda shop: shop.astype(np.float64),
], ids=["noise", "black", "one colour", "8 rows lower", "8 columns to the right", "1366 x 768", "1920 x 1080", "drawn smaller inside", "grey", "four channels", "float64"])
def test_what_is_not_recognised(made):
    assert not cash_shop.in_sight(made(cash_shop_screen()))

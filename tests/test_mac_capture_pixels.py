"""Getting the game's own pixels back from a capture on a Retina screen (milestone 0 part 2, findings question 3)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("Quartz")

from leafpeek.platform.mac.capture import game_pixels  # noqa: E402


def captured(game, across, down):
    """A capture at two physical pixels per point, the game's drawing starting `across`, `down` pixels late."""
    big = game.repeat(2, axis=0).repeat(2, axis=1)
    shifted = np.zeros_like(big)
    shifted[down:, across:] = big[:big.shape[0] - down, :big.shape[1] - across]
    return shifted


@pytest.mark.parametrize("across, down", [(0, 0), (1, 1), (1, 0), (0, 1)])
def test_every_game_pixel_comes_back_exactly_however_the_drawing_is_aligned(across, down):
    game = np.random.default_rng(3).integers(1, 256, (60, 80, 3), dtype=np.uint8)
    assert (game_pixels(captured(game, across, down), 2) == game).all()


def test_a_capture_at_one_pixel_per_point_is_kept_as_it_is():
    game = np.random.default_rng(3).integers(0, 256, (60, 80, 3), dtype=np.uint8)
    assert (game_pixels(game, 1) == game).all()


def test_a_picture_of_one_colour_has_the_right_size():
    assert game_pixels(np.zeros((120, 160, 3), dtype=np.uint8), 2).shape == (60, 80, 3)


BUILT_IN, DELL = (0, 0, 1800, 1169), (0, -1080, 1920, 1080)


@pytest.mark.parametrize("x, y, scale", [
    (256, 211, 2),    # on the built-in screen
    (379, -999, 1),   # dragged to a Dell screen
    (300, -300, 2),   # across both, more of it on the built-in screen
    (300, -600, 1),   # across both, more of it on the Dell
])
def test_the_scale_follows_the_screen_the_window_is_on(x, y, scale):
    # Found 2026-12-03: after the window was dragged to a Dell screen, captures kept the built-in screen's scale.
    from leafpeek.platform.mac.capture import scale_at

    bounds = {"X": x, "Y": y, "Width": 1366, "Height": 796}
    assert scale_at(bounds, [(BUILT_IN, 2), (DELL, 1)]) == scale

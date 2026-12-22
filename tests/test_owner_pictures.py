"""A damaged picture among the owner's is named, and does not keep the others from being checked (tests/owner_pictures.py)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from owner_pictures import MOST_DAMAGED, readable


def test_a_damaged_picture_is_named_and_the_others_are_given(tmp_path):
    for number in range(3):
        cv2.imwrite(str(tmp_path / f"{number}.png"), np.full((8, 8, 3), number, np.uint8))
    whole = (tmp_path / "1.png").read_bytes()
    (tmp_path / "1.png").write_bytes(whole[:len(whole) // 2])
    with pytest.warns(UserWarning, match=r"/1\.png in the data folder is damaged and cannot be read"):
        assert [(name, pixels[0, 0, 0]) for name, pixels in readable(tmp_path, ["0.png", "1.png", "2.png"])] == [("0.png", 0), ("2.png", 2)]


@pytest.mark.filterwarnings("ignore:the picture")
def test_many_damaged_pictures_fail_the_test(tmp_path):
    names = [f"{number}.png" for number in range(MOST_DAMAGED + 1)]
    for name in names:
        (tmp_path / name).write_bytes(b"no picture")
    with pytest.raises(AssertionError, match="cannot be read"):
        list(readable(tmp_path, names))

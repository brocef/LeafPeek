"""Picture files through Python's own file calls (leafpeek/frames/pictures.py; spec decision 7, H)."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.frames import pictures


def _picture():
    pixels = np.zeros((8, 12, 3), np.uint8)
    pixels[2:5, 3:9] = (10, 200, 30)
    return pixels


def test_a_picture_under_a_folder_named_in_korean_and_accented_letters_is_read_back_equal(tmp_path):
    folder = tmp_path / "메이플-café"
    folder.mkdir()
    pictures.write(folder / "그림.png", _picture())
    assert np.array_equal(pictures.read(folder / "그림.png"), _picture())


def test_the_suffix_chooses_the_format_and_none_means_png(tmp_path):
    pictures.write(tmp_path / "a.bmp", _picture())
    pictures.write(tmp_path / "b", _picture())
    assert (tmp_path / "a.bmp").read_bytes()[:2] == b"BM" and (tmp_path / "b").read_bytes()[:4] == b"\x89PNG"
    assert np.array_equal(pictures.read(tmp_path / "b"), _picture())


def test_a_missing_an_empty_and_a_non_picture_file_read_as_none(tmp_path):
    (tmp_path / "empty.png").write_bytes(b"")
    (tmp_path / "text.png").write_bytes(b"not a picture")
    for name in ("missing.png", "empty.png", "text.png"):
        assert pictures.read(tmp_path / name) is None, name
    assert pictures.read(tmp_path) is None  # a folder


def test_a_write_that_cannot_be_done_raises_os_error(tmp_path):
    with pytest.raises(OSError):
        pictures.write(tmp_path / "no such folder" / "a.png", _picture())
    with pytest.raises(OSError):
        pictures.write(tmp_path / "a.no-such-format", _picture())
    assert list(tmp_path.iterdir()) == []

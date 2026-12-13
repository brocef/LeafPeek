"""Windows' real text path for the overlay (part 3, acceptance criterion 14): GDI measures and draws text into memory. It makes no
window and needs no game, so it runs on Windows without LEAFPEEK_LIVE; it is skipped elsewhere."""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")


@pytest.fixture
def text():
    from leafpeek.platform.win import _own_windows
    from leafpeek.platform.win.overlay import GdiText

    made = GdiText(_own_windows.gdi32(), _own_windows.structures())
    yield made
    made.close()


@pytest.mark.parametrize("face", ["Consolas", "Segoe UI"])
def test_coverage_is_there_and_grows_with_the_size(text, face):
    counts = []
    for size in (12, 24, 48):
        width, height = text.measure("LeafPeek 123", face, size)
        found = text.coverage("LeafPeek 123", face, size)
        assert found.shape == (height, width) and found.dtype.name == "uint8"
        assert found.max() > 200  # the letters' middles are fully covered
        counts.append(int((found > 0).sum()))
    assert counts[0] < counts[1] < counts[2]


def test_an_empty_text_has_no_coverage(text):
    found = text.coverage("", "Consolas", 12)
    assert found.size == 0


def test_close_leaves_no_font_or_drawing_context_behind():
    import ctypes

    from leafpeek.platform.win import _own_windows
    from leafpeek.platform.win.overlay import GdiText

    kernel32 = ctypes.WinDLL("kernel32")
    user32 = ctypes.WinDLL("user32")
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    user32.GetGuiResources.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    process = kernel32.GetCurrentProcess()  # this test's own process: GDI objects it holds

    def gdi_objects():
        return user32.GetGuiResources(process, 0)  # GR_GDIOBJECTS

    made = GdiText(_own_windows.gdi32(), _own_windows.structures())
    made.close()  # the first one may make lasting objects of Windows' own (stock fonts): count after it
    before = gdi_objects()
    for _ in range(3):
        made = GdiText(_own_windows.gdi32(), _own_windows.structures())
        for size in (12, 24):
            for face in ("Consolas", "Segoe UI"):
                made.coverage(f"text {size}", face, size)
        made.close()
        made.close()
    assert gdi_objects() <= before

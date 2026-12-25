"""Windows' real text path for the overlay (part 3, acceptance criterion 14; overlay canvases item, criteria 6, 7 and 11): GDI
measures and draws text into memory. It makes no window and needs no game, so it runs on Windows without LEAFPEEK_LIVE; it is
skipped elsewhere."""

from __future__ import annotations

import ctypes
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")

MARKS = "✓✕▲▼▸▾−×·"


@pytest.fixture
def text():
    from leafpeek.platform.win import _own_windows
    from leafpeek.platform.win.overlay import GdiText

    made = GdiText(_own_windows.gdi32(), _own_windows.structures())
    yield made
    made.close()


@pytest.mark.parametrize("face", [("Consolas", 500), ("Segoe UI", 500)])
def test_coverage_is_there_and_grows_with_the_size(text, face):
    from leafpeek.platform.win.drawing import overhang

    counts = []
    for size in (12, 24, 48):
        width, height = text.measure("LeafPeek 123", face, size)
        found = text.coverage("LeafPeek 123", face, size)
        assert found.shape == (height, width + 2 * overhang(size)) and found.dtype.name == "uint8"
        assert found.max() > 200  # the letters' middles are fully covered
        counts.append(int((found > 0).sum()))
    assert counts[0] < counts[1] < counts[2]


@pytest.mark.parametrize("font", [("Segoe UI", 400), ("Segoe UI Semibold", 600), ("Segoe UI", 700), ("Consolas", 400), ("Consolas", 700)])
@pytest.mark.parametrize("size", [10, 11, 12, 13, 15, 16, 18, 20, 24, 40])  # 10 to 13 pixels at 1x to 2x among them
def test_no_letter_s_ink_is_cut_off_at_either_end(text, font, size):
    """Many letters' ink reaches past the measured width, as the "t" of "chart", or begins before it, as the "j"."""
    from leafpeek.platform.win import drawing, overlay

    room = 60
    for words in ("chart", "jaw", "Settings", "of", "W", "Lv 12 ✓", "ȵ", "ɉ", "Ⱦ"):
        width, height, placed = text._layout(words, font, size)
        surface = overlay.Surface(text._gdi, text._structures, width + 2 * room, height)
        try:
            surface.pixels[...] = 0
            text._gdi.SetTextColor(surface.dc, 0x00FFFFFF)
            text._gdi.SetBkMode(surface.dc, overlay.TRANSPARENT)
            for letters, used, x, y in placed or ((words, font, 0, 0),):
                text._gdi.SelectObject(surface.dc, text._font(*used, size))
                text._gdi.TextOutW(surface.dc, room + x, y, letters, text._units(letters))
            whole = surface.pixels[..., :3].max(axis=2).copy()
        finally:
            surface.close()
        margin = drawing.overhang(size)
        assert (text.coverage(words, font, size) == whole[:, room - margin:room + width + margin]).all(), words
        assert not whole[:, :room - margin].any() and not whole[:, room + width + margin:].any(), words


def test_an_empty_text_has_no_coverage(text):
    found = text.coverage("", ("Consolas", 500), 12)
    assert found.size == 0


def chosen(text, font, size=24):
    """The face GDI chose for a font, and the weight it gave it."""
    from leafpeek.platform.win._own_windows import TEXTMETRICW

    text._use(font, size)
    name = ctypes.create_unicode_buffer(64)
    text._gdi.GetTextFaceW(text._dc, 64, name)
    metrics = TEXTMETRICW()
    text._gdi.GetTextMetricsW(text._dc, ctypes.byref(metrics))
    return name.value, int(metrics.tmWeight)


@pytest.mark.parametrize("face, weight", [("system", 400), ("system", 500), ("system", 600), ("system", 700), ("mono", 400),
                                          ("mono", 600), ("mono", 700)])
def test_gdi_chooses_the_table_s_face_and_weight(text, face, weight):
    """Criterion 6 on real GDI. Neither Segoe UI nor Consolas has a medium face: 500 draws as regular (spec, weight table)."""
    from leafpeek.platform.win import drawing

    font = drawing.font_for(face, weight)
    name, given = chosen(text, font)
    assert name == font[0], f"GDI chose {name} for {font}"
    assert given >= font[1] - 100


def test_semibold_and_bold_are_wider_than_regular(text):
    from leafpeek.platform.win import drawing

    words = "Market Analyzer 12,345"
    regular, semibold, bold = (text.measure(words, drawing.font_for("system", w), 24)[0] for w in (400, 600, 700))
    assert regular < semibold <= bold


@pytest.mark.parametrize("words", ["LeafPeek 123", "Price 1,234,567", "ok ✓", "메이플 枫叶", MARKS])
def test_the_letter_picture_is_the_measured_width_and_the_room_at_each_end(text, words):
    """Criterion 7, the Windows half; the room is for ink past the width."""
    from leafpeek.platform.win import drawing

    for font in (drawing.font_for("system", 400), drawing.font_for("system", 600), drawing.font_for("mono", 400)):
        width, height = text.measure(words, font, 16)
        assert text.coverage(words, font, 16).shape == (height, width + 2 * drawing.overhang(16))


def test_every_mark_has_a_letter_in_the_font_finally_used(text):
    """Criterion 11 on real GDI: no mark is drawn as an empty box."""
    from leafpeek.platform.win import drawing

    for font in (drawing.font_for("system", 400), drawing.font_for("system", 700), drawing.font_for("mono", 400)):
        for mark in MARKS:
            ((letters, used),) = text.runs(mark, font, 16)
            text._use(used, 16)
            assert text._has(letters, unknown=False) == [True], f"{mark!r} has no letter in {used}"
            assert text.coverage(mark, font, 16).max() > 100


def test_korean_and_chinese_stay_with_the_main_font_and_are_drawn(text):
    """Criterion 11: GDI's font linking draws them in the main run; they measure wider than nothing and cover pixels."""
    from leafpeek.platform.win import drawing

    for words in ("메이플", "枫叶"):
        font = drawing.font_for("system", 400)
        assert text.runs(words, font, 16) == [(words, font)]
        assert text.measure(words, font, 16)[0] > 0 and text.coverage(words, font, 16).max() > 100


def test_close_leaves_no_font_or_drawing_context_behind():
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
            for face in (("Consolas", 500), ("Segoe UI", 500), ("Segoe UI Semibold", 600), ("Segoe UI", 700)):
                made.coverage(f"text {size} ✓", face, size)
        made.close()
        made.close()
    assert gdi_objects() <= before

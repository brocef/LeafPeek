## What is wrong

Found by the Windows agent's full suite run on 1044de2 (2026-12-15). `tests/test_canvas_widths.py::test_windows_widths_are_within_a_tenth_of_the_mac_s` fails on Windows, alone as well as in the full run: 27 samples are more than 10% from the Mac's kept widths (`tests/data/canvas-widths.json`).

Every sample is narrower on Windows, by about 10 to 20%. Examples (Windows against the Mac):
- body 'EXP 12,345,678 (45.67%)': 125.0 against 151.32
- body '0123456789': 60.0 against 75.59
- label 'Settings': 43.0 against 49.32
- title 'Price per unit: 1,250': 124.0 against 138.58
- chip 'LeafPeek': 45.0 against 50.26

All in one direction points to a size mismatch (points against pixels, or the display scale) or a different fallback font, not small differences in how each system draws text.

## What is asked

Find the cause in `leafpeek/platform/win/overlay.py`'s text measuring and drawing (font size units, scale, the face chosen), fix it, and say in the change which it was. Do not widen the test's 10% bound to make it pass.

## Done when

The width test passes on Windows (checked by the Windows agent with the sample sheet as well), the Mac's own width test still passes, and the full suite passes on the Mac. This is part of the overlay canvases item's criterion 8 (that item is at qa), so the owner's qa of the canvases waits on this fix.

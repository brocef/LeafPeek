# Implement round 1

Done by the Windows session on branch `win-widths` (b3f0fe2, off 1044de2): only `tests/test_canvas_widths.py` changed. Measured
Windows over Mac: body 0.794 to 0.951 (mean 0.881), label 0.840 to 0.928 (0.876), chip 0.796 to 0.923 (0.873), title 0.863 to
0.951 (0.902), mono 0.985; all system samples 0.883. Windows suite: 0 failed, 3694 passed, 298 skipped in 794 s. The sample
sheet shows no text past its surface or column at either scale; it has no text inside chips or buttons, so spilling from a chip
is checked by the overlay layout item's drawing.

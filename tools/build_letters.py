"""Draws the characters of Arial at 12 pixels, which the game uses for names and gain messages (findings, question 7), and for item descriptions of Arial Bold at 12 and 14 pixels and the digits of Arial at 11.

    uv run --no-project --with pillow --with numpy python tools/build_letters.py "/System/Library/Fonts/Supplemental/Arial.ttf" "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

Writes names.json, bold12.json, bold14.json and changes.json in leafpeek/builtin/templates. Only needed again if the game changes its font.
It writes only the shared letters (`--font-set crossover`, which must be given on Windows), and refuses `--font-set windows`:
FreeType draws Windows' own Arial like the shared letters, so a windows overlay from it would only undo the shared J's correction
by hand (design section 9). Letters drawn this way are a starting point that pictures correct, as the shared ones were.
"""

from __future__ import annotations

import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))  # for leafpeek.engine.glyphs, which needs only numpy
from leafpeek.engine.glyphs import SHARED, tool_font_set, write_letters  # noqa: E402

# The font set is checked before Pillow is loaded, so that a refusal needs nothing beyond LeafPeek's own packages.
arguments = sys.argv[1:]
given = None
if "--font-set" in arguments:
    at = arguments.index("--font-set")
    given = arguments[at + 1] if at + 1 < len(arguments) else ""
    del arguments[at:at + 2]
try:
    FONT_SET = tool_font_set(given)
except ValueError as refusal:
    raise SystemExit(f"build_letters: {refusal}; nothing was written")
if FONT_SET != SHARED:  # decided 2026-12-13: a warning in docs/recordings.md alone is too easy to miss
    raise SystemExit(f"build_letters: it does not write the {FONT_SET} letters. It draws with FreeType, which draws Windows' own Arial"
                     " like the shared letters (checked 2026-12-12), so its overlay would only undo the shared J's correction by hand."
                     " Letters that differ on Windows are measured from Windows pictures (docs/recordings.md, \"Letters measured on"
                     " Windows\"); nothing was written")
REGULAR, BOLD = arguments[:2]

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

font = ImageFont.truetype(REGULAR, 12, layout_engine=ImageFont.Layout.BASIC)
drawn = {}
for c in string.ascii_letters + string.digits + "()+.,'-:&%!/":
    picture = Image.new("1", (40, 30))
    pen = ImageDraw.Draw(picture)
    pen.fontmode = "1"
    pen.text((10, 4), c, 1, font=font)
    drawn[c] = np.array(picture)
    if c == "t":  # the game draws it one pixel lower (checked on shop text, 2026-12-03)
        drawn[c] = np.roll(drawn[c], 1, axis=0)
rows = np.flatnonzero(np.any([d.any(axis=1) for d in drawn.values()], axis=0))
out = {}
for c, d in drawn.items():
    columns = np.flatnonzero(d.any(axis=0))
    left, right = columns[0], columns[-1] + 1
    out[c] = {"rows": ["".join("#" if p else "." for p in row[left:right]) for row in d[rows[0]:rows[-1] + 1]],
              "before": int(left - 10), "after": round(font.getlength(c)) - int(right - 10)}
out["A"].update(before=1, after=1)  # the game's spacing (checked on "PARTY", "Avenger" and "Avarice", 2026-12-03)
out["V"].update(before=0, after=1)  # the game draws it a column further right, same advance (checked on "Bronze Viking Helm", 2026-12-06)
out["f"]["rows"][0] = "..#."  # the game draws one pixel here, not two (checked on "for", 2026-12-03)
target = write_letters("names", FONT_SET, out)
print(f"{len(out)} characters, {rows[-1] - rows[0] + 1} rows tall, written to {target}")

# The bold letters are smoothed, in 17 steps. Only the pixels that a letter covers fully have exactly the text's colour, so only those are kept.
for name, file, size, characters in (("bold12", 2, 12, string.ascii_letters + string.digits + "()+.,'-:&%!/"), ("bold14", 2, 14, string.ascii_letters + string.digits + "()+.,'-:&%!/"),
                                     ("changes", 1, 11, string.digits + "+-")):
    font = ImageFont.truetype((REGULAR, BOLD)[file - 1], size, layout_engine=ImageFont.Layout.BASIC)
    drawn = {}
    for c in characters:
        picture = Image.new("L", (50, 40))
        pen = ImageDraw.Draw(picture)
        pen.fontmode = "1" if name == "changes" else "L"  # those are not smoothed
        pen.text((10, 8), c, 255, font=font)
        drawn[c] = np.array(picture).astype(int) * 17 // 256 == 16
    rows = np.flatnonzero(np.any([d.any(axis=1) for d in drawn.values()], axis=0))
    out = {}
    for c, d in drawn.items():
        if d.any():  # at 12 pixels, : and ! have no such pixel
            columns = np.flatnonzero(d.any(axis=0))
            left, right = columns[0], columns[-1] + 1
            out[c] = {"rows": ["".join("#" if p else "." for p in row[left:right]) for row in d[rows[0]:rows[-1] + 1]],
                      "before": int(left - 10), "after": round(font.getlength(c)) - int(right - 10)}
    write_letters(name, FONT_SET, out)

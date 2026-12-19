# Implement round 1

Built (A) of the spec in `leafpeek/engine/colours.py`: `snapped` passes an 8-bit, three-channel area of `FEWEST_PIXELS` (256) pixels
or more, with a limit under 255, to `_snapped_8_bit`, which works colour by colour with OpenCV (D1). Smaller areas, larger limits
and other pictures keep the code before, unchanged (D2, D3). Nothing changed in `leafpeek/platform/` or the dependencies (OpenCV
is already used).

## Tests (`tests/test_colours.py`)

They compare `snapped` with `snapped_before`, a copy of the function as it was, kept in the test file. Every case runs on both sides
of `FEWEST_PIXELS`: the case's pixels alone, and repeated into an area of 256 pixels or more. The cases:
- two colours equally near;
- equally near with the second just inside the limit;
- the second nearest just outside it;
- the same colour twice, alone and with another between;
- a distance at the limit and one above it, with one colour only;
- a limit of 0, and the largest limit the 8-bit way takes (254).

Also:
- 400 random areas from 1 × 1 to 39 × 39 (both sides of the size), half of them near one colour, with 1 to 14 colours (a colour
  twice in a quarter) and limits 0, 4, 12, 24 and 254;
- a view of a larger picture, not contiguous, which is left unchanged;
- an empty area (0 × 0 and 0 × 300) and a one-pixel area;
- the fallbacks: limits 255 and 400, and an area that is not 8-bit.

Four failed before the change (they need `colours.FEWEST_PIXELS`); the fallback test passed, as it checks the way before.

## Who calls `snapped`; readings before and after (criterion 2)

- `leafpeek/builtin/shop.py`: the shop's whole window.
- `leafpeek/builtin/inventory.py`: two calls, for a row of marks and for black and white.
- `leafpeek/builtin/slots.py`: three calls (the hand's pixels in a slot, and beside the hand), used by the inventory's slots.

Each calls it only for a browser's picture (`from_browser()`), so the game's own pictures never go through it.

Readings were compared with the way before forced (`FEWEST_PIXELS` set past any area's size) and with the new one:
- `analyse` with every built-in extension, `browser=True`: **312 browser pictures, 312 read the same, 0 differ**.
  - The 240 real Chrome pictures in `debug/2026-12-18-browser-gain-frames`.
  - The 10 cases of the measurements.
  - 62 browser-like copies of every 15th frame of the Windows recordings, which include inventories and player shops.
  - The inventory is found in 251 of them, the NPC shop in 2.
- The shop extension, read as the shop tests read a browser's picture (`through_browser`): **200 made browser shops, 200 read the
  same**. 133 of them have the hand over them; the offsets and the noise seed vary. In all, 460 rows were read and 1,088 values
  refused or absent, alike both ways.

## The inventory's small calls (criterion 3)

The 284 calls of one frame of the real inventory picture (210 of 11 × 8, 42 of 16 × 18, 21 of 11 × 5, 9 of about 32 × 32, 2
larger), timed together, 9 runs: before 13.38 ms (13.30–13.63), after 10.69 ms (10.52–13.55). 52 of them are 256 pixels or more
and take the new way; the others run the code before.

Per call (today/new, µs; in the spec, D2):
- 2 colours: 64 pixels 19/18, 384 pixels 46/21;
- 6 colours: 64 pixels 28/42, 128 pixels 43/44, 256 pixels 72/48;
- 12 colours: 64 pixels 37/80, 192 pixels 80/87, 256 pixels 101/89.

## Measured again (criterion 4)

The large-frames item's script and cases: 7 runs of 10 frames, median with the range of the run medians, the game not running. Both
columns were measured in one session; "before" forces the way before.

`snapped` alone on the shop's window (376 × 461, 12 colours): 62.2 ms before, 12.2 ms after.

The whole frame (`analyse`, every built-in extension):

| Pictures | Whole frame, before → after (ms) |
|---|---|
| browser 2560, inventory open (REAL picture) | 63.55 (62.71–64.68) → 61.25 (59.94–62.19) |
| game's own 2560, open | 21.91 (21.77–22.15) → 22.37 (22.17–22.63) |
| browser 2560, closed | 18.65 (18.33–19.38) → 18.83 (18.36–18.97) |
| game's own 2560, closed | 10.85 (10.46–11.30) → 10.96 (10.76–11.34) |
| browser 2560, partly covered | 19.67 (19.12–20.39) → 19.17 (18.79–19.81) |
| game's own 2560, partly covered | 11.87 (11.65–12.00) → 11.87 (11.55–12.05) |
| browser 2560, shop open | 147.04 (144.85–149.05) → 99.28 (98.00–100.36) |
| game's own 2560, shop open | 12.55 (12.45–12.70) → 12.61 (12.38–12.91) |
| browser 2560, status bar covered, inventory open | 28.06 (27.87–28.70) → 28.34 (27.79–29.82) |
| browser 3840, open | 73.87 (72.24–76.20) → 71.07 (70.73–71.88) |
| game's own 3840, open | 31.92 (31.50–33.58) → 32.25 (30.78–34.27) |
| browser 3840, closed | 26.80 (26.20–28.73) → 26.61 (26.45–27.44) |
| game's own 3840, closed | 20.70 (20.33–20.79) → 21.00 (20.82–21.63) |
| browser 3840, partly covered | 27.42 (26.67–28.00) → 26.86 (26.72–27.44) |
| game's own 3840, partly covered | 23.23 (23.07–23.89) → 23.57 (22.88–24.65) |
| browser 3840, shop open | 155.11 (153.98–155.76) → 106.26 (104.41–107.88) |
| game's own 3840, shop open | 22.09 (21.60–22.42) → 22.19 (21.75–22.39) |
| browser 3840, status bar covered, inventory open | 55.63 (54.53–56.40) → 55.40 (54.00–56.02) |
| game's own 2560, REAL picture | 22.29 (21.84–22.92) → 22.68 (21.91–23.90) |

The game's own pictures do not go through `snapped`: their differences, both ways, are noise.

## Documents

- `docs/design.md`, section 6.2: how near colours are put on, from what size, and why the hand search is left. Section 19: a line
  for this item.
- `docs/release-notes/upcoming/2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time.md`.
- No capability record changes (spec); `docs/compatibility.md` is unchanged, as no limit changes.

## Checks

On 82c1f874: the full Windows suite, 5045 passed, 321 skipped, 0 failed (17 minutes); `leafpeek check-rules leafpeek/` exits 0;
`tcw validate` reports 0 errors, 0 warnings.

# Implement round 1

Built (A) of the spec: in `Finder.near` (`leafpeek/engine/find.py`), the places where the first colour fits are listed by
`_listed`, with OpenCV's `findNonZero`, instead of NumPy's `nonzero` (D1–D3). Only the inventory's and the shop's tolerant searches
call `Finder.near`, and only for a browser's pictures; the exact search (`Finder.places`) is unchanged, as it gained nothing.

## Tests (`tests/test_find.py`, new)

Each was seen failing before the change (the file could not import `_listed`).

- The same candidates in the same order as `np.nonzero`, and of type `np.intp`, on five random masks.
- A mask that is a view of a larger picture, not contiguous: the same list as `np.nonzero`.
- An empty mask (`findNonZero` gives None): nothing, of type `np.intp`.
- Equal scores at three places: the same place as with `np.nonzero`'s listing (`(20, 50)`: the least score, then the leftmost).
- More than MOST candidates: no place, as with `np.nonzero`'s listing.
- No candidate at all: no place.

## Readings before and after (criteria 1 and 3)

Every browser picture here was read with `analyse` (every built-in extension, `browser=True`) once with `np.nonzero`'s listing and
once with the new one. **250 pictures, 250 read the same, 0 differ**: the 240 real Chrome pictures in
`debug/2026-12-18-browser-gain-frames` (2560 × 1440, doubled), and the made cases of the spec (the real picture again, and 9 made:
closed, partly covered, shop open and status bar covered at 2560 and 3840, and open at 3840). In 244 of them the inventory or a shop
is found.

## Measured again (criterion 4)

The same script, cases and method as the spec (7 runs of 10 frames, median, with the range of the run medians; the game was not
running). Before → after, in ms per frame; "whole frame" is `analyse` with every built-in extension.

| Pictures | Inventory search | Shop search | Whole frame |
|---|---|---|---|
| browser 2560, inventory open (REAL picture) | 0.45 (0.45–0.52) → 0.53 (0.47–0.68) | 3.50 (3.41–4.13) → 2.25 (1.92–2.34) | 65.44 (63.82–67.25) → 64.08 (63.30–65.02) |
| game's own 2560, open | 0.46 (0.46–0.47) → 0.47 (0.46–0.48) | 0.71 (0.70–0.73) → 0.73 (0.68–0.83) | 22.01 (21.77–22.82) → 22.15 (22.12–22.69) |
| browser 2560, closed | 2.96 (2.95–3.00) → 1.63 (1.62–1.67) | 3.40 (3.36–3.50) → 2.08 (1.98–2.32) | 21.94 (21.75–22.67) → 19.57 (19.44–20.51) |
| game's own 2560, closed | 0.27 (0.26–0.27) → 0.27 (0.26–0.28) | 0.72 (0.72–0.78) → 0.85 (0.83–0.89) | 10.85 (10.58–11.08) → 11.12 (10.97–11.71) |
| browser 2560, partly covered | 3.61 (3.59–3.67) → 2.07 (2.06–2.12) | 3.30 (3.27–3.55) → 1.93 (1.83–1.96) | 22.81 (22.54–24.08) → 19.65 (19.27–19.85) |
| game's own 2560, partly covered | 0.33 (0.32–0.34) → 0.35 (0.34–0.35) | 0.72 (0.72–0.82) → 0.83 (0.82–0.92) | 11.97 (11.74–12.43) → 12.32 (12.15–12.39) |
| browser 2560, shop open | 3.04 (3.02–3.06) → 1.58 (1.53–1.65) | 3.73 (3.61–3.78) → 2.06 (2.03–2.18) | 153.14 (151.10–154.09) → 146.57 (144.77–148.16) |
| game's own 2560, shop open | 0.27 (0.27–0.29) → 0.29 (0.28–0.30) | 0.74 (0.71–0.76) → 0.76 (0.73–0.80) | 12.69 (12.53–12.73) → 12.61 (12.46–12.70) |
| browser 2560, status bar covered, inventory open | 16.01 (15.88–17.06) → 9.57 (9.53–9.77) | 13.35 (13.22–14.36) → 6.77 (6.54–6.88) | 43.24 (42.01–43.54) → 28.10 (27.69–29.12) |
| browser 3840, open | 8.89 (8.70–9.40) → 5.20 (5.17–5.29) | 8.05 (7.91–8.25) → 4.35 (4.26–4.78) | 82.13 (81.04–82.91) → 73.56 (72.90–75.44) |
| game's own 3840, open | 1.37 (1.35–1.39) → 1.40 (1.38–1.49) | 2.04 (1.90–2.16) → 1.84 (1.69–1.95) | 33.36 (32.80–33.83) → 31.71 (30.87–32.99) |
| browser 3840, closed | 7.63 (7.52–8.81) → 4.08 (4.06–4.10) | 8.00 (7.96–8.45) → 4.59 (4.35–4.77) | 35.43 (34.89–36.72) → 26.79 (26.47–27.48) |
| game's own 3840, closed | 1.14 (1.14–1.18) → 1.18 (1.17–1.23) | 2.02 (1.88–2.06) → 1.80 (1.76–1.88) | 21.76 (21.41–22.56) → 20.65 (20.37–21.44) |
| browser 3840, partly covered | 8.30 (7.98–8.61) → 4.57 (4.52–5.04) | 7.97 (7.67–8.01) → 4.32 (4.23–4.74) | 36.11 (35.47–36.27) → 27.06 (26.48–28.46) |
| game's own 3840, partly covered | 1.23 (1.22–1.24) → 1.25 (1.24–1.27) | 2.02 (1.88–2.15) → 1.89 (1.83–1.98) | 24.41 (23.55–25.44) → 23.44 (22.72–23.97) |
| browser 3840, shop open | 7.58 (7.50–7.97) → 4.13 (4.10–4.36) | 8.97 (8.10–9.25) → 4.62 (4.55–5.14) | 164.33 (163.29–166.15) → 155.15 (153.87–156.59) |
| game's own 3840, shop open | 1.19 (1.15–1.26) → 1.19 (1.17–1.24) | 2.01 (1.94–2.10) → 1.84 (1.75–1.88) | 23.48 (22.63–24.50) → 22.26 (21.25–22.40) |
| browser 3840, status bar covered, inventory open | 34.23 (33.61–35.95) → 18.67 (18.43–18.99) | 32.10 (31.76–33.14) → 15.67 (15.59–15.82) | 89.36 (88.17–91.68) → 55.16 (54.71–55.76) |
| game's own 2560, REAL picture | 0.47 (0.46–0.47) → 0.47 (0.46–0.48) | 0.72 (0.70–0.80) → 0.72 (0.70–0.73) | 21.97 (21.81–22.19) → 22.57 (22.14–23.87) |

The game's own pictures do not use the tolerant search; their differences, both ways, are noise (the same code ran). The open shop's
whole frame in a browser picture, about 150 ms, is the shop's reader, not its search; the orchestrator files it as an item of its own.

## Documents

- `docs/design.md`, section 6.2: how the tolerant search lists its candidates, what it saves, and where the ways not taken are
  described; section 19: a line for this item.
- `docs/release-notes/upcoming/<this item's folder>.md`: large browser pictures are read faster.
- No capability record changes (spec); `docs/compatibility.md` is unchanged, as no limit changes.

## Left out

The covered status bar, the item's first half, as the spec says.

## Checks

On 616e3451: the full Windows suite, 5040 passed, 321 skipped, 0 failed (17 minutes); `leafpeek check-rules leafpeek/` exits 0;
`tcw validate` reports 0 errors, 0 warnings.

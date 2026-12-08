# Spec: say whether a player shop's whole list was seen, from its scroll bar

## Capability changes

- Changed: `leafpeek.capabilities/reading/player-shops`. The reading also says whether the first row and the last row of
  the shop's whole list are among the visible rows, from the window's scroll bar, or that this is not known.
- Taxonomy: no change.

## Problem

A player shop window shows six rows at a time (`ROWS, PITCH = 6, 40`, `leafpeek/builtin/player_shop.py:34`) and scrolls.
`read_window` (`leafpeek/builtin/player_shop.py:136`) returns a `PlayerShop` with the title, the seller and the visible
rows only (`leafpeek/builtin/player_shop.py:56-60`); nothing in it says whether more rows lie above or below. The Market
Analyzer compares visits, and a drop in stock or a row newly sold only means something if the rows were seen, so it needs
to know which part of the list a picture shows.

## What the four captures show (measured)

The owner's captures `capture-20261208-123000`, `-123008`, `-123013` and `-123018` (frame `000001.png` of each, the
window's corner at (422, 152)) were compared pixel by pixel. All coordinates below are relative to the window's corner,
as in `player_shop.py`.

- The bar lies right of the rows. Its up arrow ends at y = 167 and its down arrow starts at y = 379. Between them, from
  y = 168 to y = 378 (211 pixels), is the track along which the thumb (the part that moves) slides.
- Across x = 204 to 228 the empty track is the same in every row of that range (checked in -123000 from y = 168 to 353
  and in -123008 from y = 193 to 378); x = 203 is the rows' own border and x = 229 the window's frame.
- The thumb is 25 pixels tall and spans x = 209 to 223. In -123008 and -123013 it is at the top of the track
  (y = 168 to 192); in -123000 and -123018 it is at the bottom (y = 354 to 378). The bar's pixels in -123008 and -123013
  are identical to each other, and those of -123000 and -123018 are identical to each other, and the thumb's 25 rows
  are identical in all four, so the thumb has the same size in each of these shops.
- No capture shows the thumb between the ends, a list of six rows or fewer, or the pointer over the bar.

So the captures show both ends, which is what deciding "first row visible" and "last row visible" needs. They do not show
how a list that does not scroll draws its bar; see Risks.

## Goals

1. `PlayerShop` gains two fields:
   - `first_row_visible: bool | None`: True when the thumb is at the top of the track (the list is scrolled to its
     start, so the first visible row is the list's first row); False when the thumb is found elsewhere on the track;
     None when the bar cannot be read for certain.
   - `last_row_visible: bool | None`: True when the thumb is at the bottom of the track (the last visible row is the
     list's last row); False when the thumb is found elsewhere; None when the bar cannot be read for certain.
2. "Read for certain" means the whole track (x 204 to 228, y 168 to 378) is exactly the empty track's pixels with exactly
   one copy of the thumb pasted at some height. Anything else (the pointer, a highlight, a dragged thumb, a bar with no
   thumb, a picture that is not the game's own) gives None for both.
3. Both fields default to None in the dataclass, so code that builds a `PlayerShop` without them keeps working.
4. The value that plugins receive (`plain` in `leafpeek/host/plugins.py`) carries the two fields as booleans or None,
   and the Market Analyzer's `rows_of` (`leafpeek/plugins/market_analyzer/visits.py:51-53`, which reads only `"rows"`)
   reads the same rows as before.
5. The Debugger's `player_shop` drawer (`leafpeek/plugins/debugger/main.py:63-73`) shows which part of the list is
   visible on its first line.

## Non-goals

- Which rows of the whole list are visible, or how many rows the list has. The thumb's size is the same across these
  shops, so it does not tell the list's length, and the captures show no position between the ends to measure
  positions against.
- The Market Analyzer's use of the fields (another item; the plugin is not changed here).
- NPC shops (`leafpeek/builtin/shop.py`), which also scroll. The request names only player shops; a sweep of
  `leafpeek/builtin` finds no other reader of a scroll bar, and the NPC shop's bar is not measured.
- Pictures from a browser: the window itself is not found there yet (`PlayerShopWindow.locate`,
  `leafpeek/builtin/player_shop.py:85-86`).

## Design

- Two pictures, cut from -123008 (a lossless PNG frame, not the game's own JPEG screenshot), become templates beside the
  existing ones in `TEMPLATES`: the empty track's one row (x 204 to 228) and the thumb (x 204 to 228, 25 rows tall). The
  track row includes the margin on either side of the thumb, so the check covers the whole bar's width.
- `read_window` cuts the track (25 by 211 pixels) and, for each of the 187 heights the thumb can sit at, compares it with
  the empty track with the thumb at that height; the reading is the height that matches every pixel, or none. Height 0
  is the top, height 186 the bottom.
- The comparison is exact equality, as the rest of this reader uses for text (`_line`, `player_shop.py:103-108`): the
  window is drawn without smoothing on the game's own pictures.

## Acceptance criteria

1. On -123008 and -123013: `first_row_visible is True` and `last_row_visible is False`.
2. On -123000 and -123018: `first_row_visible is False` and `last_row_visible is True`.
3. On -123008 with the pointer (cut from -123018, where it lies beside the buttons, as the existing test does) pasted over
   the track at any of several heights covering the top, middle and bottom of the track: both fields are None.
4. On -123008 with the thumb moved by the test to the middle of the track (the track redrawn as empty and the thumb pasted
   at height 93): `first_row_visible is False` and `last_row_visible is False`.
5. On -123008 with the track made empty (no thumb): both fields are None.
6. `rows_of(asdict(shop))` on -123008 gives the same rows as before (the existing test), and `plain` of the reading
   contains `first_row_visible` and `last_row_visible` as plain booleans.
7. `PlayerShop(title, seller, rows)` built without the new fields has both None.
8. The Debugger drawer's first line says, for -123008's reading, that the start of the list is shown and the end is not;
   for a reading with both None, that it is unknown. `tests/test_debugger.py` passes.
9. `.venv/bin/pytest -q` passes (apart from any failure caused by the font work happening at the same time, which is
   named in the report), and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Risks

- A list with six rows or fewer has not been captured. The game may draw no thumb, a disabled bar or a thumb at the top;
  without a thumb at a known height this reader says None, which is safe but leaves such shops unknown. If the game
  draws the thumb at the top, the reading would say "first row visible, last row not", which would be wrong for a
  short list. **Assumption, not checked:** short lists draw no thumb. A capture of a shop with six rows or fewer settles
  it; until then the capability's gaps name it.
- The thumb under the pointer may light up; that gives None, which is safe.
- The game may round the thumb's height so that it stops a pixel short of an end for some list lengths. Only the four
  captures were measured, all exactly at an end. If that happens, the reader says False where the true answer is True.
  For the Market Analyzer that errs on the careful side (it treats the end as not seen), so it is accepted and named in
  the capability's gaps.
- Measured on four captures from one session at the game's full pixel size; a different window scale is not measured,
  as for the rest of this reader.

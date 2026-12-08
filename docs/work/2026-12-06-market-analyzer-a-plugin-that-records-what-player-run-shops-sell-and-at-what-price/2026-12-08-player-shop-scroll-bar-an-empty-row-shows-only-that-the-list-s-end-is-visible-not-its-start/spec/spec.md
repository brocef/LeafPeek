# Spec: an empty row in a player shop shows only that the list's end is visible

## Capability changes

- Changed: `reading/player-shops`. A list with an empty row no longer reads as seen whole. The empty row still says that
  the list's last row is visible; whether its first row is visible comes from the scroll bar alone, and is unknown (None)
  when the bar cannot be read. The record's Gaps and description change to say so.

## Problem

`read_window` in `leafpeek/builtin/player_shop.py` returned `first_row_visible=True, last_row_visible=True` whenever
fewer than six rows were read before an empty row (the line `if len(rows) < ROWS: ... return PlayerShop(..., True, True)`,
before this change at line 159), whatever the scroll bar showed.

Measured on `~/LeafPeekData/recordings/m0-p2-dell-2-2026-12-03` (the owner's own shop, window corner at (440, 115)):

- Frames 1-302 and 307 on: six rows, the thumb at the top of the track (position 0): start shown.
- Frame 303: the pointer on the track; the bar is not read.
- **Frame 304**: two rows of the list (the last two), then four empty rows; the third and fourth, empty but under the
  pointer, are read as None, so `rows` has four entries and the fifth row ends the list. On the track the thumb is exactly at
  position 186, the bottom (the end of the list), and the pointer covers lines 106-126, so `_scrolled` returns None. The
  old rule returned (True, True): a wrong True for the start.
- Frame 305: six rows of the middle of the list; the pointer over the thumb at lines 93-126, bar not read.
- Frame 306: six rows (four covered by a tooltip); bar not read.

The positions seen (0, the middle near 93, and 186 with two rows of a further page) fit a list that scrolls by whole
pages of six, so a list scrolled to its end can show its last rows followed by empty ones. That is an assumption from
three positions, not a fact; nothing here depends on it beyond the observed frame 304.

A sweep of every recording in `~/LeafPeekData/recordings` (6,741 frames, 76 recordings) for a player shop window found
the window in 13 recordings. Frame 304 above is the only frame anywhere with an empty row. No list short enough to need
no scrolling has been recorded, and the bar was never seen without a thumb. The window was not found in
`own-shop-open` (32 frames).

## Goals

1. An empty row sets `last_row_visible` to True and says nothing about the start.
2. `first_row_visible` comes from the scroll bar alone, as for a full window: True for the thumb at the top, False for a
   thumb elsewhere, None when the bar is not exactly the empty track and one thumb.
3. A test on frame 304 of that recording (skipped when it is absent), and the synthetic test changed to match.

## Non-goals

- Changing how the Debugger shows the pair. Today `leafpeek/plugins/debugger/main.py` `PART_SHOWN` has no entry for
  (None, True), so frame 304 shows "part of the list unknown". Another agent is working in that plugin; a wording such
  as "end of the list shown" for (None, True) would be a separate change.
- Reading the bar under the pointer (frame 304's thumb is clear of the pointer, but the rule stays strict: anything on
  the bar but the track and one thumb leaves it unread).
- Telling which rows of the list are shown, or how long it is.
- The Market Analyzer: it does not read these two values.

## Design

In `read_window`, read the bar first, always. `first = None if at is None else at == 0`. `last = True` when an empty
row was met (fewer than six rows), else `None if at is None else at == end`. An empty row with the thumb between the ends
gives (False, True): the request's rule (the end from the empty row, the start from the bar) applied as stated; the bar's
"last not visible" is not trusted over an empty row, because a short list whose bar shows its thumb at the top would
otherwise read its last row as not visible. The module's docstring says this, and that no short list has been recorded.

## Acceptance criteria

1. Frame 304 of `m0-p2-dell-2-2026-12-03`: four rows, the first two read, `first_row_visible is None`,
   `last_row_visible is True`.
2. Capture `capture-20261208-123000` (thumb at the bottom) with rows 5 and 6 emptied: four rows, (False, True).
3. Capture `capture-20261208-123008` (thumb at the top) with rows 5 and 6 emptied: four rows, (True, True).
4. Capture `capture-20261208-123000` with rows 5 and 6 emptied and lines 100-119 of the track painted over: (None, True).
5. Every reading with six rows is unchanged: the existing scroll bar tests pass as they are.
6. `.venv/bin/pytest -q tests/test_player_shop.py` passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes.

## Risks

- No list short enough to need no scrolling has been seen, so its bar is a guess either way. If its bar has no thumb,
  its start reads as None: strict, not wrong.
- If the game can scroll a list so that its last row sits above the bottom while the thumb is not at the end (scrolling
  by single rows, say), a full window could still read its last row as not visible. That was so before this change and
  is in the capability's Gaps.
- The only real frame with an empty row has the pointer on the bar, so the case "empty row, bar readable at the end" is
  tested only on a capture with rows painted out.

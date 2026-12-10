# Spec: the player-shop reader passes on where the scroll bar's thumb is

## Capability changes

- Changed: `reading/player-shops`. Besides whether the list's first and last rows are visible, the reading says where
  the scroll bar's thumb is, in pixels down its track (0 at the top, 186 at the bottom), or that this is not known. Its
  description and Gaps say so, and the Gaps record what is still not known about the thumb (below, "Risks").
- Unchanged in wording: `plugins/market-analyzer` (its record does not describe the rule for a row under the mouse; the
  rule only becomes stricter here) and `tools/overlay` (the Debugger's record names the kinds of thing it shows, not each
  line's wording).

## Problem

`read_window` (`leafpeek/builtin/player_shop.py:167-189`) finds the thumb with `_scrolled` (`player_shop.py:95-107`):
`at`, the number of pixels between the top of the track and the top of the thumb, 0 to 186 (the track is 211 pixels high,
`TRACK` at `player_shop.py:58`; the thumb is 25, `player-shop-thumb.png`), or None when the track is anything but the empty
track and one thumb. It then passes on only `first_row_visible` (`at == 0`) and `last_row_visible` (`at == 186`, or True
after an empty row) (`player_shop.py:183-189`). Plugins receive the `PlayerShop` dataclass as a mapping through
`leafpeek/host/plugins.py:98-106` (`plain`, which uses `asdict`), so a new field reaches them with no other change.

In the middle of a long list both values are False whatever part is shown, so a plugin cannot tell from them that the list
moved. The Market Analyzer's deal labels (work item `2026-12-08-market-analyzer-overlay-beside-each-row-...`, now at qa)
keep the label of a row the pointer covers only while "the list has not moved" (`leafpeek/plugins/market_analyzer/main.py:89-104`,
`_unmoved`): the same seller, the same `first_row_visible` and `last_row_visible`, the same number of places, the rows read
the same as remembered, and no shift of 1 to 5 places matching too. Its spec and review accept one way to draw a wrong
label: a jump of the whole window or more with the scroll values unchanged, onto rows that repeat the remembered ones place
for place (review round 1 of that item found 4 such labels, all after jumps of 9, 11 or 14 places, in a random walk).

**What the owner's recordings show about the thumb.** A sweep of every frame of the seven recordings and eight captures that
show a player shop (`m0-p2-*-2026-12-03`, `own-shop-open`, `sweatbottom-shop`, `capture-20261208-12*` and `-13*`, in
`~/LeafPeekData/recordings`, read in place) found the thumb read only at 0 or 186, or not read. The only thumb between
the ends is in `m0-p2-dell-2-2026-12-03`:

- Frames 300-302: the owner's own shop at the top (thumb at 0), rows 1-6 from "Dark Avenger" to "Niam".
- Frame 305: the pointer over the track; every track line the pointer does not cover matches the empty track and the thumb
  at **93** exactly (21 lines differ, all under the pointer). The rows are a different six, from "Scimitar" to "Brown Jester".
- Frame 304: the thumb at **186** under the pointer (21 lines differ), two rows ("Forked Dagger", "Weighted Ear"), then
  empty rows.

So that list has 14 rows and was shown as rows 1-6, 7-12 and 13-14: it moved by whole pages of six, and the thumb stood at
0, 93 and 186, that is 186 × page ÷ (pages − 1). A list that moved one row at a time would have shown rows 9-14 at its end,
with no empty rows, and its thumb at 93 would have shown rows 5-10. The pointer was on the track in frames 303-305, and a
click on a track usually moves a list by a page, so this shows how the list moves when its track is clicked. **How the
mouse wheel and the arrow buttons move it has not been recorded** (assumption: unknown). That frame 305's thumb matches
the template wherever it is not covered is the first evidence that a thumb between the ends is drawn as at the ends; it is
one frame.

## Goals

1. The reading has a new field, `scroll_position`: `at` as `_scrolled` finds it (an `int`, 0 to 186), or None when the
   bar is not read. Plugins receive it in the `player_shop` mapping.
2. The Market Analyzer counts a change of `scroll_position` as the list having moved, so a remembered label is not drawn
   after any move the thumb shows, including a jump of a whole page or more in the middle of the list.
3. The Debugger's player-shop line shows the position when it is known.
4. Tests from generated pictures cover every position and every way the bar is not read; tests on the owner's captures
   and recordings (skipped without them) pin the real positions 0, 93 and 186.

## Non-goals

- **Keeping more labels.** Using an unchanged known position to skip the shift test (and so keep a covered row's label in
  runs of identical rows) is safe only if every scroll moves the thumb by at least one pixel. That holds for page moves on
  a track click (above) but has not been seen for the wheel or the arrows. It is left to a follow-up item, blocked on a
  recording from the owner (plan, last step). This item only makes the rule stricter.
- How far the list is scrolled in rows, or how long it is: the thumb is the same size for every list
  (`player_shop.py:15-16`), and the position maps to rows only once the list's length is known.
- The Market Analyzer's visits (`visits.py`) and their use of `first_row_visible`; the web page.
- The Debugger's wording for "end visible, start unknown" (a separate note on the empty-row item).
- A browser's pictures: the panel is not located there (`player_shop.py:115-116`).

## Design

### The reader

`PlayerShop` gains a last field, `scroll_position: int | None = None` ("how far the scroll bar's thumb is below the top of
its track, in the window's pixels: 0 at the top, `SCROLL_END` at the bottom; None when the bar is not read"). It goes last
with a default so that `PlayerShop(title, seller, rows, first, last)` (used in `tests/test_debugger.py:63,75,144` and
`player_shop.py:189`) and the Debugger's fixture `tests/fixtures/debugger/all-on.json` stay as they are. A module constant
`SCROLL_END = TRACK[3] - 25` names 186; `read_window` uses it in place of its local `end` (`player_shop.py:184`), computed
from the track and the thumb's height as now. `read_window` passes `at` on unchanged. It is None exactly when `_scrolled`
returns None, and when it is known, `first_row_visible == (scroll_position == 0)`, and with six rows read,
`last_row_visible == (scroll_position == SCROLL_END)`.

Why pixels and not a fraction or a row: pixels are what is measured, two equal positions are equal integers, and a plugin
that wants a fraction can divide by 186. The module docstring gives the value's form with the new key, and the facts
above (thumb at 0, 93 and 186 for a 14-row list moved by its track; wheel and arrows not recorded).

### The Market Analyzer

`Memory` (`main.py:76-83`) gains `scroll: Any`, the value's `scroll_position` (None when absent, so an older host behaves
as now). `_unmoved` (`main.py:96-104`) compares it with the others in its first test: a different `scroll_position`
(None counts as a value, so None and None are the same, and None and 93 differ) means the list may have moved, and no
remembered label is drawn. Everything else in the rule stays, the shift test included.

Cost: a label is withheld only when the position changes. The pointer can change it from a number to None by coming onto
the bar; a pointer on a row reaches the bar only when its tip is within 23 pixels of the bar (the pointer is 23 wide),
and then the track is covered, `first_row_visible` and `last_row_visible` both become None, and today's rule already
withholds the label (they were True or False before). While the pointer stays on the bar, the position is None before and
after and the scroll values are None before and after, so None equals None in both rules and the shift test decides, as
today (the same as "Risks", first point). So no label kept today is withheld, except after a move of the list.

What the stricter rule gains, and when: the only scroll recorded (a click on the track, `m0-p2-dell-2-2026-12-03`
frames 303-305) has the pointer on the bar, so the position is None before and after it and the new rule decides exactly
as today's. The stricter rule helps only with scrolls made while the pointer is off the bar, such as the mouse wheel with
the pointer resting on a row, and none of those has been recorded yet (QA scenario 2 tests one on the game).

### The Debugger

`player_shop` in `leafpeek/plugins/debugger/main.py` builds its header's `part` (line 77) from the two values; when
`scroll_position` is not None it adds `, scroll bar at N of 186`, for example
`player shop: Shop by Seller, middle of the list shown, scroll bar at 93 of 186`. When it is None or absent the line is
as today, so the fixture `all-on.json` and the tests at `tests/test_debugger.py:58-66` are unchanged.

## Acceptance criteria

1. **Every position, from generated pictures** (`tests/test_player_shop.py`, no owner data needed): a 400 × 512 window
   filled with grey (120, 120, 120), its track painted with the empty track and the thumb at k, for each k in
   0, 1, 92, 93, 185, 186, reads `scroll_position == k`, `first_row_visible == (k == 0)` and (six unread rows)
   `last_row_visible == (k == 186)`. `type(scroll_position) is int`.
2. **Not read, from generated pictures**: the same window with no thumb, with two thumbs (at 0 and 100), with the thumb at
   93 and one pixel of it changed, and with a block of (40, 200, 40) over track lines 100-119, each reads
   `scroll_position is None` with `first_row_visible is None`.
3. **The owner's captures** (skipped without them): `capture-20261208-123008` and `-123013` read 0,
   `-123000` and `-123018` read 186; the pointer over the bar (the existing test's positions) reads None; the existing
   pasted thumb at 93 reads 93.
4. **The thumb between the ends is drawn as at the ends** (skipped without the recording): in frame 305 of
   `m0-p2-dell-2-2026-12-03`, every line of the window's track that is neither the empty track nor the thumb at 93 is a line
   the pointer covers (fewer than 28 lines, all in one run), and every other line matches the thumb at 93 or the empty track.
   Frame 304 likewise for 186, and `read_window` gives None for both (the pointer covers the bar). No other position of the
   thumb fits either frame that way (on frame 300, with the thumb at 0, a thumb at 2 would also leave a short run, so the
   test is made on 305 and 304 only).
5. **Plugins receive it**: `plain(read_window(...))["scroll_position"]` is the integer, and `None` (not missing) when not
   read; `plain(PlayerShop("a", "b", ()))` has `"scroll_position": None`.
6. **Deal labels after a move the thumb shows** (`tests/test_market_deals.py`): six all-different rows read with
   `scroll_position` 40, then the same rows with place 2 covered and `scroll_position` 100 (both scroll values False):
   place 2 has no label and 5 labels are drawn. With `scroll_position` 40 again, or None both times, or the key missing
   both times, place 2 keeps its label as today.
7. **The jump the old rule let through**: a 12-row list whose rows 7-12 repeat rows 1-6 place for place except row 9
   (`[A, B, C, D, E, F, A, B, X, D, E, F]`). Remembered rows 1-6 at position 40; then a page further on, rows 7-12 with
   the pointer on row 9 (read `[A, B, None, D, E, F]`) at position 93, scroll values False both times: no label at place
   2, so C's label is not drawn beside X. The same picture at position 40 keeps C's label there (the wrong label the old
   rule drew, which only the position can catch: the rows read match the memory in place and at no other shift).
8. **None and a number differ**: remembered at 40, then read with the position None and both scroll values unchanged:
   no remembered label.
9. **The Debugger**: a shop with `scroll_position` 93 and both values False shows
   `player shop: Shop by Seller, middle of the list shown, scroll bar at 93 of 186`; with 0 and (True, False),
   `..., start of the list shown, scroll bar at 0 of 186`; with None, the line as today. `test_with_everything_on_the_drawing_is_as_before`
   (`tests/test_debugger.py:171`) passes with the fixture unchanged.
Tests that pass without this change are labelled in their docstring as guards against going backwards: criterion 4's
shape check, criterion 6's cases that keep the label, and criterion 9's line for None.

10. The whole suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean.
11. `reading/player-shops`'s description names the position, and its Gaps say: the wheel's and arrows' moves are not
    recorded; a thumb between the ends was seen once, under the pointer.

## Risks

- **A thumb between the ends drawn otherwise.** Only frame 305 shows one, partly covered. If the game drew it differently
  elsewhere, `_scrolled` would give None there and the reading would know neither end (as today); the new rule would then
  compare None with None and fall back to today's rule. No wrong value either way.
- **A scroll that does not move the thumb** (a wheel or arrow move smaller than a pixel of thumb travel, for a list of more
  than 192 rows, or a thumb that moves by pages while the list moves by rows). The rule here then is exactly today's rule,
  since the shift test stays. That is why keeping more labels waits for a recording.
- **Another plugin reading the mapping by position or by its exact keys.** The mapping gains a key; `rows_of` and the
  Debugger read keys by name. No plugin in the repository iterates the keys.
- **Files shared with the item "one rule for recognising the player's own shop"**, being built at the same time: both
  change `leafpeek/plugins/debugger/main.py`'s `player_shop` (this item line 77 and `PART_SHOWN`; that one line 78 and the
  docstring). This item does not touch `visits.py`. Whichever lands second edits on top of the first.

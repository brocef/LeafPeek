# Plan: the player-shop reader passes on where the scroll bar's thumb is

Spec: `spec/spec.md` beside this folder. Run `.venv/bin/pytest` after each step; every step leaves the suite passing.

## Files this item changes

- `leafpeek/builtin/player_shop.py`
- `leafpeek/plugins/market_analyzer/main.py` (only `Memory`, `_unmoved` and the two lines of `Analyzer.rows` that read
  the scroll values and build `Memory`, around lines 184-189)
- `leafpeek/plugins/debugger/main.py` (only `PART_SHOWN`'s neighbourhood and the `part = ...` line of `player_shop`)
- `tests/test_player_shop.py`, `tests/test_market_deals.py`, `tests/test_debugger.py`
- `docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml`

It does **not** change `leafpeek/plugins/market_analyzer/visits.py`, `leafpeek/plugin.py`, or the Debugger's `mine = ...`
line and docstring, which the item "one rule for recognising the player's own shop" changes. That item's edits are
already in the working tree (uncommitted, 2026-12-10). If it is not committed when step 3 starts, edit only the lines named
here and leave its lines as they are.

## Step 1. The reader gives `scroll_position`

`leafpeek/builtin/player_shop.py`:
- Add `SCROLL_END = TRACK[3] - 25  # 186: the thumb's top at the bottom of the track (the thumb is 25 high)` beside
  `TRACK`, and use it in `read_window` in place of `end = TRACK[3] - len(_bar()[1])`. A test asserts
  `player_shop.SCROLL_END == player_shop.TRACK[3] - len(player_shop._bar()[1]) == 186`.
- `PlayerShop` gains, last, `scroll_position: int | None = None` with the comment from the spec's Design.
- `read_window` returns `PlayerShop(title, seller, tuple(rows), first, last, at)`.
- Module docstring: the value form gains `"scroll_position": int | None`; the paragraph on the scroll bar gains the
  facts from the spec's Problem (thumb at 0, 93 and 186 for the 14-row list of `m0-p2-dell-2-2026-12-03`, frames 300, 305
  and 304, moved by its track a page at a time; the wheel and arrows not recorded).

`tests/test_player_shop.py`:
- Criterion 1 and 2: a new helper `_bar_window(k=None, thumbs=())` building the grey 400 × 512 window with the empty track
  painted over `TRACK` and the thumb at each position given; tests for k in 0, 1, 92, 93, 185, 186, and for no thumb, two
  thumbs (0 and 100), the thumb at 93 with its pixel (10, 12) set to (0, 0, 255), and the green block over lines 100-119.
  These call `player_shop.read_window` directly and read no file but the repository's templates, so they run on a
  machine without `~/LeafPeekData` even though the module is marked `owner_data` (that marker only switches the tests'
  data folder to the owner's, `tests/conftest.py:50-52`; it does not skip).
- Criterion 3: extend `test_the_scroll_bar_says_which_end_of_the_list_is_shown` with the expected position (0 or 186),
  `test_the_scroll_bar_under_the_pointer_is_not_read` and `test_a_bar_with_no_thumb_is_not_read` with
  `scroll_position is None`, and `test_a_thumb_between_the_ends_shows_neither_end` with `== 93`.
- Criterion 4: a new test on frames 305 and 304 of `m0-p2-dell-2-2026-12-03` (skipped when absent): locate the window,
  build the expected track for the thumb at 93 (and 186), and assert that the lines that differ form one run shorter than
  28 lines, that no other position fits that way, and that `read_window` gives `scroll_position is None`. Write no seller
  or title. A guard against going backwards: it passes before the change.
- Criterion 5: extend `test_plugins_receive_which_part_is_shown_and_the_same_rows` with `value["scroll_position"] == 0`,
  and `test_a_reading_built_without_the_scroll_bar_knows_neither_end` with `plain(shop)["scroll_position"] is None`.

Done when: those tests pass, and so does the whole suite (the Debugger's fixture test included, unchanged).

## Step 2. Deal labels count a change of position as a move

`leafpeek/plugins/market_analyzer/main.py`:
- `Memory` gains `scroll: Any` after `last`, with the comment "`scroll_position`, None when not given".
- `_unmoved(memory, seller, first, last, scroll, picture)`: the first comparison becomes
  `(memory.seller, memory.first, memory.last, memory.scroll, len(memory.places)) != (seller, first, last, scroll, len(picture))`;
  its docstring says the thumb's position is compared too, and why the shift test stays (a scroll the thumb does not show
  has not been ruled out; spec, Non-goals).
- `Analyzer.rows`: read `scroll = shop.value.get("scroll_position")` beside `first, last`, pass it to `_unmoved`, and
  build `Memory(seller, first, last, scroll, judged)`.

`tests/test_market_deals.py`:
- `_value` gains `scroll=...` (a sentinel meaning "leave the key out", so the existing tests keep sending no key).
- Criterion 6: add `"scroll_position"` to the parameters of
  `test_a_row_under_the_mouse_loses_its_label_once_the_list_may_have_moved` (before 40, after 100); a new test that the
  label is kept with 40 and 40, None and None, and the key missing both times.
- Criterion 7: a new test on the 12-row list whose rows 7-12 repeat `SIX` except place 2 (another price): `SIX` at 40,
  then rows 7-12 with place 2 covered at 93: no label at place 2; and at 40: C's label kept there (the old rule's wrong
  label).
- Criterion 8: 40, then None with both scroll values the same: no remembered label.

Done when: these tests and the whole suite pass, `test_market_deals.py`'s existing tests unchanged in what they assert.

## Step 3. The Debugger shows the position

`leafpeek/plugins/debugger/main.py`, in `player_shop`: after `part = PART_SHOWN.get(...)`, add
`if (position := value.get("scroll_position")) is not None: part += f", scroll bar at {position} of 186"` (`is not None`,
not `isinstance(position, int)`: plan review 1, edit 6). 186 is
written here, not imported: the Debugger imports only `leafpeek.plugin` (`debugger/main.py:11`) and reads values, not
the readers' modules.

`tests/test_debugger.py`: criterion 9, a new parametrised test beside `test_a_player_shop_says_which_part_of_its_list_is_shown`
building `PlayerShop(..., first, last, position)` for (False, False, 93), (True, False, 0) and (False, False, None).

Done when: those pass and `test_with_everything_on_the_drawing_is_as_before` passes with `tests/fixtures/debugger/all-on.json`
unchanged (`git diff --stat tests/fixtures` empty).

## Step 4. Documentation Sync

The project's agent guide (`AGENTS.md`, `CLAUDE.md`) declares no documentation-sync entries, and `tcw work docs` reports
none; the documents this change makes stale are:
- `docs/capabilities/reading/player-shops/description.md`: after "or that this is not known (when anything covers the bar)",
  add that it also says where the bar's thumb is, in pixels down its track (0 to 186), or that this is not known.
- `docs/capabilities/reading/player-shops/tcw-capability.yaml` Gaps: replace "but not which rows of the list they are or
  how long it is" by adding that the thumb's position is given in pixels, which maps to rows only for a known length; a
  14-row list clicked on its track moved by pages of six with the thumb at 0, 93 and 186; how the wheel and the arrows move
  it is not recorded; a thumb between the ends was seen once, under the pointer.
- `player_shop.py`'s docstring (done in step 1).
- Not changed, checked: `docs/design.md` has no player-shop reader entry (its readers list, section 6.5, stops at NPC
  shops); `docs/plugins.md` does not list the player-shop value's keys; `README.md` says nothing about the scroll bar;
  `docs/capabilities/plugins/market-analyzer` and `docs/capabilities/tools/overlay` describe neither the rule for a covered
  row nor the Debugger's shop line.

Done when: `tcw validate` is clean and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Step 5. File the follow-up for keeping more labels

`tcw work new "Market Analyzer: keep a covered row's deal label while the scroll bar's thumb has not moved" --parent
leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price`, request on
stdin: when `scroll_position` is known and the same in the memory and now, skip the shift test, so runs of identical
rows keep the covered row's label; safe only if every scroll moves the thumb; needs a recording from the owner of a long
list moved one wheel step and one arrow click at a time (QA plan scenario 3 of this item), with the positions and rows
read at each step. Then `tcw work edit <new slug> --blocked-by <this item>`.

Done when: `tcw work show <new slug>` shows the request and the blocker.

## Verification (what the tests cannot check)

- That the game's thumb is drawn exactly as the template everywhere between the ends: only frame 305 shows one, under the
  pointer. QA scenario 1 checks it on the game (a position shown, not "part of the list unknown", with the pointer off the bar).
- How the wheel and the arrows move the list and the thumb: QA scenario 3 asks the owner for a recording; it decides the
  follow-up item, not this one.
- That no label is ever wrong after a scroll on the game: QA scenario 2.

## Changes after plan review 1

Made at the start of implement round 1, from the comment of 2026-12-10T14:53:28Z:
1. The spec's Cost paragraph says that while the pointer stays on the bar, None equals None in both rules and the shift
   test decides, as in Risks.
2. The spec says that the only recorded scroll (a click on the track) has the pointer on the bar, so the position is None
   before and after, and the stricter rule helps only with scrolls made with the pointer off the bar (the wheel), not
   recorded yet.
3. Criterion 4 also asserts that no other position fits frames 305 and 304.
4. Tests that pass without the change are labelled as guards against going backwards (criterion 4's shape check,
   criterion 6's keeping cases, criterion 9's None line).
5. Criterion 7 is built on a list whose next page repeats the remembered rows place for place except the covered one,
   so it shows a wrong label only the position catches.
6. The Debugger tests `position is not None`, not `isinstance(position, int)`.
7. QA scenario 2 gains a step that tests the change: a wheel scroll onto rows that repeat, or several wheel steps at once,
   with the pointer resting on a row.

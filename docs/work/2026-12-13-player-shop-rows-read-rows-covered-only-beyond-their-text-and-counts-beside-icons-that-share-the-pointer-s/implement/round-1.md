# Implement, round 1: steps 1 to 3 (Mac); step 4 left to the Windows session

On the Mac, branch `shop-rows` from `9278670`. Steps 1 to 3 are done. Step 4, the Windows check of criterion 8, is not
done here: it is the Windows session's (see the end). This is the first round; it answers no rejection.

## Step 1: the hand beside a count needs some of its body colours

1. **`leafpeek/builtin/slots.py`**
   - The comment on `HAND, HIDES` no longer says "Items have at most 14 there": the Lesser scroll's picture has 23 of the
     hand's colours there, all of them (204, 187, 170) or (204, 204, 187), and `HAND_BODY` tells them from the hand.
   - `HAND_BODY = 4`, with the measurements of spec Design 2 in its comment.
   - `_hand_hides(area)`: `hand_pixels(area) >= HIDES` and at least `HAND_BODY` pixels of `HAND[:4]`, counted after the same
     snapping to the hand's colours as `hand_pixels` in a browser's pictures.
   - `count`'s branch without a cooldown: `hidden = _hand_hides(after) or _partly_hidden(slot, pen)`. The cooldown branch,
     `hand_pixels`, `HIDES` and `inventory.py` are unchanged.
2. **`tests/test_shop_covers.py`** (new, no owner data):
   - `test_the_scroll_s_count_is_read` (criterion 5): row-0's slot reads 1 with the `windows` set. It fails on the code
     before this step (checked by putting the old `hidden =` line back: 1 failed).
   - `test_the_hand_hides_a_digit_s_place_wherever_it_could` (criterion 3): finds exactly 514 places, and `_hand_hides` is
     True at each.
   - `white_hand()`, `hand_fragment()` and `test_a_count_beside_a_scroll_is_never_read_short_under_the_hand` (criterion 3):
     8 cases, (Lesser, Intermediate) x ("11", "15") x (white hand, row-2's piece). Every case reads the count at many places
     (the white hand at 2,708 to 2,874 of 3,969 places; the piece at 596 to 696 of 1,034).

### The sweep read "15" short under the white hand: narrowed, not a change of rule

Written first and run against the change, as the plan says, the white-hand sweep read "15" as 1: at 5 places beside the
Lesser scroll, (x, y) = (5,6), (5,7), (5,8), (4,9), (5,9), and at 2 beside the Intermediate one, (5,6) and (4,9). "11"
never read short, and the real hand's piece from row-2 read nothing short. I stopped there and reported, as the plan says.

Measured with scratch scripts (`/private/tmp/claude-501/s/756149184907/scratchpad/diag15.py` and `diag_inv.py`):
- The rule before this item (20 or more of the hand's colours alone) reads "15" as 1 at exactly the same places.
- At the two places on the Intermediate picture, the next digit's place has only 16 and 17 pixels of the hand's colours,
  below `HIDES`, and 24 and 29 white ones. White is no colour of `HAND`, and it is the digits' own fill in their top rows.
  `HAND_BODY` is never asked there; the hand's white inside decides.
- On `tests/test_inventory.py`'s made-up picture, under the white-filled hand, 11, 14, 15, 17, 41, 42, 63, 79, 552 and 100
  each read short at 3 to 9 places, identically under both rules. With the hand's holes left see-through, as the existing
  sweeps use it, nothing reads short.

So it belongs to the separate item about the test hand's see-through inside, not to Design 2. The orchestrator decided to
narrow the sweep: for "15" under the white hand, each reading is None, the true count, or the same as the old rule's
(`SAME_AS_BEFORE`, `old_count` in the test); the "11" sweeps and the real-piece sweeps stay "None or the true count". The
spec's criterion 3 and Risks, and plan step 1.2, say this. The measurements are in a comment on
`2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`
(20261213T223005Z): the real hand is white there, so this is a real risk of a count read short, older than this item.

### Two departures, accepted by the orchestrator

- **The real hand's piece** keeps only its black, white and hand-coloured pixels, not "every pixel that is not the row's
  background". The piece's last row (crop row 35, columns 183 to 191) is the line under the row, which is not the hand.
  The spec's criterion 3 now says so.
- **Writing "11" or "15" over row-1's "8"** leaves the 8's pixels that lie outside the new digits' shapes. They are in the
  first 8 columns, before the place for a third digit. The test first asserts that the clean slot reads the count, and it
  does.

Step 1's tests (`tests/test_shop_covers.py tests/test_inventory.py tests/test_shop.py tests/test_cooldown.py
tests/test_windows_fonts.py tests/test_browser_recordings.py`): 153 passed. The whole suite: 2402 passed, 45 skipped
(Windows-only and live tests). Commit `8fa3643`.

## Step 2: a covered row's line reads when its own text shows it is complete

1. **`leafpeek/builtin/player_shop.py`**
   - `TEXT_GAP = 7`, with the measurement in its comment.
   - `_row_line(area, ink_colour, background, price)`, as spec Design 1: with no pixel of another colour, `_line` exactly
     as before; otherwise the cover's first column, one column further left when that column holds ink; None with no ink
     before it; `_text`, then `with_capital_i`; a price only when `PRICE.fullmatch`es, a name only when it ends in "..." or
     more than `TEXT_GAP` empty columns lie between its last ink and the edge.
   - `_row` reads both lines with `_row_line`. `_title`, `_seller`, `_line` and `_only` are unchanged.
   - The module docstring says how a covered line is still read.
2. **`tests/test_shop_covers.py`**
   - `test_each_covered_row_reads` (criterion 1): the six crops give exactly the six tuples of the spec. With `_row` put
     back on `_line`, rows 2 to 5 fail (4 failed), as expected.
   - `test_a_cover_that_could_hide_a_letter_is_refused` and `test_a_cover_after_the_text_is_read` (criterion 2), each for
     both font sets. Refused: a whole name with 0 to 7 empty columns before the cover; the cover on each column of "..." and
     right after its last dot; on each column of "mesos" and right after it; on each column of the letter after "Gold",
     "Gold Mo" and "Gold Moon Sho"; ink just left of the cover one empty column after the name; the whole line (None, not
     ""); "Gold Moon..Z" covered right after Z's first column. Read: 8 empty columns after a whole name, one after "..." and
     after a whole price, and the uncovered lines. Seen to fail: with `TEXT_GAP` set to 6, the 7-empty-column case reads;
     without leaving out the column before the cover, a "..." and a "mesos" cut right after their last ink read.
   - `test_real_covers_never_give_a_wrong_line` (criterion 2's sweep), for both font sets: names shortened as the game
     does (last ink at or before column 150 on Windows, 153 on the Mac), and five prices; covered from every column 2 to 160
     by a block, a block with a black outline 1 and 2 columns wide, and (for prices at every column, for names at every
     fourth) the white-filled hand at 14 heights. No wrong line; about 12,000 covered lines read per font set.

Step 2's tests (`tests/test_shop_covers.py tests/test_player_shop.py tests/test_windows_fonts.py
tests/test_market_analyzer.py`): 249 passed; `test_a_covered_row_is_not_read` passes unchanged. Commit `5644e43`, with
the documentation below.

## Step 3: the Mac reads as it does today

1. **The replay** (scratch, `/private/tmp/claude-501/s/756149184907/scratchpad/replay/`): every frame of
   `~/LeafPeekData/recordings` (6,841 frames, 1,393 with a player shop) through `analyse` with `player_shop`, `inventory`
   and `shop`, with the `crossover` set: once from a worktree of `9278670` (removed afterwards), once from the working tree
   with steps 1 and 2. It kept each player shop row and each of its two lines, every inventory slot's name and count, and
   the NPC shop's whole value. The data folder was only read.
   - **0 changed, 0 lost**: no row, line, count or NPC shop reading read before differs or is gone.
   - **0 counts newly read.**
   - **28 lines newly read, in 11 frames**, making **12 newly read rows**. 20 of the lines equal that row's line in a nearby
     frame where it reads without the change (frames 315 to 319, 625 and 627 of `m0-p2-dell-2-2026-12-03`, and frame 46 of
     `m0-p2-dell-2026-12-03`). The other 8 are in frames 305, 306 and 626, where the list had scrolled; I checked the 7 rows
     they complete by eye on an enlarged crop of the rows alone (viewed, then deleted), and each matches the picture.
2. **`tests/test_player_shop.py`** (owner_data): `frame(name, number)` beside `capture`, and
   `test_rows_covered_beyond_their_text_read`, for frames 305, 306 and 626, with the seven rows of spec criterion 7 in full.
   The replay found exactly these rows in those frames. On the code before step 1 these rows are None (read from a worktree
   of `9278670`), so the test fails there. It looks at no seller or title.

## Tests

The whole suite after step 3, run just now: 2417 passed, 45 skipped (the skips are tests that need Windows or `LEAFPEEK_LIVE=1`;
the owner_data tests ran). `tcw validate`: 0 errors. `leafpeek check-rules leafpeek/` with `PYTHONPATH` set to this worktree:
"No forbidden names found".

## Records and documents changed

- `docs/capabilities/reading/player-shops/description.md`: a row's line that something covers is read when the cover
  begins only where its text can no longer be ("...", a whole price, 8 or more empty columns after a whole name); the title
  and seller as before.
- `docs/capabilities/reading/player-shops/tcw-capability.yaml`, `Gaps`: a cover of the background's colour over a row's
  end, and the one-column outline assumption, as the plan words them.
- `leafpeek/builtin/player_shop.py` docstring and `leafpeek/builtin/slots.py` comments.
- Spec criterion 3 and Risks, and plan step 1.2: the narrowing above.
- A comment on the see-through-hand item.
- Documentation sync: `docs/design.md` checked; section 6.5 has no player shop entry and the inventory's "a count that the
  mouse hides in part is not read" stays true. `README.md` and `docs/recordings.md` are not affected. `reading/inventory`
  and `reading/shops` keep their wording, as the spec says.

## What the plan or spec got wrong

- **Criterion 3's white-hand sweep** asked for "None or the true count", which the white-filled test hand cannot give with
  any rule this item could choose without changing `HIDES` itself: it reads short at the same places with the old rule.
  Narrowed as above, by the orchestrator's decision.
- **The real hand's piece** "pixels that are not the row's background" took in the line under the row; only the hand's own
  colours are kept.
- **The sweep's size.** The plan asked for 60 random names and every name holding "." or "1 " (69 of them). That ran 132
  and 127 seconds for the two font sets, with no wrong value (run once, as a check). To keep it near the plan's 30 seconds,
  as the plan allows by trimming the sample and not the covers, the test draws 15 random names and 15 of those 69 (fixed
  seeds) plus "Gold Moon Shoes", and remembers `_text`'s answer for an ink it has already read (it depends on nothing
  else). It takes about 17 seconds a font set.
- **The "..Z" case** does not reach the "..." danger it was written for: in both font sets the two dots of "Gold Moon.."
  are followed by Z's first column after only one empty column, where the dots of "..." have two. So the cut text cannot
  read as "...", whatever the cover. The case stays, and gives None.
- **Frame count.** The spec says 28 newly read lines "in 12 frames"; the replay finds the same 28 lines in 11 frames.
- `leafpeek check-rules leafpeek/` run as the installed command from the worktree without `PYTHONPATH` reports
  `leafpeek/tools/rules.py` itself (the installed copy recognises only the main checkout's `rules.py`); with `PYTHONPATH`
  set to the worktree it passes. Nothing in this item changes that file.

## Left for the Windows session: plan step 4 (criterion 8)

On the Windows PC, after pulling this branch (once merged):
1. `.venv\Scripts\pytest`: it must pass, apart from tests already known to fail on Windows for other items.
2. With the `windows` set, read `shop-now-164558` (`.venv\Scripts\leafpeek read` or a scratch script): rows 0 and 2 to 5
   read as the crops do in criterion 1.
3. When the owner has taken `tasks/shop-row-covers.yaml`'s six captures, read each capture's player shop and inventory
   with this item's code and with the code before step 1 (a worktree of `9278670`), and check each by eye against the
   picture: captures 1 and 3 read where the cover is past the text (None where closer, as expected); captures 2 and 4 are
   None where covered over the text; in captures 5 and 6 the count under the fingertip or the lower hand is None, never its
   first digit alone. A count read short both before and after goes to the see-through-hand item, not back to this one.
4. Write the results as a comment on this item; delete `tasks/shop-row-covers.yaml` in that commit, and the task's folder
   in the data folder after docs/recordings.md's checks.

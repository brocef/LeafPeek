# Spec: in-stock rows of Auto HP and Auto MP Potion Skill are not read

## Capability changes

- **Changed:** `reading/player-shops`, `reading/shops` and `reading/inventory`. They share one count reader (`slots.count`), so
  the fix reaches all three.
  - Their shared gap sentence ("caught only by the colours of the hand beside the count") gains this: only hand-coloured
    pixels that touch nothing but the hand's own colours, black or white count.
- No new capability and no taxonomy change.

## Problem

All five crops in `tests/fixtures/windows/in-stock-rows/` were read with the `windows` font set. They were halved as the engine
halves a 2× interface (`engine/analysis.py:174`, `pixels[::2, ::2]`) and placed in a window.

**What reads and what fails.**
- **Names and prices read on every row**, in stock and sold: "Auto HP Potion Skill" and "Auto MP Potion Skill", each "1 for
  119,998 mesos".
  - So the row finder, the name reader, the price reader, the colour check for sold or in stock and the `windows` font set
    all work.
  - The in-stock text is black on the light row (`FOR_SALE`, `player_shop.py:123`). The sold text is grey (`SOLD`).
- **Only the count fails.** `slots.count` returns None for every in-stock row, so `_row` returns None
  (`player_shop.py:470-472`).
  - A sold row skips the count (count 0), which is why every sold row reads.

**The "1" on the icon.**
- It is the ordinary count: light fill with a black outline, at the slot's lower left, reaching over the icon's frame. It is
  not a dark "1".
- Lined up (see below), it matches the count font's "1" exactly at pen 0, as the "1" does in `row-bazlud.png`.

**The crops are one column off.**
- All 39 row crops already in `tests/fixtures`, Mac and Windows, have the slot/text boundary column (`f7f6f5` in stock,
  `fdfdfc` sold) at row columns 35-36.
- All five new crops have it at columns 34-35, so they were cut one interface column right of `ROW_PLACE`.
  - The game draws the window as one piece from its corner, so the reader saw them one column further left than cut: crop
    column 0 is window column 6.
- As cut, no digit fits at pen 0. Lined up, the "1" is found.
- The README's "x 760" is therefore off by 2 screen pixels. The recording itself is on the Windows PC, so the Mac cannot check
  this. QA scenario 1 checks it on the recording.

**The cause: `slots.hand_hides` at `slots.py:235`.**
- After the "1", `count` looks at the place for a further digit (11 rows by 8 columns, `slots.py:228`). `hand_hides(after)`
  (`slots.py:177-185`) answers yes there.
- That place holds exactly 20 pixels of (255, 255, 221), as blue, green, red. That is `HAND_CREAMS[0]`, the hand's lightest
  cream, and here it is the icon's light cyan background.
  - 20 is `HIDES`, the bar for "the hand hides a digit".
  - All 20 are of `HAND[:4]`, so the `HAND_BODY` check (4) passes as well.
- The pointer search (`pointer.hand_over`) finds no hand there. It is the colour fallback, kept for covers that are no
  recorded form of the hand, that refuses the count.
- Measured on both single-row crops: 20 hand-coloured pixels, every one (255, 255, 221).

**Colour counts cannot tell this icon from the hand.**
- Every hand form was pasted at every place, as `test_the_hand_hides_a_digit_s_place_wherever_it_could` does.
- The real hand also shows exactly 20 pixels of (255, 255, 221) alone in a digit's place. For example, the `leaning` form at
  5 places and `pointing` at 1.
- So no rule on colours or their numbers can separate the two.

**What does separate them.**
- In all nine hand pictures (`leafpeek/builtin/templates/pointer-hand/`), no pixel of the hand's colours touches anything but
  black, white, the hand's creams and shades, or another of its own pixels. The pictures have no partly see-through pixels:
  alpha is only 0 or 255.
  - That holds for the two forms with the mouse picture too, whose greys and reds are kept apart from the creams by black.
- The icon's cream touches its own yellows and oranges (`ffdd77`, `ffcc55`, `ffaa44`).
  - Counting only hand-coloured pixels whose four neighbours are all black, white or hand colours keeps 13 of the icon's 20.
    13 is under `HIDES`.
  - The same rule keeps every pixel of every hand form at every place.

**Other in-stock rows.**
- All 20 in-stock Windows row crops already in the tests read their count at pen 0 today: 14 `row-*.png` and the 6 in `shop-covers/`.
- So in-stock rows at this size are not broken in general. The rows that fail are those whose picture puts 20 or more
  pixels of the hand's colours, 4 of them of `HAND[:4]`, in the place after the last digit.
  - This is not specific to 2560×1440 or to player shops. The inventory and the NPC shop share `slots.count`.

**The sweep.**
- `hand_hides` has two callers: `count` (`slots.py:235`) and `in_plain_view` (`slots.py:196`, used for `covered` by
  `shop_rows.py:67`).
- `hand_pixels` alone, without the rule, is used by `learning.py:236,254`, `inventory.py:82` and the cooldown branch of
  `count` (`slots.py:232`).
- The owner's Mac recordings are not on this Mac, so the sweep covers the repository's fixtures and tests only.

## Goals

1. The in-stock rows in these crops read, lined up as the reader sees them:
   - thumb 124: 6 of 6;
   - thumb 62: 6 of 6;
   - thumb 0: still 6 of 6.
2. A hand-coloured pixel is taken for the hand only when its four neighbours are all black, white or one of the hand's
   colours. This applies in the game's own pictures.
3. Every count the tests read today still reads the same, and every place where a hand form hides a digit is still refused.
   - Corrected after review round 1: one other reading changes. Slot 11 of ten Windows inventory crops
     (`tests/fixtures/windows/covered/`, inv-t1 to t11, no t7) now has `covered` false, where it had None.
   - This is right. The slot holds a red potion with a count of 2, and nothing covers it (checked by eye on the enlarged
     crops). Its potion has 52 pixels of the hand's colours, and only 14 of them are beside black, white or the hand's own
     colours, so `in_plain_view` no longer takes it for the hand.
   - `crops.json` now records false for that slot. No other reading in those crops changes.

## Non-goals

- **Pictures from a browser.** `hand_hides` there compares near colours (`snapped`, `NEAR_HAND` 12), and the doubling blurs
  the hand's outline into its creams. So the neighbour rule cannot be carried over as it is.
  - Such rows may stay unread from a browser. That is worth an item of its own, to be measured on Chrome's pictures.
- `hand_pixels`, its other callers, and the cooldown branch.
- Changing `HIDES` or `HAND_BODY`.
- Recutting the crops. They stay as they are; the README is corrected and the tests place them one column right.
- Reading the "1" over the icon as anything but the bundles in stock (item `2026-12-19-player-shops-the-number-on-a-row-s-picture-may-be-items-...`).

## Design

- **The rule, in `slots`:**
  - Add `BESIDE_HAND`: `HAND`, `HAND_SHADES`, black and white.
  - Add a helper that marks the pixels of `HAND` whose four neighbours inside the area all have a colour of `BESIDE_HAND`. A
    neighbour outside the area cannot be seen, so it counts as allowed.
  - In the game's own pictures, `hand_hides` counts only those pixels for `HIDES` and for `HAND_BODY`. The browser branch is
    unchanged.
  - The comment states the measurement it rests on.
- **Where it applies:** `count` and `in_plain_view`, through `hand_hides`, in every reader that uses them. A real hand is
  unchanged, since none of its pixels is dropped.
- **Tests:** a new file, `tests/test_shop_in_stock_rows.py`.
  - The crops are placed at window x `ROW_PLACE[0] + 1` and read with `player_shop.read_window` (the `windows` set).
  - A check that, placed so, the crops' slot/text boundary falls where it does for the existing Windows row crops.
  - A check that every hand picture's colours touch only `BESIDE_HAND` or transparency. A form recorded later that breaks
    this then fails.
- **Docs:** the README's placement, `docs/design.md` line 862 ("colour checks catch other covers"), and the three
  capabilities' shared gap sentence.

## Acceptance criteria

1. With the `windows` font set, `read_window` on each list crop placed at x 6 gives six rows. For each row it gives this name,
   ID, count, bundle size, price and sold flag:
   - **thumb 124:** Auto HP (5190000), Auto MP (5190001), alternating, three of each, count 1, 1 for 119,998, in stock;
   - **thumb 62:** the same for rows 1-5; row 6 is Auto MP, sold, count 0;
   - **thumb 0:** Snowy Christmas Label Ring (1112161) twice at 274,998, then HP, MP, HP, MP, all sold.

   The two single-row crops read Auto HP and Auto MP, count 1.
2. The criterion 1 tests for thumb 124, thumb 62 and the two single rows fail on the branch's code before the fix, and pass
   after it.
3. `slots.hand_hides` is False on the lined-up Auto HP slot's place after its "1". It is still True wherever
   `test_the_hand_hides_a_digit_s_place_wherever_it_could` asserts it, with the same `HIDING` numbers.
4. In every picture in `leafpeek/builtin/templates/pointer-hand/`, no opaque pixel of `HAND` has a 4-neighbour that is
   transparent or outside `BESIDE_HAND`. This is checked by a test.
5. These pass, in the worktree:
   - `tests/test_player_shop.py`, `test_player_shop_browser.py`, `test_player_shop_capital_i.py`;
   - `test_shop_covers.py`, `test_shop.py`, `test_shop_row_covered.py`, `test_shop_selected_row.py`,
     `test_shop_shortened.py`, `test_shop_capital_i.py`, `test_shop_recording.py`;
   - `test_inventory.py` and `test_learning.py`;
   - the new file.
6. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` passes. Nothing changes under `leafpeek/platform/` or in the
   dependencies.

## Risks

- **A cover with no recorded form**, such as something drawn right against the hand's creams, loses the hand pixels at that
  border. Fewer pixels then count, and a count could read short where it was refused before.
  - Every recorded form, the mouse ones included, keeps black between its creams and anything else, so this needs a form
    never seen.
- **The crops' placement is inferred** from the boundary column, not from the recording. If the reader really saw them as cut,
  the "1" would not be found at pen 0, and the fix would not be enough.
  - QA scenario 1, on the recording itself, settles it.
- **The rule makes `in_plain_view` slightly laxer** for pictures whose hand-coloured pixels all touch other colours. Their rows
  can then be "in plain view" where they were "not certain". That is still only for rows that could not be read.

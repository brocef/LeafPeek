# Spec: the labels beside a shop's rows stay over a description, and an unknown row gets a "?"

## Capability changes

- **Changed:** `plugins/market-analyzer`. No new taxonomy term.

## Problem

While the player holds the mouse on a row, the item's description opens over the rows below it. The labels beside those rows then went or got shorter (`_boxes` and `_beside_row` in `leafpeek/plugins/market_analyzer/main.py`, before this change). A row that was never read had nothing beside it.

That was a decision of ours. The owner's wish of 25 December replaces it.

## Goals

1. An open description removes and shortens no label.
2. A row that is surely there and not known has a `?` until it reads.

## Non-goals

- **Which covered rows are remembered** stays as it is. It belongs to `2026-12-24-on-the-game-s-overlay-the-market-analyzer-keeps-the-labels-of-rows-that-something-covers-if-a-count-speaks`. See "Open decisions".
- Moving, shrinking or fading labels over a description.
- The web page.

## Design

### Labels over a description

The labels stand in their usual places. They still keep off the lines of what a scrolled piece costs to make, and nothing is drawn while the "To sell" dialog is open in the own shop.

### When a "?" stands there

A covered place past the list's end looks to the reader just like a covered row. So a row counts as there (`_there`) only when one of these holds:

- the scroll bar says that the list goes on below, since then all six places are filled;
- a row further down is read or remembered, here or on the web page, since a list has no gaps;
- the place is in plain view and does not read. An empty place in plain view ends the list for the reader.

Otherwise nothing is drawn.

| Case | What stands there |
|---|---|
| The item is known, too few seen sold | `-` and the prices, as before |
| Only the name or only the price of the row reads | `?`, since the reader gives no row |
| The seller does not read | `?` by the same rule. Nothing old is shown there, as before |
| The records cannot be read, the item is known | the row's own price, as before |

**It cannot be taken for `-`:** it stands alone, where `-` has a price beside it unless Values are off.

**Which switch hides it:** it stands in place of the percent and the prices, which nearly every row has. So it goes only when both Deals and Values are off. Own prices and Checks do not matter, since most rows have neither.

### Does it flicker?

Yes, without a wait. In the Mac recording of a four-page shop (479 pictures, 8 a second) rows went unknown 24 times: 7 times for a quarter of a second or less, and 17 times for 0.75 to 6 seconds.

So the `?` comes after 0.3 seconds (`NOT_KNOWN_AFTER`). A page turned under a resting mouse does not begin the wait anew.

### Does LeafPeek read its own labels?

No. Each way of taking pictures gives the game's window alone:

| Way | Why the overlay is not in it |
|---|---|
| Mac | `SCContentFilter` with `initWithDesktopIndependentWindow_`: one window, whatever lies over it (`leafpeek/platform/mac/capture.py`) |
| Windows | `create_for_window` with the game's window (`leafpeek/platform/win/wgc.py`) |
| Browser, a window shared | The browser takes that window alone |
| Browser, a whole screen or a tab shared | It could hold the overlay, but then nothing is drawn on the game (`NOTICES` in `leafpeek/host/placing.py`) |

This was read in the code, not tried again with a label over a description.

### What the labels hide

Counted on stored pictures with a description of equipment open, with the labels where they are drawn now. The first number is of pictures, the one in brackets of different hovers.

| Something is hidden of | 1366 x 768, Mac | 2560 x 1440, Chrome on Windows |
|---|---|---|
| all | 152 (8) | 143 (58) |
| the name, with its (+N) | 34 (5) | 50 (29) |
| the requirements | 97 (6) | 83 (38) |
| the stats or the enhancements left | 1 (1) | 29 (11) |

- **They can hide numbers that a buyer needs.** With the mouse near a row's right end, `Weapon Def.: +84 (83 +1)` was half hidden. With the mouse further left, the stats stand left of the labels.
- LeafPeek itself loses nothing. It reads the stats as before.
- Of another item than equipment, mostly its name or a line of its text is hidden.

**The smallest cure,** not built: while a description is open, the labels stand at the right end of the shop's window. Over the same pictures the Mac's then hide no stats and no requirements. On Windows 21 pictures with hidden stats are left. In 20 of them the description stands at the right of the window; in one the mouse was at the row's right end. The labels would jump when a description opens. See-through backing does not help, since two texts then lie on each other.

### What went

- `_boxes` and `_no_maker`, with the box's measures `MAKER`, `FOOT`, `EQUIPMENT_BOX` and `ITEM_BOX`.
- `_all_covered` was their other user. It asks whether the description begins above the third row, and now goes by the place of its name alone. On the 967 stored pictures played for this item as many rows were remembered as before. With the line naming a piece's maker and the mouse on the last three pixels of the first row it now says no.

### Tests of the old rule

**Removed,** all in `tests/test_market_checks.py`:

- `test_an_unread_row_where_the_mouse_would_be_with_the_maker_s_line_hides_the_labels`
- `test_no_mark_lies_on_an_open_description`
- `test_a_box_without_a_name_is_taken_with_the_line_of_its_maker`
- `test_a_box_with_the_line_of_its_maker_hides_no_more_than_it_covers`
- `test_where_the_line_of_the_maker_cannot_be_ruled_out_the_box_is_taken_with_it`
- `test_the_worn_item_s_box_beside_it_begins_as_high`

**Turned round,** and named anew:

| File | Was | Is |
|---|---|---|
| `test_market_checks.py` | `test_the_row_under_the_mouse_keeps_its_labels_since_the_box_is_below_the_mouse` | `test_every_row_keeps_its_labels_wherever_the_mouse_is` |
| | `test_the_first_row_keeps_its_labels_too_though_no_row_is_read_then` | `test_all_rows_keep_their_labels_with_the_mouse_on_the_first_one_though_none_is_read_then` |
| `test_market_row_values.py` | `test_no_values_or_own_price_on_a_description` | `test_the_values_and_the_own_price_stay_over_a_description` |
| | `test_the_own_shop_s_values_keep_clear_of_a_description` | `test_the_own_shop_s_values_stay_over_a_description` |
| | `test_a_sold_row_s_label_gives_way_to_a_description` | `test_a_sold_row_s_label_stays_over_a_description` |
| `test_market_two_values.py` | `test_the_sign_for_too_few_sales_does_not_lie_on_a_description` | `test_the_sign_for_too_few_sales_stays_over_a_description` |
| | `test_the_hovered_row_of_the_own_shop_keeps_what_the_description_leaves_free` | `test_every_row_of_the_own_shop_keeps_its_words_wherever_the_mouse_is` |
| | `test_the_mark_of_equipment_is_there_or_gone_with_its_row_under_a_description` | `test_the_mark_of_equipment_stays_with_its_row_under_a_description` |

**Changed, with the same name:**

- `test_market_groups.py`: `test_the_hovered_piece_of_the_own_shop_keeps_its_name_beside_its_listed_value` and `test_the_hovered_row_says_at_once_what_the_hover_was_good_for` expect all words at each height of the mouse. `test_a_percent_never_stands_alone_above_the_price_of_the_clean_average_piece` is about the lines of the cost to make.
- `test_market_unread_seller.py`: `test_rows_of_the_first_shop_never_stand_beside_the_second` allows a `?` beside a covered row.
- `test_market_row_values.py`: `test_no_values_on_the_verdict_below_a_description` has the lines below the description, where they meet labels.
- `test_market_scroll_overlay.py`: `test_the_lines_do_not_touch_the_description_s_box` has the box's width from the reader.
- `test_market_deals.py`: the drawings kept in `tests/data/market-drawings.json` were made anew. Six of them gained a `-` over a description, and nothing else changed.

## Acceptance criteria

Each has a test in `tests/test_market_labels_stay.py`.

1. With the mouse on any of the six rows, in the own shop and in another's, every label stands where it stands without a description, word for word. Also where the description's name or stats do not read.
2. A row never read has `?` until it reads.
3. A remembered row keeps its labels.
4. `?` stands only where a row surely is: not past the list's end, not beside an empty place, not where nothing tells.
5. A row unknown for less than 0.3 seconds has no `?`.
6. `?` goes only with both Deals and Values off.
7. It stands in the own shop and in one whose seller does not read, and never on the "To sell" dialog.
8. It stands on the middle of its row, inside the shop's window.
9. It keeps off the lines of the cost to make.

## Open decisions

1. **Rows that the web page still knows.** The overlay forgets covered rows after one picture in which the scroll bar does not read, and the page does not. In the Mac recording all 476 places that were there and unknown were known to the page. In Chrome's pictures it was 66 of 163.
   So today the owner sees `?` for items that LeafPeek has read a moment before. Taking the page's rows (`RememberedShop`) for the labels leaves no `?` at all in the Mac recording, and 36 in place of 79 in Chrome's. It is a small change. It is not built here, since the labels have no sign that says "from before", which is the question of the item of 24 December.
2. **The place of the labels over a description,** above.

## Risks

- A label over a description can annoy a player who reads the description. The Overlay's switches hide the labels, but not only then.
- The own shop's "To sell" dialog is known by three covered rows. With fewer, a `?` can lie on it, as remembered labels could before.

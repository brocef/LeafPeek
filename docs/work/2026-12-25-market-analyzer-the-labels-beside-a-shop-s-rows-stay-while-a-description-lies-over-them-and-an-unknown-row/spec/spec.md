# Spec: the labels beside a shop's rows stay over a description, and an unknown row gets a "?"

## Capability changes

- **Changed:** `plugins/market-analyzer`. No new taxonomy term.

## Problem

While the player holds the mouse on a row, the item's description opens over the rows below it. The labels beside those rows then went or got shorter (`_boxes` and `_beside_row` in `leafpeek/plugins/market_analyzer/main.py`, before this change). A row that was never read had nothing beside it.

That was a decision of ours. The owner's wish of 25 December replaces it.

## Goals

1. An open description removes and shortens no label.
2. A row that is surely there and not known has a `?` until it reads.
3. A row that LeafPeek read before, and that surely still stands there, is known (round 2).

## Non-goals

- Changing what the overlay's own memory (`covered.remember`) or the web page's (`RememberedShop`) keeps, but for what round 3 mends (below).
- Moving, shrinking or fading labels over a description.
- The web page.

## Design

### Labels over a description

The labels stand in their usual places. They still keep off the lines of what a scrolled piece costs to make, and nothing is drawn while the "To sell" dialog is open in the own shop.

### When a "?" stands there

A covered place past the list's end looks to the reader just like a covered row. So a row counts as there (`_there`) only when one of these holds:

- the scroll bar says that the list goes on below, since then all six places are filled;
- a row further down is read or remembered, here or on the web page, since a list has no gaps. The web page's rows count only while the scroll bar and the seller read, since they can be of another page or shop otherwise (round 3);
- the mouse is surely on it, or on a row further down, and the item's description is open (round 3);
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

### Rows that the web page still knows (round 2)

The overlay's own memory forgets a covered row after one picture in which the scroll bar does not read. The web page's memory does not. So round 1 showed `?` beside rows read a moment before.

Now such a place has the labels of the page's row (`_from_page`), at once, without the wait of the `?`. A price beside a wrong row is worse than a `?`, so all of these must hold:

- the seller is known;
- a row reads in this picture, or an open description explains why none does (`_description_over_all`, split off from `_all_covered`);
- the scroll bar reads whole in this picture and names the page on which the row is remembered;
- the bar read too when the row was read (`RememberedRow.by_bar`, new). Else only the rows beside it said which page that was, and a page not seen before can look alike;
- nothing says that the page or the shop was perhaps left since (`left`).

**For the labels alone.** What is stored, checked or compared, and the verdict, never come from such a row. Its check and price group are those of the slot where it is remembered.

**It counts in the shop's line of deals.** That line counts the percents that stand beside the rows. Else it would fall from 6 to 4 while six stand there.

### A row taken out or put in while it is covered (round 3)

All rows below such a place move, and their labels would then stand beside the wrong rows. An open description can show it. Where the name of the item under the mouse is surely not that of the row remembered there, the labels of that row and of those below it go, and `?` stands there until they read. A covered row just above the mouse goes too, since it can be the one that was taken out.

`RememberedShop` finds this out, for the web page and the labels alike (`moved_from`), and the plugin takes the same rows from the overlay's own memory. The page then forgets every other page too, as it does when a row reads otherwise.

**Only what is certain counts.** A right label that goes is a fault too. So nothing goes unless:

- the scroll bar, or the rows, say for certain which page it is;
- the mouse is on one row for certain: by the pointer's hand, or by the description's box where both points that it allows are on one row;
- the name is one that the tables have, and neither name is the beginning of the other. A name that the shop shortens is such a beginning. The number and the gender, as in `(+1)` and `(F)`, are read apart from the name;
- the description is not left over from the page before. A page turned under the mouse leaves the old one for a moment. So one that was open over another page never counts. One that is first seen in the first picture of a page, or while the page was not known, counts from the second picture on;
- the rows well above it read, or are in plain view without reading, as one whose shortened name several items have (round 4). Else another window of the game may lie there;
- where the description is at the edge of the picture, the same item and the same row came in two different pictures running (round 4). There the reader takes any hand near the box, so the hand can be on the next row while the box is still of the row before.

At the picture's edge the item under the mouse also brings rows back only by its second picture (round 4). Else a page turned unseen, with an item of the old page in another row, could bring the old page's rows back for a picture. Away from the edge the hand must be at its fixed distance from the box, so one picture is enough.

### Known limits: what is not noticed

In these cases a label can stand beside a wrong row until that row, or one that moved with it, reads:

- a row taken out or put in further down than the mouse, or while no description is open;
- a row in whose place an item of the same name now stands, or one whose name begins like it;
- a description whose name does not read, or is not in the tables, or a mouse whose row is not certain, as often in a browser's pictures, where the pointer's hand is not found;
- at the edge of the picture, a change that the description shows is noticed one picture later than elsewhere (round 4);
- a row that sold while it was covered: it keeps the labels of a row for sale.

The other way round, right labels go in these cases:

- the player turned the page and turned it back between two pictures, and the other page's description was still open;
- the mouse is on an item in another window of the game that lies over the first two rows. No row well above the mouse can be checked there, so that item is taken for the row's, and the labels go from the first row on until the rows read.

### Two pictures without the scroll bar (round 3)

`covered.remember` took two pictures in a row without the scroll bar for the same place of the list, against its own text. A page turned between them, with an alike row, gave wrong labels. With `unknown_differs` it now wants the bar read in both. In the stored pictures this costs no label: none of the 1169 rested on it.

### What the stored pictures say

All pictures in the data folder were searched. 2374 show a player's shop; they were played in order through round 1 and round 2.

| | Round 1 | Round 2 |
|---|---|---|
| places with a `?` | 526, in 190 pictures | 74, in 48 pictures |
| covered places with labels from the page's memory | 0 | 505 |

- **Of the 505, none is wrong.** 440 read the same just before and just after. For 65 the place never read again on that page. All 65 were looked at, and what is still in sight of the row agrees each time.
- **The 74 that are left:** 36 rows were never read, 30 are of a page left since, and for 8 the scroll bar does not read.

**After round 3** all 1169 labels beside covered places are the same, and so are the 505 from the page's memory (473 on the Mac, 32 on Windows). None goes. In 361 pictures the mouse was certainly on a row that is read or remembered, and the description's name read. In 358 of them the names agreed. In the other 3 the page had just been turned with the old description still open, and the row itself read.

Of the 74 places with `?`, 69 are left. The other 5 are one row of the Mac recording, in 5 pictures without the scroll bar: nothing stands there now, since without the bar it can be the list's last, shorter page.

### Made-up shops, before and after round 3

Shops from the stored pictures, with the covers of real pictures, half a minute each, 1, 2 or 4 pictures a second: 1440 runs, 84,659 pictures. Rows are taken out, put in and added, pages are turned and shops changed far more often than in play.

| Labels beside covered rows | Main | Round 2 | Round 3 |
|---|---|---|---|
| right | 7,145 | 81,465 | 79,983 |
| wrong | 154 | 6,819 | 3,012 |
| `?` where no row is | none drawn | 128 | 23 |

| Wrong, by what happens | Round 2 | Round 3 |
|---|---|---|
| a row taken out | 3,166 | 1,722 |
| a row put in | 1,834 | 980 |
| rows added at the end | 1,323 | 92 |
| all mixed | 496 | 218 |
| pages turned, shop after shop, the bar covered | 0 | 0 |

- **How long a wrong label stands:** 1,302 times before, 679 now. Half of them stand for 2 to 2.5 seconds or less (3 before), and the longest for 23 seconds, as before.
- **What is still wrong:** nearly all, 93 of 100, lie below the mouse while the row under the mouse did not change. The others are the limits above.
- **Right labels lost:** 1,482. 1,020 of them had the scroll bar unread twice. 163 went after a real change, where an alike row had moved into the place. **299 went for a false contradiction,** 0.4 of 100: a page turned and turned back between two pictures. To wait for a second picture would save them, and left about a quarter more wrong labels in 960 of the runs. A price beside a wrong row is worse than a `?`, so one picture is enough.

The reviewer's own made-up shops, with alike rows and page turns and no row taken out: 30 wrong labels of 69,775 before, none of 59,071 now.

**After round 4** all of this is the same: every label, every `?` and every remembered row in the stored pictures, and the counts of the made-up shops, played again for a third of the runs. A further run has every description at the picture's edge, and the box one row behind the hand 143 times, with no row taken out: 10,860 right labels after round 4, 9,615 before, and none wrong in either.

### The item of 24 December

`2026-12-24-on-the-game-s-overlay-the-market-analyzer-keeps-the-labels-of-rows-that-something-covers-if-a-count-speaks` is done by this. Of 1327 covered places whose row the web page knows, 664 had their labels before and 1169 have them now. The other 158 are meant:

- 72 lie under the game's window that asks for a price;
- 50 are of a page left since;
- 36 have the scroll bar unread. 35 of them read the same before and after, but nothing in the picture itself proves the page. The labels go there, and `?` comes after its 0.3 seconds, or nothing where the list can end above (round 3).

Its two questions: an old label looks like a new one, since only certain rows are taken; and a label may lie over a description, as the owner said on 25 December.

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
- `_all_covered` was their other user. It asks whether the description begins above the third row, and now goes by the place of its name alone. On the 967 stored pictures played for this item as many rows were remembered as before. With the line naming a piece's maker and the mouse on the last three pixels of the first row it said no, and all six labels went. Since round 3 it says yes there again, as before this item.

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

- `test_market_remembered.py`: `test_what_is_stored_and_what_is_drawn_on_the_game_never_come_from_a_remembered_row` is now `test_nothing_but_a_label_comes_from_a_remembered_row`.
- `test_market_groups.py`: `test_the_hovered_piece_of_the_own_shop_keeps_its_name_beside_its_listed_value` and `test_the_hovered_row_says_at_once_what_the_hover_was_good_for` expect all words at each height of the mouse. `test_a_percent_never_stands_alone_above_the_price_of_the_clean_average_piece` is about the lines of the cost to make.
- `test_market_unread_seller.py`: `test_rows_of_the_first_shop_never_stand_beside_the_second` allows a `?` beside a covered row.
- `test_market_row_values.py`: `test_no_values_on_the_verdict_below_a_description` has the lines below the description, where they meet labels.
- `test_market_scroll_overlay.py`: `test_the_lines_do_not_touch_the_description_s_box` has the box's width from the reader.
- `test_market_deals.py`: the drawings kept in `tests/data/market-drawings.json` were made anew. Six of them gained a `-` over a description, and nothing else changed.

**Changed in round 3:** the shops of `test_market_row_values.py`, `test_market_own_price.py`, `test_market_second_shop.py` and `test_market_deals.py` that cover a row now give the scroll bar, as the reader does. `test_a_row_under_the_mouse_keeps_its_label_while_the_scroll_position_is_the_same` is now `test_a_row_under_the_mouse_keeps_its_label_only_while_the_scroll_position_is_read`.

**Changed in round 4:** `test_a_scroll_the_scroll_bar_does_not_show_withholds_the_covered_row_s_label` and `test_nothing_read_both_now_and_before_keeps_no_label` in `test_market_deals.py` have a scroll bar that reads, so that they test their own rule again. In `test_remembered.py` a description at the picture's edge no longer brings rows back in its first picture.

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
10. One picture without the scroll bar takes no label away once the bar reads again. The labels are those of the row as it was last read.
11. No label comes from the page's memory while the scroll bar does not read or names another place.
12. None of a page or a shop that was perhaps left: `?` instead.
13. None of a row that was read only while the scroll bar did not.
14. A deal that stays beside its row counts in the shop's line.
15. The check is that of the slot where the row is remembered.
16. The verdict takes no price from the page's memory. `tests/test_market_remembered.py` shows the same for all that is stored.
17. Where the open description names another item than the row remembered under the mouse, that row and those below it have no labels, but `?` where a row surely is, whichever memory they came from. Nothing brings them back but reading them.
18. No label goes for a description that reads in part or not, whose row is not certain, or that is left over from another page. At the picture's edge none goes for one picture alone (round 4).
19. With the mouse at any height of the first row all labels stay, with a line naming the maker or without.
20. No `?` past the list's end by the rows of a page or a shop that is not certain.
21. Two pictures without the scroll bar keep no covered row.

`tests/test_remembered.py` holds the helper to 17, 18 and 20.

## Open decisions

1. **The place of the labels over a description,** above.

## Risks

- A label over a description can annoy a player who reads the description. The Overlay's switches hide the labels, but not only then.
- The own shop's "To sell" dialog is known by three covered rows. With fewer, a `?` can lie on it, as remembered labels could before.

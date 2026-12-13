# Spec: Player shop rows: read rows covered only beyond their text, and counts beside icons that share the pointer's colours

Written by the Mac session on 2026-12-13. Sources:
- the six row crops in `tests/fixtures/windows/shop-covers/` (Windows, read with the `windows` font set);
- every frame of the owner's recordings and captures on the Mac (`~/LeafPeekData/recordings`, read with the `crossover` set);
- the item table and both font sets, drawn into memory.

The probes were scratch scripts outside the repository. They printed readings and measurements only, never a picture or
another player's text.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/player-shops`. Its description says "A row ... that anything covers is left
  unread". It becomes: a row's line that something covers is read when the cover begins where that line's text can no longer
  be. That is after a name shortened with "...", after a whole "N for P mesos", or after more than 7 empty columns beyond a
  whole name. Otherwise the row stays unread. Its gaps gain the limits under Risks below. A count of 1 beside the Lesser
  scroll's picture is read on Windows too, but no wording claims otherwise today, so no wording changes for it.
- `reading/inventory` and `reading/shops` read counts with the same code (`slots.count`). Their records say "A count partly
  under the mouse pointer is left unread", and that stays true. Their wording does not change. On the Mac their readings do
  not change at all (criterion 7).

## Problem

### (a) A cover beyond the text refuses the whole line

`player_shop._row` (`leafpeek/builtin/player_shop.py:235-254`) reads each row's two lines with `_line` (`:228-232`). That
calls `_only` (`:205-225`), which returns None when any pixel of the 161-column line is neither the ink's nor the
background's colour (`:211`, `not (ink | background).all()`). A None line makes the whole row None (`:245-246`).

The crops are cut at `ROW_PLACE`. In each one the name line is rows 5 to 15 and columns 37 to 197, and the price line is
rows 22 to 32. In line columns, measured:

| Crop | Name: last ink, the cover's first column | Price: last ink, the cover's first column | Today |
|---|---|---|---|
| row-0 | 147, none | 109, none | None (the count, part (b)) |
| row-1 | 150, none | 116, none | read |
| row-2 | 147, none | 102, hand from 151 (its black outline at 150) | None |
| row-3 | 146, description from 151 | 116, description from 151 | None |
| row-4 | 149, description from 151 | 102, description from 151 | None |
| row-5 | 100, description from 151 | 109, description from 151 | None |

So five rows have every letter in view, and four of them are refused only because of a cover beyond the text.

### Why "the furthest column the game ever draws text in" does not work

The request suggests one fixed column, measured from shortened names and the longest prices. The measurements rule it out:
- The text begins at line column 4 in every crop. The game shortens a name so that the shortened text with its "..."
  stays within some width. On Windows the five shortened names bound that width only to 148, 149 or 150 columns. The widest
  shown ("Shoes Speed Scroll: lnter...") is 148 columns. Every next-longer prefix with "..." added would be 151 or more.
- On the Mac the text reaches further. "Shoes Speed Scroll: Chaos", a whole name that is not shortened, has ink up to line
  column 153 (owner's recordings, `m0-p2-*`).
- Prices are never shortened. Drawn with either font, "1 for 2,147,483,647 mesos" has ink to column 148 (Mac) or 150
  (Windows), and "100 for 2,147,483,647 mesos" to 162 or 164, past the line's end.

A fixed column at or past 153 would refuse rows 3 to 5 (their cover begins at 151). A smaller one would not be "furthest".
So the spec uses the line's own text to show it is complete (Design 1).

### (b) An icon in the hand's colours refuses a count

`slots.count` (`leafpeek/builtin/slots.py:116-133`) reads digits from the left. Where no further digit matches, it looks at
the place for one more digit (11 rows by 8 columns). It refuses the count when `hand_pixels` (`:104-108`) finds 20 or more
pixels there in any of the hand's six colours (`HAND`, `HIDES`, `:21`). In row-0 the count "1" reads. In the 8 columns after
it, the scroll's own picture has 6 pixels of (204, 187, 170) and 17 of (204, 204, 187): 23 in all (counted from the place
the next digit would start). It has none of the other four `HAND` colours. So the count, and the row, are refused.

The request suggests asking for some of the hand's light colours too. The test picture of the hand
(`tests/fixtures/pointer-hand.png`) shows why that alone would not do. It has 514 places where 20 or more of its pixels fall
inside the 8-by-11 place, and some of them have none of the two light colours (255, 255, 221) and (238, 238, 221). These are
the hand's shaded lower part, for example 21 pixels at offset (-23, -20). Asking for light colours would read a count short
there. But at every one of the 514 places, at least 7 of the pixels are of the four colours other than the two the scroll
has: (255, 255, 221), (238, 238, 221), (221, 221, 187) and (204, 187, 153).

### A sweep for the same kind of defect

- `shop._line` (NPC shops, `leafpeek/builtin/shop.py:114`) refuses covered rows in the same way. No case has been reported
  there, and NPC shop rows are laid out differently, so it is left alone (Non-goals).
- `player_shop._title` and `_seller` use the same `_only`. A title's white box goes on past the part read (`TITLE_END`), and
  the seller's name is centred, so a cover at their end is a different question. They are left as they are.
- `inventory._slot` (`leafpeek/builtin/inventory.py:74`) compares the hand's colours with a kept picture's to name an item
  in a browser's picture. It subtracts the item's own pixels, so the scroll's picture does not trip it. It is not changed.

## Goals

1. A row's line that something covers is read when the cover begins where that line's text can no longer be, and is left
   unread whenever a cover could hide a letter. Rows 2 to 5 of the crops read.
2. A count beside an icon whose pixels share only some of the hand's colours is read. Wherever the hand really may hide a
   digit, the count is still refused. Row 0 of the crops reads.
3. Nothing read today on the Mac changes or goes unread.

## Non-goals

- NPC shops (`shop.py`), the player shop's title and seller, descriptions and gain messages: they keep their own rules.
- Covers of exactly the ink's or the background's colour. Today's limit stays as it is: such a cover cannot be seen
  (Risks).
- The pointer's position from the operating system (Design 3: not done, here or in a separate item).
- Browser pictures of player shops: the window is not found there yet (`player_shop.py:187`). The count rule (b) does apply
  to the inventory and NPC shops in browser pictures. That is covered by their existing tests (criterion 6).

## Design

### 1. A row's line with something over its end

Only `_row` uses this rule. `_title` and `_seller` keep today's `_only` unchanged.

1. A line where every pixel is ink or background is read exactly as today (`_only`, with `end=2`).
2. Otherwise, take the **cover's column**: the first column with a pixel that is neither ink nor background. A cover may
   have an outline in the ink's colour one column to the left of that. The hand's black outline is at column 150 next to its
   fill at 151. The description box's edge is its first column, with background at 150. So when the column just before the
   cover's column holds ink, that column is left out too. Call the first column left out the **edge**.
3. The text is the ink in the columns before the edge. All of it must be one text of the names font, as `_text` reads it
   today. A line with no ink before the edge is None, never "". A covered empty row must not be taken for the end of the
   list.
4. The text is accepted only when it is complete. That is so when:
   - **for a name**, it ends with "..." (the game shortens a name there and draws nothing after it; no item name has two
     dots in a row), or more than `TEXT_GAP` = 7 empty columns lie between its last ink and the edge;
   - **for a price**, it is a whole "N for P mesos" (`PRICE`): nothing follows "mesos", and every digit comes before it.

   Seven columns is the widest empty run inside any item name. This was measured by drawing every name of the item table
   that the fonts can draw (5,100 of 5,139) with both font sets. The widest is "Winter 2011 Moon Bunny Gloves", 7 in both.
   The widest run inside a price line is 7 as well (corrected after review; it was given as 6). That does not matter for
   prices, which are accepted only as a whole `PRICE`, never by the gap.
5. A letter cut short by the edge must not read as the end of a complete text.
   - **"..."**: some letters' first column is itself the "." glyph in both font sets ("Z" is one), so a letter cut after
     its first column can read as a ".". A name cut that way after "..Z" would then end in "...". This is safe only
     because no item name contains ".." (two dots in a row), checked on the item table: the text before the cut would
     have to hold ".." already. A name ending "..Z" cut after Z's first column is in criterion 2 and must give None.
     The game's own shortening can produce "...." (for example "USA Soccer Uniform (No...."); a cover over its last dot
     leaves "(No...", still a true beginning of the name, so `shown_anywhere` gives the same item or None, never a wrong one.
   - **"mesos"**: no letter's left part is exactly a whole "s" in either font set, so a cut letter cannot complete "mesos".
     And a price is accepted only as a whole `PRICE`, so a cut digit cannot be followed by a "mesos" past the cover.
   - In a name accepted by the gap rule, the last letter is followed by more than 7 empty columns, so it is whole.
   - What a cover closer than that leaves is refused. Measured with the pointer's hand: a whole (not shortened) name reads
     only when the hand's first column is 8 or more empty columns after its last letter, and a hand right against the "s"
     of "mesos" gives None (its outline reaches into more than the one column the edge leaves out).
6. After that the row is read as today: capital I (`with_capital_i`), the item table (`items.shown_anywhere`), the price,
   and the count.

A line that read before has no pixel of another colour, so it takes branch 1 and reads exactly as before. The rule only turns
some refusals into readings.

### 2. The hand beside a count

In `slots.count` (the non-cooldown branch, `slots.py:132`), the place counts as hidden by the hand when it has
`HIDES` (20) or more pixels of the hand's six colours, as today, **and** at least `HAND_BODY` = 4 of them are of the four
colours other than (204, 187, 170) and (204, 204, 187).
- The test hand has at least 7 of them at every place with 20 or more (514 places), so 4 leaves a margin.
- The scroll in row-0 has 0.
- On the Mac recordings, the 102 places beside a count with 20 or more of the hand's colours have at least 4. So no Mac count
  changes (criterion 7).

`hand_pixels`, `HIDES`, the cooldown branch (`:130`), `_partly_hidden`, `_beside_hand` and `inventory.py:74` stay as they
are. In browser pictures the four colours are counted after the same snapping to the hand's colours that `hand_pixels` uses.

### 3. Where the pointer is: considered, and not done

The owner's idea was to ask the operating system where the mouse pointer is, and use that to rule the pointer out of an area.
Weighed against what this item needs:
- **It would not have helped here.** Rows 3 to 5 are covered by an item's description, not by the pointer. In row 2 the hand
  really is over the line. Only row 0 would gain, and only when the pointer is known to be far away. Design 2 reads row 0
  from its pixels anyway.
- **It can only rule the pointer out, and only from far away.** The game draws its own hand into its picture. The capture
  leaves the system's pointer out (`leafpeek/platform/win/wgc.py:209`; on the Mac the pointer's window is skipped,
  `platform/mac/windows.py:127`). A position asked for a moment before or after the picture may be well off from where the
  hand is drawn, when the mouse moves fast. How far off is not measured.
- **The two can disagree entirely.** When the pointer leaves the game's window (over LeafPeek's own controls, or another
  window), the game may keep drawing its hand where it last saw it. This is not measured. If so, "the pointer is far away"
  would be wrong, and a count would be read short: the very error these checks exist to stop.
- **Readers must work without it anyway.** Browser screen sharing and pushed frames have no position (design 5.5). Neither
  do the recordings made so far. So every pixel check stays. The position could only add readings, never replace a check.
- **It costs a lot.** It needs a new call on both platforms behind `leafpeek/platform`. (The overlay's `_pointer`,
  `platform/win/overlay.py:518`, uses `GetMessagePos`, which is only valid for messages to LeafPeek's own window; it is not
  `GetCursorPos`. The Mac overlay does ask the pointer's position, `NSEvent.mouseLocation`
  (`platform/mac/overlay.py:66`, `:80`), but only while a button of its own is pressed or dragged.) It also needs a mapping from screen points to the game picture's pixels (window position, Retina and
  Windows display scaling, and the interface's size), and a new input to readers. Today a reader reads one area and nothing
  else (design 6.4), and the player shop's reading is fixed by its pixels (`player_shop.py:17-18`). On top of that, a new
  field for each frame in recordings, and replay and tests to match.
- **The gain is small.** On the Mac recordings, 97 of 16,714 player shop lines have any cover. After Design 1, 28 of them
  read. The rest are covers over the text itself, which no position would change. 102 of 46,157 places beside a count have 20
  or more of the hand's colours.

So it is not in this item, and no separate item is filed for it. It is worth reopening only if a reader is shown to refuse
many values because of a pointer that is in fact far away. That would be measured with the position recorded beside the
pictures, together with the margin the timing needs and what the game draws when the pointer leaves its window.

### 4. Pictures from the owner

The rule in Design 1 assumes that a cover's own ink-coloured pixels are at most one column to the left of its first pixel of
another colour. It was measured on two covers (the hand and a description box) on one Windows picture, and on the Mac's
covers in criterion 7. The Windows hand also has a white inside (255, 255, 255), which no `HAND` colour matches. So the
Windows check (criterion 8) needs one capture task, `shop-row-covers` (Windows, 6 captures, 5-second delay). In it the owner
takes:
1. two captures with an item's description open over a player shop's rows: one where its left edge is over names that end
   in "...", or at least a word's width past the end of a whole name, and one over the middle of the names;
2. two with the pointer resting a little to the right of the word "mesos", not touching it, and on the last letters of a
   long name;
3. one with the pointer's fingertip on the second digit of a count of 10 or more in the inventory, and one with the lower
   part of the hand (below the fingertip) over the second digit of such a count.

A cover closer to a whole name's end than 8 empty columns, or touching the "s" of "mesos", leaves the line unread. That is
expected (Design 1, step 5), and the captures are placed so that the covered-past-the-text rows should read.

The plan adds the task file. Implementation does not wait on it. Criterion 8 does.

## Acceptance criteria

1. **The crops read.** `player_shop._row` on a window holding each crop in its first row, with the `windows` font set,
   gives these (name, ID, count, per bundle, price, sold):
   - row-0: ("Shoes Speed Scroll: Lesser", 2040704, 1, 1, 19111, False);
   - row-1: ("Shoes Speed Scroll: Intermediate", 2040705, 8, 1, 199111, False);
   - row-2: ("Shoes Evasion Scroll: Greater", 2040710, 1, 1, 9111, False);
   - row-3: ("Gloves Crit. Rate Scroll: Intermediate", 2040813, 5, 1, 211111, False);
   - row-4: ("Gloves Accuracy Scroll: Greater", 2040810, 1, 1, 5111, False);
   - row-5: ("Gold Moon Shoes", 1072102, 1, 1, 25555, False).

   Rows 0 and 2 to 5 are None before the change. (A sketch of both rules gave exactly these.)
2. **Covers that could hide a letter are still refused.** Tests on generated lines, drawn with the names font on the row's
   colours, and with a cover of a colour that is neither ink nor background. Each of these is None:
   - a cover beginning 7 or fewer empty columns after a whole name's last ink;
   - a cover over any column of the "..." or of "mesos";
   - a cover over any part of a letter;
   - ink in the column just before the cover, right after a name's last letter;
   - a cover over a whole line (no ink before it), which is None and not "", so the rows go on;
   - a name ending "..Z" (drawn, whether or not an item has it) with the cover starting right after Z's first column.

   Every drawn case runs with both font sets, `crossover` and `windows` (their "m" and "s" differ).

   And these read: a whole name with 8 or more empty columns before the cover, and a "..." name or a whole price with one
   empty column between its last ink and the cover. With no empty column there, the last column of ink may be the cover's
   own outline (Design 1, step 2). It is left out, so the "..." or the "s" is cut short, and the line is None. That is a
   refusal, not a wrong reading.

   **A sweep of real covers over many lines.** Lines of the names font, in both font sets, for a sample of the item table's
   names (shortened as the game shortens them, with names holding "." and "1 " among them, and "Gold Moon Shoes") and for
   several prices, each covered at every column from the left by:
   - the test hand (`tests/fixtures/pointer-hand.png`) with its see-through inside filled white, as the real hand is
     (Risks), at several heights over the line;
   - a block of another colour with a black outline 2 columns wide on its left.

   Every result is None or the line's true text. The review's sketch of this sweep ran about 364,000 cases and gave no
   wrong value.
3. **A real hand beside a count is still refused.**
   - The test hand at every place where 20 or more of its pixels fall inside a digit's place (514 places): the place counts
     as hidden.
   - The test hand, its see-through inside filled white, at every placement over a slot holding the Lesser scroll's
     picture (from row-0's crop) and one other scroll's picture (row-1's), with the counts "11" and "15" drawn on it. For
     "11" the count read is None or the true count. For "15" it is None, the true count, or what the rule before this item
     reads there (narrowed during implementation, below). The real hand's fragment in row-2's crop (rows 24 to 35, columns
     183 to 198, its black, white and hand-coloured pixels; the line under the row in its last row is left out) over a
     digit's place, for both counts: None or the true count. This answers mixed areas, where the item's picture gives the
     hand's two shared colours and a fingertip gives few of the other four. If any placement reads short in a way the rule
     before this item does not, the rule in Design 2 changes before the implementation goes on.

     **Narrowed during implementation (2026-12-13).** The white-filled hand reads "15" as 1 at 5 places beside the Lesser
     scroll and 2 beside the Intermediate one, and the rule before this item reads it as 1 at exactly the same places. At
     the two places measured, the next digit's place holds only 16 and 17 pixels of the hand's colours (below `HIDES`, 20)
     and 24 and 29 white ones. White is no colour of `HAND`, and it is the digits' own fill in their top rows. So
     `HAND_BODY` never decides these; the test hand's white inside does. The same holds on the inventory tests' plain
     picture: under the white-filled hand, 11, 14, 15, 17, 41, 42, 63, 79, 552 and 100 each read short at 3 to 9 places,
     identically under both rules. That is the separate item
     `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`,
     which has these measurements in a comment. Here the sweep asks only that this item reads no count short that the rule
     before it does not.
4. **The hand tests stay.** `tests/test_inventory.py`'s hand sweeps (`test_a_count_whose_next_digit_the_hand_hides_is_never_read_short`,
   `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot`) and `tests/test_shop.py`'s hand tests pass, on the
   Mac's colours and through the browser.
5. **The scroll's count.** `slots.count` on row-0's picture reads 1.
6. **Everything else passes.** `.venv/bin/pytest` passes in full (including the owner_data tests on the Mac), as do
   `leafpeek check-rules leafpeek/` and `tcw validate`.
7. **The Mac reads as it does today.** This is checked by a replay of every frame in `~/LeafPeekData/recordings` through
   `player_shop`, `inventory` and `shop`, before and after, with the `crossover` set:
   - every row line, row and count read before is read the same;
   - nothing read before goes unread;
   - every newly read row line equals that row read in a frame where it is uncovered, or is checked by eye on a crop.

   The sketch measured 0 changed, and 28 lines newly read in 12 frames. 20 of them matched a nearby frame. 8, in
   `m0-p2-dell-2-2026-12-03` frames 305, 306 and 626, where the list had scrolled, were checked by eye. It measured 0 counts
   newly read. An owner_data test keeps those three frames' newly read rows, each as (name, ID, count, per bundle, price,
   sold), all checked by eye on enlarged crops during this review:
   - frame 305: row 2 ("Blue Axe", 1412004, 1, 1, 9999, False), row 3 ("Mithril War Boots", 1072044, 1, 1, 1999, False);
   - frame 306: row 2 ("Blood Avarice", 1472015, 1, 1, 39999, False), row 3 ("Blue Bamboo Hat", 1002083, 1, 1, 4999,
     False), row 4 ("Mithril Maul", 1422004, 1, 1, 9999, False), row 5 ("Niam", 1412005, 1, 1, 10999, False);
   - frame 626: row 1 ("Weighted Earrings", 1032002, 1, 1, 6999, False).

   The other rows of these frames read the same before and after. The test writes no seller or title.
8. **Windows.** The Windows session reads `shop-now-164558` and the `shop-row-covers` captures with the change:
   - no row is read wrong (each checked against what the picture shows);
   - the rows of `shop-now-164558` read as in criterion 1;
   - no count under the hand is read short.

   Each capture is also read with the code before this item. A count read short under the real hand's white inside that is
   read short before this item too is not this item's defect: it goes to
   `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`.

## Risks

- **A cover in the ink's or the background's colour** cannot be seen, as today. A cover whose left part is exactly the
  background's colour, over a name's end, would leave a shorter name. Today a visible cover elsewhere in the line would
  have refused that line; now it may be read. The item table check (`shown_anywhere`) still refuses a name that no item
  has. This goes into the capability's gaps.
- **The one-column outline** assumption (Design 4) is measured on two kinds of cover. A cover with a wider outline in the
  ink's colour would add ink after the text. Then the line matches no single text, or the result fails the "..." or price
  rule, or the gap rule, or is a name no item has. In each case it is refused, not misread. This is measured by the sweep
  in criterion 2, with a 2-column outline and the white-filled hand.
- **`HAND_BODY` = 4** is measured on one test hand, on the hand over two scroll pictures (criterion 3) and on the Mac's
  recordings. An item picture with 20 or more of the hand's
  colours, 4 of them among the four body colours, is still refused, as today. A hand drawn without those colours would be
  missed. None has been seen, and criterion 8 checks the Windows hand.
- **The test hand has holes.** `tests/fixtures/pointer-hand.png` is see-through where the real hand is white inside (the
  Windows crop row-2 shows the white). The sweeps in criterion 4 therefore show the digit through the holes, where the game
  would show white. This item's new sweeps (criteria 2 and 3) fill the holes white themselves, in each row between the
  hand's first and last solid pixel; the fixture is not changed here. This is older than this item, and is filed separately as
  `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`.
  With the holes filled white, counts are read short at a few places with the rule before this item as with this item's
  (criterion 3, narrowed): the real hand may do the same. That is a real risk of a count read short, older than this item,
  and it stays open in that item.
- **The tinted-digit item** (`2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture`) is about
  the same `hidden =` line in `slots.count`. This item lands first. If that item changes the line, it rebases on this one and
  reruns both items' sweeps.

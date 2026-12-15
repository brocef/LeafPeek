# Spec: Player shop rows: a shortened name's last dot right against a cover with no outline

Written on 2026-12-14 in an autonomous run (no owner at hand: every decision made in the owner's place is marked
**Decision**). Sources: the report as the request quotes it (its frame is no longer in the data folder); the names font in
both font sets, drawn into memory; the crops in `tests/fixtures/windows/shop-covers/`; and a replay of all 6,841 frames of
the owner's recordings on the Mac (`~/LeafPeekData/recordings`, read only). Probes were scratch scripts outside the
repository and printed only measurements.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/player-shops`: its Gaps say "A cover is taken to have at most one column of its
  own in the ink's colour left of its other colours". They gain: ink right against a cover is first taken as that column,
  and only when the line then cannot be read, as the text's own last column; so a shortened name's last dot, or the last
  "s" of a price, right against a cover with no outline (an item's description box) is read, while a whole name's last
  letter right against any cover still leaves the line unread. The description (`description.md`) already says a line is
  read "after a name shortened with '...', after a whole 'N for P mesos'" and stays as it is.
- No taxonomy change.

## Problem

`player_shop._row_line` (`leafpeek/builtin/player_shop.py:244-266` on `origin/main` at 7cbba54) finds the cover's first
column (`:253`, the first column holding a pixel that is neither ink nor background). When the column just before it holds
ink, it takes that column for the cover's own outline and leaves it out (`:254-255`). Then it reads the ink before that
column and accepts it only when it shows it is complete (`:256-266`).

The pointer's hand has such an outline, one column wide, in the ink's colour (black). An item's description box does not:
its first column is already its own colour. In row-3 of the Windows crops the box's first column is line column 151 (as blue,
green, red, (124, 74, 68) in 7 of the line's 11 rows, the row's background in the other 4: the box's rounded corner), with
the row's background in column 150. So when a name's last dot falls in the column just before the box, that dot is thrown
away as an "outline", the text reads "... Mush.." and fails the "..." rule (`:266`).

Drawn with the names font: "Painting of Zombie Mush..." starting at line column 4, as `_row` cuts the line, has its last ink
(the third dot) at column 146 with the Mac's letters (`crossover`) and 147 with the Windows letters. 146 is the report's
column. `items.shown_anywhere("Painting of Zombie Mush...")` gives "Painting of Zombie Mushmom" (Setup, 3000060).

The earlier item's tests pin the old behaviour: `tests/test_shop_covers.py::refused_cases` includes a plain block (no outline)
right after the last dot of "Gold Moon Sh..." and right after the last "s" of "1 for 25,555 mesos", and both must be None.
Those two cases are exactly this defect, written down as an accepted refusal (that item's criterion 2, last paragraph).

### What the font says about a dot right before the cover

Measured on both font sets (76 glyphs each):
- "." is a single pixel in row 8, one column wide, with one empty column on each side; so the dots of "..." are 3 columns
  apart, with two empty columns between them.
- The only glyph other than "." whose first column of ink is exactly the dot's column is "Z", and Z's second column has
  ink. "L" and "&" end in a dot-like column, but the column before it is ink, not empty. No glyph has a dot-like column
  with two empty columns on both sides of it except "." itself.

So when the ink before the cover, with the column right against it, reads as a text ending "X..." (X not ending with
"."), the two dots before the last one are real "." characters. No item name holds ".." (checked by the earlier item on the
item table), so the line is one the game shortened, "X..." or "X....", and its third dot is exactly in that column (dots are
3 apart). Whatever is in that column (the text's dot, or a cover's outline over it), "X..." is the line's true text, or a
true beginning of "X....". That is what makes reading the column as text safe for names; for prices it is safe because a
price line is always "N for P mesos": with every column but the last visible, a reading that is a whole `PRICE` can only be
the line's own text.

The danger is the other way: a cover's outline dot one dot-step after a real "X..." would read "X....", and
`shown_anywhere("X....")` looks up names beginning "X." (`leafpeek/tables/items.py:104-116`), which could be another item.
The design below never returns that reading (step 3).

### Sweep for the same kind of defect

- `_row_line` is the only reader that leaves out a column for a cover's outline (searched `leafpeek/` for "outline": the
  other hits are the digits' own outline in `slots.py`, finding the hand in `pointer.py`, an item's outline in
  `engine/learning.py`, and drawing in the debugger and `platform/win/drawing.py`; none leaves a column of text out).
  `items._index().by_name` holds no name with ".." (checked again). NPC shops (`shop.py`) refuse any covered row, so a dot there
  is never thrown away. `_title` and `_seller` use `_only`, which also refuses any cover. Nothing else to change.
- The Mac replay of every recorded frame (97 covered player-shop lines, the same count as the earlier item measured) shows no
  line whose reading changes under the design below: no such case was recorded, which is why the report's frame mattered.

## Goals

1. A covered line whose last ink is right against a cover with no outline of its own reads, when that ink completes a name
   ending "..." or a whole price. The report's row ("Painting of Zombie Mush...", 1 for 249,999 mesos, with a description
   box's edge at column 147) reads.
2. Every line that reads today reads the same; every line refused today because of a cover that could hide a letter stays
   refused.

## Non-goals

- Telling the cover apart (the hand, the description box, something else) by its colours or by whether its dark column goes
  on above and below the line. Considered and not done (Design, "Other ways").
- A whole (not shortened) name whose last letter is right against a cover: it stays unread, as its last letter may go on
  under the cover.
- NPC shops, titles, sellers.

## Design

Only `_row_line` changes; the test for "complete" moves into a helper, `_complete(ink, edge, price)`, holding today's lines
`:256-266` unchanged.

1. A line with no pixel of another colour: as today (`_line`).
2. With a cover, and no ink in the column just before its first column (or the cover begins at column 0): as today,
   `_complete` of the ink before the cover's first column.
3. With ink in the column just before the cover: first `_complete` of the ink before that column (today's reading, the
   column taken for the cover's outline). If that gives a text, it is the result, as today. **Only when it gives None**,
   `_complete` of the ink up to and including that column (the column taken as text). Its "gap" test cannot pass (the last
   ink is right against the cover), so only a name ending "..." or a whole price can be accepted there.

Why step 3 is safe:
- A result from its first try is today's result, unchanged.
- A result from its second try is a name ending "..." or a whole price, with today's reading None.
  - A name: its last character is a "." in the column right against the cover. If the text ended "....", the first try
    would have read "X..." (the same ink without that lone dot column) and been accepted, so the second try never runs.
    So it ends "X..." with X not ending in "."; by the font measurements above, the line is a game-shortened name and the
    reading is its true text or a true beginning of it.
  - A price: argued above.
- The earlier item's sweep (lines of real names, shortened as the game does, and prices, covered at every column by a block,
  by blocks with black outlines one and two columns wide, and by the hand) is rerun unchanged and must give only None or
  the true text (criterion 3).

### Other ways, considered

- **By the cover's colours** (leave the column out only when the cover's first column has the hand's colours): it needs every
  cover's colours known. A cover not yet seen with an ink-coloured outline and other colours (another window, a chat
  bubble) would have its outline read as text, and a dot-shaped outline one step after a real "X..." would read "X....",
  a lookup of another item. Step 3 never returns that.
- **By the description box's own edge colour** (take the column as text only when the cover's first column holds
  (124, 74, 68), as blue, green, red, the edge measured on the Mac and on Windows): this fails safe, since any other cover
  keeps today's refusal. It was not chosen because it rests on one measured colour (a game update or another display could
  shift it) and helps only that one cover, while the font argument covers any cover with no outline and needs no colour
  measured. The font argument is checked by the sweeps (criteria 3 and 4), which the colour rule would not need.
  (Added after the spec review.)
- **By whether the dark column goes on above and below the line**: `_row_line` sees only the line's 11 rows; it would need
  the window around the line and a measured shape for every cover. More code, the same result for the cases that matter.

**Decision**: step 3 (try the outline reading first, then the text reading). It needs no knowledge of the cover, keeps
every reading of today, and its new readings are bounded by the font argument.

## Acceptance criteria

1. **The report's row reads.** A player shop window (as `test_shop_covers.window_with` builds one) whose first row is drawn
   for sale with row-1's item picture in its slot (its count reads 8), the name "Painting of Zombie Mush..." and the price
   "1 for 249,999 mesos" in the names font, with a real
   piece of an item's description box (columns 151 to 160 of row-3's crop, its name-line and price-line rows) pasted from
   the column right after the name's last ink, reads with `player_shop._row` as ("Painting of Zombie Mushmom", 3000060, 8,
   1, 249999, False), with each font set (`crossover`, where the last ink is column 146 as in the report, and
   `windows`). It reads None before the change (the name line is None).
2. **The changed cases.** In `tests/test_shop_covers.py`, a plain block right after the last dot of "Gold Moon Sh..." and right
   after the last "s" of "1 for 25,555 mesos" now read the true text, in both font sets; every other case of
   `refused_cases` stays None. Added refused case, None in both font sets: a block with a one-column black outline right
   against the last letter of the whole name "Gold Moon Shoes" (outline and letter touch). Added read cases:
   - a block with a one-column black outline right against the last dot of "Gold Moon Sh..." reads "Gold Moon Sh..." (the
     outline is left out by the first try, as today, and the dot before it is whole);
   - a cover whose own ink-coloured column is a single pixel in the dot's row, three columns after the last dot of
     "Gold Moon Sh..." (taken as text it would read "Gold Moon Sh...."), reads "Gold Moon Sh...".
3. **The sweep still holds.** `test_real_covers_never_give_a_wrong_line` passes unchanged in both font sets, and with the
   description box's pieces (columns 151 to 160 of the name lines of crops row-3, row-4 and row-5) added to its covers:
   every line read is the drawn text, or a name naming the same item.
4. **The hand right after a "...".** For a sample of shortened names (the sweep's sample, shortened as the game does), each
   of the seven hand forms placed with its left edge at every column from 6 before the name's first dot of "..." to 3 after
   its last dot, at every height from 31 rows above the line to 10 below: every reading is None or the drawn text (or one
   naming the same item). This is the case step 3 adds readings for, covered densely.
5. **The Mac reads as it does today.** The replay of every frame in `~/LeafPeekData/recordings` through `player_shop`, with
   today's `_row_line` and the new one side by side, gives no line whose reading differs (measured during spec with the
   design's rule: 6,841 frames, 97 covered lines, 0 changed). Not a repository test (it reads the owner's recordings
   for minutes); run once at implement and reported.
6. **Everything else passes**: the full suite, `leafpeek check-rules leafpeek/` and `tcw validate`.

## Risks

- **The font argument is about two font sets.** A third set, or a game update that changes the dot or "Z", could break the
  "no dot-like column with two empty columns around it but the dot" fact. The tests draw with both sets; a new set gets the
  same sweeps when it is added. The module docstring states the assumption.
- **An item name with ".." added by a game update** would void the "shortened" argument. The same assumption already holds
  the earlier item's "..." rule; nothing new.
- **"X...." names** (the game's shortening of a name whose shown part ends in "."): right against a cover with no outline,
  the first try reads "X..." (a true beginning) as today; the second try is not reached. Unchanged.

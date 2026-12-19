# Spec: a full minimap title is read only when no gap inside a word is wider than its two letters leave

Line numbers are of main at e4479a02.

## Capability changes

None. No title reads that did not read before, and none of the recorded ones stops reading. No taxonomy change.

## Problem

The full title's reader takes any gap in `letter_gaps` between any two letters of a word (`leafpeek/builtin/minimap.py:199` while
it looks for letters, `:223` when it compares them with the table). The Mac's letters now allow 1 to 4 empty columns; the 4 came with
the digit 1 ("10", "15", "16", "1>"), which has wide edges. Windows' letters allow 1 and 2.

A cover that is not ink leaves empty columns. If what it hides is narrow, the gap left can still be an allowed one, and the rest can be
another map's name.

### What can be read wrongly today

Every name in the table was drawn with the measured spacing, and every cover over the full height of the line, 1 to 5 columns
wide, was tried at every place inside the name. (A wider one always leaves a gap no font allows.)

| Font set | Names drawn | Names that read as another |
| --- | --- | --- |
| Mac | 359 | 3 |
| Windows, its own letters | 46 | 0 |
| Windows, the Mac's letters standing in for those not learned | 370 | 0 |

The three, all on Victoria Road:

- "East Rocky Mountain VII" reads as "East Rocky Mountain VI";
- "Tree Dungeon, Forest Up North VII" reads as "... VI";
- "Tree Dungeon, Forest Up North VIII" reads as "... VII".

The V leaves only 1 column before an I. Hiding the first I leaves 1 + 1 + 2 = 4 columns, which the digit 1 made an allowed gap.

The request's own example, "Ant Tunnel III" as "Ant Tunnel II", still cannot happen: hiding an I between two others leaves 5.
By its letters alone, 73 names would become another name with one or two I's or l's less. Only the gaps keep them apart, so a new
letter with wide edges can add to the three at any time.

On Windows an I is 2 columns wide, so hiding one leaves at least 4, and letters there are at most 2 apart.

No street is another street with letters missing.

### What is measured

In 7,411 pictures of the data folder, 33 full titles are read. They hold 175 pairs of letters inside words and 45 across a space.
Each pair has one gap, in every picture.

- 294 of the table's 377 titles hold a pair inside a word that no picture measured. Refusing such pairs would lose most titles.
- The gaps follow one rule without exception: the empty columns the first letter keeps on its right, plus those the second keeps on
  its left, plus 3 for a space. No other width of the space fits. This is how the names' and the bold letters' spacing is kept too
  (`leafpeek/tools/description_font.py`, `spacing`).
- Leaving out one pair inside a word at a time and working it out from the others gives the right gap for all 136 pairs that the
  others still settle. The other 39 are then not settled.
- V before I is never seen, but is settled: 1 column.

## Goals

1. No name in the table reads as another because something hides part of it, for either font set.
2. Every title read in a recording today still reads.

## Non-goals

- Covers that hide only some rows of a letter. No gap shows those.
- The minimized bar. Its letters already stand at exact distances (`leafpeek/engine/glyphs.py`, `Font.texts`).
- Titles that do not read today (see Risks).

## Design

- **The font file keeps what was measured:** `pair_gaps` for two letters of a word, and `word_pair_gaps` for the last letter of a word
  and the first of the next. `leafpeek minimap-font` collects both from the titles it is given and adds them to those known. A pair that
  shows two gaps, or gaps that no spacing gives, stop the run and nothing is written.
- **The rule when reading:** a gap inside a word may not be wider than expected. A narrower one stays allowed as today: something hidden
  can only widen a gap.
- **What is expected:**
  - a measured pair: its measured gap;
  - another pair, when the measured gaps settle the right side of its first letter and the left side of its second: their sum;
  - any other pair: nothing is expected, and any of `letter_gaps` is allowed, as today.
- **Why the last case is safe:** on the Mac it concerns 7 pairs in 8 names ("-W", "-S", "-C", "-F", "-D", "-B" and "IP"), and hiding any
  part of those names gives no other name. A test hides every narrow run of letters in every name, so a table or font that changes
  this is noticed.
- Gaps across a space are kept only because they settle more pairs (without them "VI" is not settled). They are not checked:
  no name is at risk there.
- The solving moves from `description_font.py` to `leafpeek/engine/spacing.py`, and both use it. It also says which sides are settled
  together, since a sum across two unconnected groups means nothing.
- **Windows** gets its own pairs, measured from the committed Windows title pictures. The file must name them itself, since a
  key an overlay does not name is taken from the Mac's file.

## Acceptance criteria

1. The three titles above, with the first I hidden by a box in the panel's colour or a slightly different one, give no map.
2. For every name in the table and both font sets: hiding any run of letters inside it never gives another name.
3. Every title the letters cover still reads when drawn with the measured spacing.
4. Over every picture in the data folder, each font set gives the same title or reason before and after.
5. `minimap-font` on the recordings already learned from changes no letter, `letter_gaps` or `space_gaps`.
6. A pair with two gaps stops `minimap-font`, and nothing is written.
7. The Windows overlay names its own pairs.
8. `leafpeek description-font`'s tests pass unchanged.

## Risks

- A pair the rule works out too narrow would leave a title unread that reads today. It is not seen in any of the 136 checks, and kerning
  (letters drawn closer than their edges say) only narrows a gap, which stays allowed. A gap of 1 is always allowed.
- Seen on the way, not changed here: drawn with the measured spacing, 11 titles do not read on the Mac today. Seven have "1 <" ("B1 <Area 1>",
  "Line 1 <Area 1>"), whose gap would be 7, wider than any word gap seen. Four have "ff" or "ft" ("Remains <Cliff>",
  "Rotting Shaft I"), whose letters would touch. No picture shows any of them yet.

## QA plan (for the orchestrator to post)

One product change, which a player can hardly bring about on purpose, so tests check it.

- Map names on the open minimap read as before, on the Mac and on Windows.
- Not tested in the game: a cover exactly over the first I of a map ending in VII or VIII.

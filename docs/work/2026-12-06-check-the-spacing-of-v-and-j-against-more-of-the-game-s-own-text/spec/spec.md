# Spec: Check the spacing of V and J against more of the game's own text

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | its Gaps name "a J after a space" as a letter the font does not match; after this change a J is matched wherever the game draws one, so that example goes |

No other capability record mentions the J or the V (searched `docs/capabilities` for "J" and "V" on 2026-12-08). No
taxonomy terms change.

## Problem

The shared `names` font (`leafpeek/builtin/templates/names.json`, loaded by `font()` in
`leafpeek/builtin/gain_messages.py:66-71`, which adds a space of 3 columns and drops the capital I) gives each letter the
empty columns it keeps on its left (`before`) and right (`after`). The reader accepts a letter only when it stands exactly
that far from its neighbour (`leafpeek/engine/glyphs.py:60-93` `Font.texts`, `:95-109` `Font.read`).

- The J has `before -1, after 2` (`names.json:597-613`). That was a guess: no J had been seen in the game's text.
- The V had the same guess until 2026-12-06, when it was changed to `before 0, after 1` from one word seen through a
  browser ("Bronze Viking Helm", `tests/test_shop.py:206-226`). A V before a capital, a space or punctuation, and any V in
  a picture taken on the Mac, had not been seen.

The owner's capture `capture-20261208-123013` shows a player shop whose last row (sold, grey ink) holds the item name
"Pet Equip Jump Scroll: Int...". The player shop reader (`leafpeek/builtin/player_shop.py:97-110`, `_text` and `_line`)
finds no text for that ink, so the row is left unread; `tests/test_player_shop.py:36-39` records it as None for that
reason.

Measured on 2026-12-08 in that capture (window corner at (422, 152); name line at window rows 361..371, columns 42..202):
the empty columns between the "p" of "Equip" and the J are 4, and between the J and the "u" are 2. The "p" keeps 1 column
on its right and the "u" 1 on its left, and the space is 3, so the J keeps **0** on its left and **1** on its right.
Of the twelve combinations from before -2..1 and after 0..2, only `0, 1` reads the line, and it reads it whole.

## Goals

1. The J's spacing is what the game draws, so names with a J, such as that row, are read.
2. The V's spacing is checked against every V in the recordings, and changed only if they disagree with it.
3. Everything any reader of the font read before is still read the same.

## Non-goals

- The other letters' spacings (only J and V were guesses flagged by the review of 2026-12-06).
- Anything in `leafpeek/builtin/player_shop.py` or `tests/test_player_shop.py` (another change is editing them; the
  lead updates the expected row there).
- Reading the capital I, shortened names that could be several items, or the player shop's title (still not every letter
  of it is matched).

## Design

**The sweep is repository-wide in the sense that matters: every recording.** A script outside the repository looked
through all 6,741 frames in `~/LeafPeekData/recordings` (every folder, every frame) for an exact, single-colour V or J of
this font (its 9 rows of ink and the empty pixels inside its box), standing on its own (not touching a neighbour). For each
one whose neighbour on the left or right was itself an exact letter of the font, it worked out the J's or V's own
`before` (the gap minus the left neighbour's `after`) and `after` (the gap minus the right neighbour's `before`). Results:

| Letter | Seen with a left neighbour | Its `before` | Seen with a right neighbour | Its `after` |
|---|---|---|---|---|
| J | 1,455 times (after h, n, p, k; some across a space) | always 0 | 1,465 times (before o, a, u, e, R) | always 1 |
| V | 10 times (across a space) | always 0 | 729 times (before a, -, e, i) | always 1 |

No J or V anywhere disagreed. The V was found in 17 recordings, the owner's captures taken on the Mac among them, at several window sizes, so its
spacing now rests on the game's own pictures, including a V before punctuation ("-") and after a space.

**The change** is one value pair: the J's `before -1, after 2` becomes `before 0, after 1`, the same as the V and the
lowercase j. The V stays as it is. The J's total advance (its `before` + width + `after`) does not change, only where its
ink sits within it, so the place of every following letter is the same as before.

**Why it cannot make a reader misread.** A letter is still accepted only on an exact match of its pixels and its distance
from both neighbours (`glyphs.py:60-109`). With the old spacing no J in any recording was accepted (every measured J
stood one column to the right of where the old spacing wanted it), so no reading that contains a J can disappear; texts
without a J are untouched by this change.

## Acceptance criteria

1. `leafpeek/builtin/templates/names.json` gives the J `"before": 0, "after": 1`, and the V still `"before": 0, "after": 1`.
2. A new test file, `tests/test_names_font.py`, checks the measured gaps: drawing "p Ju" leaves 4 and 2 empty columns
   between the letters' ink, "k Ju" 3 and 2, "n Je" 4 and 2, "nJa" and "hJo" 1 and 2, "JR" 2, "h Va" 4 and 2, "Ve" and
   "Vi" 2, "V-" 1. These fail with the old J spacing.
3. The same file checks that a J drawn one column left or right of its place in "p Ju" gives no text from either
   `Font.texts` or `Font.read`.
4. Read with `read_window`, the last row of `capture-20261208-123013` (row index 5) reads as "Pet Equip Jump Scroll:
   Intermediate", count 0, per bundle 1, price 49999, sold. The title of that shop still reads as None.
5. `.venv/bin/pytest -q` passes except `tests/test_player_shop.py::test_the_rows_of_the_owner_s_captures[capture-20261208-123013]`,
   whose expected None for that row the lead updates to the reading in criterion 4.
6. `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
7. Gain messages: in the recordings gameplay-2026-12-03 and gains-bright, the item "Milk Jug" (an item of the game's
   table) is now read where its lines were left unread; every EXP and meso total in `tests/test_gains.py` stays the same,
   and its list of the items those recordings may show gains "Milk Jug". (Found by the full suite on 2026-12-08; added
   here after the first run.)
8. The player-shops capability's Gaps no longer give "a J after a space" as an example of an unmatched letter.

## Risks

- The J's ink had not been checked against the game either; it matched exactly in all 1,455 places, so it is right at this size. Other
  sizes of the font are not read by this font file.
- The measurement uses the neighbours' own spacings. They are relied on by every reader already and agree with each
  other across thousands of readings, so an error there would show as disagreements, and none were found.
- Most J hits come from one place in seven recordings (a name over a character's head), so they are many pictures of few
  words; the J across a space was seen in four different words, and its `after` before five different letters.

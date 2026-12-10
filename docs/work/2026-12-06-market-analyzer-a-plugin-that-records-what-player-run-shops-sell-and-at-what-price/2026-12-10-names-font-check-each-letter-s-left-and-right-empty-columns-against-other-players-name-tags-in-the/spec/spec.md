# Spec: Names font: check each letter's left and right empty columns against other players' name tags

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | its Gaps say the centring rule was measured on five names, but not that a seller whose name begins or ends with a letter whose end spacing is unconfirmed may be left unread; after this change they name those few letters (Q, U, j and 8 at either end, X at the end) |

No taxonomy terms change. No reader behaves differently: the measurement found no letter to correct (Design).

## Problem

The seller's name in a player shop is read only when it begins where the game centres it
(`leafpeek/builtin/player_shop.py:70-77`, the comment on `SELLER`, and `:206`): the column where its first letter's space
begins must be `(85 - advance) // 2`. That column is the first ink's column minus the first letter's `before`
(`player_shop.py:190`), and the advance counts the first letter's `before` and the last letter's `after`
(`leafpeek/engine/glyphs.py:58-68`, `Font.advance`). So the rule depends on each letter's empty columns on its left, as a
first letter, and on its right, as a last letter, and not only on their sums between neighbours.

These splits come from Pillow's drawing of Arial (`leafpeek/builtin/templates/names.json`). Three were wrong and were
corrected (A, V, J; commit 6a6e074). Readings check only the gap between neighbouring letters (`glyphs.py:70-103`,
`Font.texts`), so a letter whose `before` is one too large and `after` one too small reads the same inside a word and fails
only at a name's ends. The request asks for a check against other players' name tags, whose dark box is sized to the
name. The comment added on 2026-12-10 asks for two letters in particular: `f` (`after` -1, `names.json:87-103`) and `1`
(`after` 3, `names.json:903-919`), as no seller ending in either has been seen.

## Measurement (2026-12-10)

Scripts in the session's scratch folder (never in the repository) read every frame of every recording in
`~/LeafPeekData/recordings` in place, wrote nothing there, and printed numbers and single letters only.

**Finding the tags.** A name tag (players' and monsters' alike) is white text in this font on a box 16 rows high, from 3
rows above the font's top row to 12 below it, with rounded corners. The box darkens what is behind it to 3/8 in each
channel (sky 204,109,56 becomes 76,41,21), so every channel inside is at most 96. A tag was taken where white ink read as
exactly one text with `font().texts`, the whole box height over the ink was dark or ink, and the column just outside each
side was bright in at least 3 of the box's 14 middle rows.

**Results.**

- 6,741 frames in 26 recordings; 8,553 sightings of 87 different texts (18 of them monsters' names with spaces).
- 65 texts were seen at least twice with the same edges. 57 of them have the box exactly **advance + 4** wide, the first
  letter's space beginning **2 columns** inside the box's left edge and the last letter's space ending 2 columns inside
  its right edge: 6,633 of their 6,726 sightings.
- The other 8 were each looked at: one is the player shop's seller box (not a tag), one is a chat line, two are tags
  partly covered by something else, and four have the box's edge running on into dark background (for one, the pixel
  values show the darkened columns and the rounded corner ending exactly 2 columns past the last letter's space).
- **No letter disagreed.** First letters seen with the left margin 2: 2 A B D E F G H J K M N P R S V W Y a b f g i k l n
  p x z. Last letters seen with the right margin 2: 5 6 7 9 L M N O a e g i l m n o p r s t u y z (`M`'s `after` of 2 among
  them).
- **Carried across neighbours.** A pair read exactly fixes the second letter's `before` once the first letter's `after`
  is fixed, and the other way round. With the pairs in these tags and in the 74 different lines read in player shops'
  rows and titles in the same recordings, every character seen anywhere has its `before` and `after` fixed, except `X`'s
  `after`. Never seen in any of that text: `! % & ( ) / 8 < > Q U j`.
- **`f`**: its `before` 0 is fixed by a tag beginning with `f` (313 sightings), its `after` -1 by the pairs `fe`, `fh`,
  `fM` in tags and `fo` in 30 price lines ("1 for ..."). **`1`**: its `after` 3 is fixed by "1 f" across a space in 30
  price lines, and by `1,` and `10`, `12`, `13`, `14`, `19` there. No tag ends in `f` or `1`.
- The log line for refused sellers (`player_shop.py:118`) appears 0 times in `~/LeafPeekData/logs/core.log` so far.

## Goals

1. Record that each letter's end spacing was checked against the game, which letters it holds for, and how the check
   was made, so it can be repeated on new recordings.
2. Pin the measured values in tests, so a later change to a confirmed letter's `before` or `after` fails with a pointer
   to this evidence.
3. Say in the player-shops capability which letters are still unconfirmed at a seller name's ends.

## Non-goals

- Changing `names.json`: no letter disagreed. If an implementer finds one that does, that returns this item to spec.
- Changing `leafpeek/engine/glyphs.py`, `leafpeek/builtin/player_shop.py` or `tests/test_player_shop.py`. The synthetic
  seller tests there draw with the same font, so they cannot show whether the font is right.
- A reader of name tags, or a tool in the repository that scans recordings for them: tags show other players' names.
- The symbols `! % & ( ) / < >`: a character's name holds only letters and digits.
- The capital I, which reads as `l` (`leafpeek/builtin/gain_messages.py:66-71`); it has the same spacing as `l`.
- `leafpeek/host/screen.py` (another change is planning it).

## Design

1. **Tests** in `tests/test_names_font.py` (existing; its docstring widens to cover this item):
   - `test_the_end_spacings_confirmed_by_the_game`: a literal table of the measured `before` for every character fixed
     above, and of the measured `after` likewise, checked against `font().glyphs`. Its docstring names this item and
     says how they were fixed (tags' margins of 2, and exact pairs).
   - `test_the_gaps_after_a_1_are_the_game_s`: drawing "1 f" leaves 6 empty columns between the ink, and "1," leaves 4,
     as in the price lines.
   No text from a recording goes into the tests, only letters, pairs of characters and numbers.
2. **`docs/design.md`**, section 9, after the paragraph on Arial: a short paragraph on name tags (box advance + 4,
   text 2 columns in, darkened to 3/8, 16 rows), what was confirmed, and the letters still unconfirmed.
3. **Capability record** `reading/player-shops`: its Gaps gain one sentence naming Q, U, j and 8 (either end) and X
   (last letter) as not yet checked at a seller name's ends, so such a name could be left unread.

## Acceptance criteria

1. `git diff` shows no change to `leafpeek/builtin/templates/names.json`, `leafpeek/engine/glyphs.py`,
   `leafpeek/builtin/player_shop.py` or `tests/test_player_shop.py`.
2. `tests/test_names_font.py::test_the_end_spacings_confirmed_by_the_game` passes; it lists `before` for exactly the
   characters `0 1 2 3 4 5 6 7 9 A B C D E F G H J K L M N O P R S T V W X Y Z a b c d e f g h i k l m n o p q r s t u v w
   x y z ' + , - . :` and `after` for the same characters without `X`, each value written as a number in the test. Changing
   `f`'s `after` in `names.json` to 0, or `1`'s to 2, makes it fail.
3. `tests/test_names_font.py::test_the_gaps_after_a_1_are_the_game_s` passes with "1 f" giving `[6]` and "1," `[4]`.
4. No test, document or record added by this item holds a name or other text read from a recording: only single
   characters, pairs of two characters, "1 f", and numbers.
5. `docs/design.md` section 9 states the tag box rule (advance + 4, 2 columns each side) and lists Q, U, j, 8 and the end
   of X as unconfirmed.
6. The capability `reading/player-shops` Gaps contain that list; its Status stays Partial; `tcw validate` is clean.
7. `.venv/bin/pytest -q` passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Risks

- The tag box's edge cannot be told from dark background beside it, which made four texts look wider; requiring two
  agreeing sightings and looking at each disagreement covers it here, but a repeated check must do the same.
- The tag font is assumed to be the names font at the same size; every tag matched it pixel for pixel, so for these
  letters it is.
- Most sightings come from few tags standing still (the busiest seven give about 6,000); the 57 texts give 29 different
  first letters and 23 different last letters.
- Q, U, j and 8 at a name's end, and X as a last letter, stay unchecked; a seller whose name has one there may be refused,
  and the log line counts it.

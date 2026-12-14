# Spec: minimap titles on Windows read letter pairs that touch

## Goal

On Windows, the full minimap's title reads "Victoria Road" and "Warning Street" lines, whose "Vi" and "Wa" are one piece of
ink each, by learning each touching pair as one entry of two characters. The Mac's reading does not change.

## What was measured (survey, 2026-12-13, 1,292 Windows pictures, 29 distinct title lines)

- "Vi" in "Victoria Road" is one piece, 11 columns wide (V 0-8, i 9-10; the i is the known i). Seen in the fixture
  `tests/fixtures/windows/minimap-victoria-road-perion-street-corner.png` and in win-fonts-gain-messages-1 and
  auto-new-level-digit-20261212-195503.
- "Wa" in "Warning Street" is one piece, 19 columns wide (W 0-12, a 13-18). Its a is not the known a (row 3, column 0 is
  empty), so the piece cannot be split with known letters. Seen in the fixture
  `tests/fixtures/windows/minimap-warning-street-the-swamp-of-despair-i.png`, win-fonts-minimap-inventory-1 to -3 and
  others.
- No other line fails because of touching letters. The Free Market lines need digits not yet learned; "The" is left
  unsettled because two groupings fit (another title with T or h settles it).
- Of the table's 359 titles, 24 hold "Wa" and 120 hold "Vi". Titles whose letters are all known on Windows: 16 today, 39
  with the two pairs.
- `TitleFont.readings` (minimap.py:169-204) already matches an entry of any length over whole pieces, and the files keep
  string keys. But `fitting` (minimap.py:206-219) zips one gap per entry against one "is a space" flag per character, so a
  two-character entry shifts every later gap: in a scratch run, a pair entry alone read neither street. With one internal
  gap per extra character, all 9 distinct Victoria Road and Warning Street lines read, and every other line read as before.
- `minimap_font._words` (minimap_font.py:80-81) returns None when a line has fewer pieces than letters ("Warning Street"
  has 12 pieces for 13 letters), and `learn` then stops at :119 ("its spaces are not the widest gaps") before any grouping.
- Joining any adjacent pair is not enough to settle a word: with W unknown, "Warning" fits both "Wa" joined (the pair takes
  the Wa piece) and "ar" joined (W takes the Wa piece, "ar" the r piece); "Victoria" fits "Vi" and "ic" alike. A pair
  must be checked against the single letters it is made of (criterion 3).

## Acceptance criteria

1. `TitleFont.readings` gives, for an entry of n characters, n - 1 internal gaps marked as such (not numbers), and
   `fitting` accepts an internal gap only where the text has no space. Letters are compared character by character after
   the `alike` mapping on both sides. A test with a drawn pair entry reads the pair's titles, and reads nothing when the
   text has a space inside the pair.
2. A touching pair never reads as its two letters apart, nor two separate letters as the pair: entries match whole
   pieces, and pieces are always at least one empty column apart. A test draws both and checks each reads only as itself
   (a lasting check: it passes today too; the test that fails today is a drawn "Wa" entry reading "Warning Street").
3. `leafpeek minimap-font`: `_words` allows a word one piece fewer than its letters. A word no single-letter grouping
   fits is tried with one adjacent pair as one piece. A pair candidate must be exactly one piece, must not have the ink of
   any known letter, and must be wider than each of its own letters that is known. The word is taken only when exactly one
   grouping fits, and the pair is written as a two-character entry. A word several groupings fit stays unsettled and is
   reported (as today); a word nothing fits even with one pair still stops the run and writes nothing (as today: it means
   a wrongly named title or ink unlike a known letter), and the report names it. Tests on drawn lines, with W and V
   unknown and the other letters known: "Warning" learns "Wa" (not "ar") and "Victoria" learns "Vi" (not "ic"); a word
   built so two pair placements both pass the rule stays unsettled; a word whose pair would have a known letter's ink is
   not taken.
4. The windows `minimap.json` overlay, written by the tool from the Windows pictures, holds "Vi" and "Wa". The two
   fixtures read "Victoria Road" / "Perion Street Corner" and "Warning Street" / "The Swamp of Despair I" with the windows
   set (the test that expects nothing flips) and nothing with crossover.
   *Amended in implement round 1:* the Warning Street fixture's name, "The Swamp of Despair I", cannot read on Windows yet:
   T and h are unknown and no Windows picture settles how "The" falls into them (the non-goal below). Its street line reads
   "Warning Street" with the windows set, and the title as a whole stays no map; the Victoria Road fixture reads whole.
5. The shared `minimap.json` is unchanged, and every crossover minimap test passes (with no entry longer than one
   character, the internal gaps add nothing).

## Non-goals

- Other pairs that may touch (We, Wi, Wh, Va...): not seen yet; they read as nothing until a picture shows them, then the
  tool learns them the same way.
- The digits of the Free Market lines and the "The" grouping: they need other pictures.
- Whether Windows' l is drawn like I (the overlay leaves l out, which blocks 135 titles): a separate question, for a
  later item, decided from a picture with an l.
- The bold description letters' touching "tt": that item sets touching pairs aside.

## Design

- `readings` marks internal gaps with `None` in the gaps tuple: an entry `c` adds `len(c) - 1` of them before the gap that
  follows it. `fitting` treats `None` as allowed only where the text's characters are not separated by a space, and any
  number as now. Nothing else reads the gaps (checked: `fitting` is their only user).
- `_groupings` gains an option to let one adjacent pair of the word's letters be one piece (a two-character entry); `learn`
  tries it only when the plain grouping finds nothing.
- The overlay is rewritten by the tool, as part 4 did, from the same Windows sources plus the two fixtures.

## Risks

- A pair learned from one picture could be wrong if the line's text was mislabelled: the sources are the recordings whose
  titles a person named (as part 4's), and the tool reports each pair learned with its source.
- MOST (readings' limit) could be reached sooner with more entries: the survey's run found no line over it.
- A single letter learned later with the same ink as a pair already held is not checked against that pair (a new pair is
  checked against known letters, not the other way round). `alike` could then make the pair the group's head and `fitting`'s
  per-character mapping would misalign. Not possible with Windows' letters seen so far (no single letter has a pair's ink);
  noted at review (2026-12-13), not guarded.

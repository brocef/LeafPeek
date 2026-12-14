# Implement round 1: minimap titles on Windows read letter pairs that touch

The first implement round; there is no earlier rejection to answer. Done on the Windows PC in a worktree (branch
touching-pairs, from c7f3fac).

## What was done, step by step

1. **Reading entries of two characters** (9dcf6ab). Tests first in `tests/test_minimap.py`: a drawn "Wa" entry reads
   "Warning Street" and not "Wa rning Street", with the gap inside the pair None; Victoria Road and Warning Street titles
   drawn with "Vi" and "Wa" touching read on a full minimap; a touching pair and its letters apart each read only as
   themselves (the touching one only with None inside it, the apart one never; neither reads with a font lacking the other
   form). Two of them failed before the change (a number where None was expected; the full minimap read nothing). Then
   `TitleFont.readings` adds `len(c) - 1` None gaps for each entry, and `fitting` accepts None only where the text has no
   space and maps the reading's letters, as well as the text's, through `alike` character by character.
2. **Learning a touching pair** (7437d43). Tests in a new `tests/test_minimap_font.py`, on lines drawn from the shared
   letters with W and V unknown: "Warning" learns "Wa" (not "ar"), "Victoria" learns "Vi" (not "ic"); "VWV" drawn as a VW
   piece and a V piece stays unsettled; a piece with the known w's ink named "VW" is not taken and stops the run; a pair no
   wider than its known m is not taken; a wrongly named word stops the run and is named; a line with one piece fewer than
   the letters of each word splits into words; and a second run from a font holding "Wa" learns it again. Then
   `minimap_font`: `_words` allows each word one piece fewer than its letters; `_groupings(..., pairs=True)` tries every
   adjacent pair as one entry, with the three rules; `learn` tries pairs only when no single-letter grouping fits and
   names the word when nothing fits even then. `_run` prints each pair learned and the title and source it came from.
   The module docstring says so.
3. **The windows overlay** (4654cec). The sources, read only from the data folder: win-fonts-descriptions-1 (Hidden Street /
   Free Market Entrance) and -10 (Free Market <2>), win-fonts-gain-messages-1 in seven frame ranges (1-167 Perion Street
   Corner, 171-245, 249-362 and 365-403 East Rocky Mountain I to III, 419-500 Kerning City, all on Victoria Road; 504-661
   and 665-719 The Swamp of Despair I and II on Warning Street), and win-fonts-minimap-inventory-1 to -3 (Warning Street /
   The Swamp of Despair II, Dangerous Croko I, Dangerous Croko II). The ranges and names were found by grouping each
   recording's frames by the title ink they show and reading the names by eye. `--dry-run`, then the write: 34 letters,
   2 new ("Vi", "Wa"), gaps unchanged (1, 2 between letters; 3, 4 between words), "The" not settled. The overlay's diff
   adds only the two entries. `tests/test_windows_fonts.py`: the touching-letters test is split in three (nothing with
   crossover for both fixtures; the Victoria Road fixture reads whole on windows; the Warning Street fixture's street line
   fits "Warning Street" on windows while its title stays no map), and the overlay test expects "Vi" and "Wa".
4. **Records**: design section 9 (the windows overlays bullet), recordings.md (letters that touch, in the font sets
   section), the `reading/more-panels` gap, and the amendments to spec criterion 4 and plan step 3.

With the new overlay, the other recordings in the data folder read Warning Street / Dangerous Croko II and Victoria Road /
Perion on windows (checked with the same scratch grouping).

## Tests, run just now

- `pytest tests/test_minimap.py tests/test_minimap_font.py tests/test_font_sets.py tests/test_windows_fonts.py`:
  118 passed, 48 skipped.
- Whole suite: 1 failed, 2336 passed, 249 skipped (7 min). The failure is
  `tests/test_processes.py::test_a_detached_program_outlives_the_group_of_the_program_that_started_it`, which fails on its
  own as often on the base commit c7f3fac (4 of 5 runs there; 2 of 3 here): a timing flake on this PC, unrelated.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- Criterion 4 expected the Warning Street fixture to read "The Swamp of Despair I" on windows. It cannot: T and h are
  unknown on Windows, and no Windows picture in the data folder settles how "The" falls into them (the spec's own
  non-goal). The street line reads; the test checks that, and criterion 4 and plan step 3 now say so.
- The spec's survey said the Wa piece was 19 columns: true. The plan's design for `fitting` needed one more detail: the
  `alike` mapping uses only one-character entries, so a pair never maps a letter.
- A pair already in the font has its own ink, so the "unlike any known letter" rule leaves the pair itself out; otherwise
  a second run over the same pictures would stop.

## Autonomous decisions

- Spec criterion 4 amended (above) rather than adding sources beyond those named, since none would settle T and h.
- The two fixtures were not given to the tool: it reads recordings' frames, and the same titles are in the recordings.
- The free-market sources (descriptions-1 and -10) were included so the run covers the titles part 4 learned from; they
  change nothing.
- The pair rules compare against the letters known before the word (the font), not letters the same grouping assigns,
  as the spec words it.

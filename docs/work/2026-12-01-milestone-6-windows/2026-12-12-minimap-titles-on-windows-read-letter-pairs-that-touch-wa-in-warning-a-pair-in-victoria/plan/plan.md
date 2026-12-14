# Plan: minimap titles on Windows read letter pairs that touch

## Step 1: reading entries of two characters

- **Change** `leafpeek/builtin/minimap.py`: `readings` adds `len(c) - 1` `None` gaps for each entry; `fitting` accepts
  `None` only where the text has no space between those characters, and maps both the reading's and the text's letters
  through `alike` character by character. `fitting` keeps zip's length behaviour (no table title has a leading, trailing
  or double space, so the lengths always agree).
- **Tests** in `tests/test_minimap.py` (or the file holding TitleFont's tests): a font with a drawn "Wa" entry reads a
  drawn "Warning Street" title (fails today); a text with a space inside the pair does not fit; a separate W and a do not read as the
  pair, nor the pair as them; crossover's fonts read every existing title fixture as before.
- Done when: criteria 1, 2 and 5 pass.

## Step 2: learning a touching pair

- **Change** `leafpeek/tools/minimap_font.py`: `_words` allows each word one piece fewer than its letters (the count is
  left to `_groupings`); `_groupings(..., pairs=False)`: with `pairs=True` one adjacent pair of letters is one group, which
  must be exactly one piece, must not have the ink of any known letter, and must be wider than each of its letters that is
  known; `learn` tries it only when the plain grouping finds none, takes exactly one fit, keeps several fits unsettled,
  and still stops (writing nothing) when nothing fits even with a pair, naming the word. Update the module docstring.
- **Tests** in `tests/test_minimap_font.py`, drawn with W and V unknown and the rest known: "Warning" learns "Wa" and not
  "ar"; "Victoria" learns "Vi" and not "ic"; a word built so two pair placements both pass the rule stays unsettled; a pair
  with a known letter's ink is not taken; a line with one piece fewer than its letters is split into words.
- Done when: criterion 3 passes.

## Step 3: the Windows overlay

- Run `.venv\Scripts\leafpeek minimap-font --font-set windows` over the sources part 4 used plus the recordings and task
  results the survey named (win-fonts-gain-messages-1, win-fonts-minimap-inventory-1 to -3), with `--dry-run` first;
  check the pairs and every title it names.
- **Change** `leafpeek/builtin/templates/windows/minimap.json` (written by the tool).
- **Change** `tests/test_windows_fonts.py`: the touching-letters test now expects the two titles on windows and nothing on
  crossover; the overlay test expects "Vi" and "Wa" learned (no lone W or V).
- Done when: criterion 4 passes; the whole suite passes on Windows.
- *Amended in implement round 1:* the Warning Street fixture's test checks its street line only, as criterion 4 now says.

## Documentation Sync

- `docs/design.md` (around 1160-1190): title letters may be entries of two characters, learned when letters touch.
- `docs/recordings.md` (minimap-font section): touching pairs are learned as one entry; unsettled words are reported.
- Capabilities: `reading/more-panels` (the minimap title on Windows), as capabilities.yaml declares.
- `tcw validate`; `leafpeek check-rules leafpeek/`.

## Verification

- By the owner's use on Windows (qa by use): standing in a Victoria Road or Warning Street map shows its name in the
  Debugger.

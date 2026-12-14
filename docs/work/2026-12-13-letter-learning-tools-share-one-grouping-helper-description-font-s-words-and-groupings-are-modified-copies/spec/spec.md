# Spec: the letter-learning tools share one grouping helper, with each tool's results unchanged

Written 2026-12-14 with the owner away; the decisions he would otherwise make are listed at the end, with their reasons.
Line numbers are at commit bf43ec1 (origin/main when this was written).

## Capability changes

None. No capability record changes. `tools/description-font` (docs/capabilities/tools/description-font) keeps its text,
including its gap "Letters that touch (tt in Attack) are set aside", which stays true. `minimap-font` has no capability
record of its own. No taxonomy term is added, changed or removed.

## Problem

Two commands learn letters from pictures, and the code that cuts a line into words and groups each word's pieces of ink
into letters exists twice:

- `leafpeek/tools/minimap_font.py`: `_words` (81-98), `_same` (101-102), `_units` (105-109), `_groupings` (112-136). Called by
  `learn` (145, 154, 156) and by `tests/test_minimap_font.py` (72, 81, 104, 106, 120).
- `leafpeek/tools/description_font.py`: `_words` (64-81) and `_groupings` (87-102), with the type `Placed` (84). Called by
  `_fits` (107, 119). The bold-letters plan (its step 1) says these were taken from minimap-font's on purpose.

A repository-wide search (`combinations(range`, `key=lambda i: -gaps`, `def _words`, `def _groupings`, and every caller
of `columns(` in `leafpeek/` and `tools/`) finds no third copy. `leafpeek/host/plugins.py:95` and
`leafpeek/devtools/development/tasks.py:66` have functions named `_words` that check text fields and are unrelated.
`leafpeek/tools/build_templates.py:148` takes one piece per character and groups nothing. `tools/build_letters.py` draws
letters from a font file. No Windows-only module has a copy, so no Windows-only code is in scope.

### How the copies differ, line by line

Checked by reading and by running both copies on hand-made inks (2026-12-14, with the repository's code at bf43ec1).

**`_words`** (cut a line into words at its widest gaps):

| | minimap-font | description-font |
|---|---|---|
| Number of spaces | `text.count(" ")` (85) | `len(text.split(" ")) - 1` (68-70); always the same number |
| **W1. Too few pieces** | refused when the *whole line* has fewer pieces than its letters less one per word (87): `len(runs) < letters - words` | refused when *any word* has fewer pieces than its letters (79-80) |
| **W2. Fewer gaps than spaces** | not refused: the line is cut at every gap it has, giving fewer words than the text (89-97) | refused (72: `len(gaps) < spaces`) |
| Widest gaps must be clear of the rest | same test (91 and 72) | same test |
| The cut | loop over the cuts, then the rest (93-97) | loop over the cuts and the last piece (75-78); gives the same lists |
| Returned | pieces of each word, and the gaps at the spaces | the same |

Run on examples: for the text "ab cde" over pieces of widths 1, 1, 1, 4, minimap-font returns two words (the second with
one piece for three letters) and description-font returns None (W1). For "a b" over a single piece, minimap-font returns
one word and no space gaps, silently dropping "b" when `learn` pairs words with pieces by `zip`; description-font returns
None (W2). W1 changes which message the minimap command stops with: a line refused by `_words` stops with "its spaces are
not the widest gaps between its letters" (`learn`, 147), one let through stops later with "no grouping of its N pieces
fits" (158). W2 cannot be reached through the minimap command today: it needs a title line with no more letters than
twice its words less one, and none of the 364 titles in the maps table has one (checked 2026-12-14). It can be reached
by calling `learn` or `_words` directly. The minimap `_words` docstring says "Each word may have one piece fewer than its
letters", which is not what line 87 checks; it checks the whole line.

**`_groupings`** (every way to group a word's pieces into its entries):

| | minimap-font | description-font |
|---|---|---|
| **G1. Pairs** | with `pairs=True`, each way of taking one adjacent pair of letters as one entry (`_units`, 105-109), with three rules for the pair: exactly one piece, not the ink of any other known entry, wider than each of its known letters (123-126) | no pairs; entries are single letters |
| Known or earlier ink must match | 127-130 | 96-98; the same test (`_same` written out) |
| **G2. A new letter with a known pair's ink** | refused (131-133), whether or not `pairs` is given, whenever `known` holds a two-character entry | never checked |
| **G3. What is yielded** | `(inks, gaps)`: each entry's ink, and the gaps between entries (136) | a list of `(letter, first column, one past the last)` (100, 102) |
| Order tried | for each cut of the word into entries, every choice of cut points in `combinations` order (116-117) | the same order, with one cut of the word |
| Lazy | a generator | a generator; `_fits` stops asking after `MOST_GROUPINGS` (113) |

Run on an example: a new letter "x" whose ink equals a known pair "Wa" gives no grouping in minimap-font and one in
description-font (G2). Through the description command G2 cannot matter: `known` there is built from `learn`'s `letters`
argument, which `_run` never passes (438), and from `_agreed`, which adds only single letters. It can matter when a caller
passes `letters` with a two-character key.

G3's two shapes hold the same information: an entry's ink is `ink[:, first:last]`, and the gap between two entries is the
next entry's first column less the previous entry's last (minimap-font computes it as `runs[b][0] - runs[b - 1][1]` for each
cut `b`, which is the same number).

## Goals

1. One module, `leafpeek/tools/letter_groups.py`, holds the only code that cuts a line into words and groups a word's
   pieces into entries. Both tools use it.
2. Each difference that changes results (W1, W2, G1, G2) is kept, chosen by each tool, so that both tools give exactly
   the results they give today on every input, through their commands and through their functions.
3. A test, committed before the code changes and unchanged by them, shows that results are the same.

## Non-goals

- Making the two tools behave alike. In particular, description-font does not learn touching pairs, and minimap-font does
  not start refusing lines with fewer gaps than spaces (W2), even though dropping words there looks wrong. A later item
  may change either; this one must not.
- Fixing the minimap `_words` docstring's claim by changing the code. The docstring is corrected to say what the code does.
- Sharing anything else: `learn`, `_fits`, `_settle`, `_agreed`, `_gaps`, `spacing`, `_solve` stay in their tools. The
  original request's "spacing per letter for the bold letters" is not part of the copied code (see the request).
- The reading code that also splits ink into pieces (`Font.read`, `TitleFont.readings`), which reads rather than learns.

## Design

**The shared module, `leafpeek/tools/letter_groups.py`.** It imports only numpy, `itertools.combinations`,
`collections.abc` and `leafpeek.engine.glyphs.columns`. It holds:

- `Placed = tuple[str, int, int]`: an entry (one letter, or two that touch) and its ink's columns, first and one past the
  last. Moved here from description_font.py.
- `same(a, b) -> bool`: two inks are the same shape and every pixel matches (today's minimap `_same`).
- `entries(word, pairs) -> list[list[str]]`: today's minimap `_units`, unchanged.
- `words(ink, text, touching) -> (pieces of each word, gaps at the spaces) | None`, where `touching` is keyword-only and
  required (no default, so neither tool can get the other's rules by forgetting it). With `touching=True` it applies
  minimap-font's rules exactly (W1 on the whole line; W2 not refused); with `touching=False`, description-font's exactly
  (W2 refused; W1 per word). The common part (the gaps, their order, the "widest gaps must be clear" test, the cut) is
  written once. Its docstring states both rules as the code applies them.
- `groupings(ink, runs, word, known, pairs=False) -> Iterator[list[Placed]]`: today's minimap `_groupings` loop and rules
  (G1 when `pairs`, G2 always), yielding the list of placed entries rather than `(inks, gaps)`. It stays a generator.

**minimap_font.py** keeps `_words(ink, text)` and `_groupings(ink, runs, word, known, pairs=False)` with their current
signatures and results, as thin wrappers: `_words` returns `letter_groups.words(ink, text, touching=True)`; `_groupings`
yields, for each placed list, `({c: ink[:, a:b] for c, a, b in placed}, [next[1] - prev[2] for prev, next in pairwise])`.
`_same` and `_units` are removed (no other module or test uses them). Keeping the wrappers means `learn` and
`tests/test_minimap_font.py` need no change.

**description_font.py** keeps `_words(ink, text)` and `_groupings(ink, runs, word, known)` as thin wrappers:
`_words` returns `letter_groups.words(ink, text, touching=False)`; `_groupings` returns
`letter_groups.groupings(ink, runs, word, {c: g for c, g in known.items() if len(c) != 2})`. Leaving out the
two-character entries is what keeps G2 from ever acting here, on every input: G2 looks only at two-character entries, and
the other rules that read `known` look up single letters only (the word's letters are single characters, and `pairs` is
never given). `Placed` is imported from the shared module, so every annotation that uses it is unchanged.

**The proof that results are unchanged** has three parts, all on data a test may read:

1. *A characterisation test*, `tests/test_letter_groups.py`, with its expected results in
   `tests/fixtures/letter_groups/expected.json`. It is committed first, with the expected results produced by today's
   code, and is not changed by the refactor. It runs fixed inputs through both tools and compares every result:
   - inputs: lines drawn from the shared title letters (`minimap.title_font()`), with and without touching pairs, as
     `tests/test_minimap_font.py` draws them; lines drawn from the bold letters as `tests/test_description_font.py` draws
     them; the title lines of the five committed Windows minimap crops (`tests/fixtures/windows/minimap-hidden-street-*`,
     `-victoria-road-perion-street-corner.png`, `-warning-street-the-swamp-of-despair-i.png`, through
     `minimap.title_lines`); the committed Windows bold name lines (`tests/fixtures/windows/bold14/*.png` with
     `names.json`); and hand-made inks that reach W1, W2 and G2 and the edges (no ink, one piece, one-letter words with
     pairs, two spaces in a row, equal widest gaps, a letter repeated in a word);
   - what is compared: each tool's `_words` and the full list from each tool's `_groupings` (minimap-font with `pairs`
     off and on, and with a known two-character entry; description-font with known letters and with a known
     two-character entry), each tool's `learn` (the letters file it gives, the words left unsettled or the report, the
     notes, or the text of the `SystemExit` or `Clash` it raises), and each command's `_run` with `--dry-run` (exit code
     and every printed line). The minimap command's `titled_lines` is replaced in the test by one that returns the
     crops' and drawn lines, since its real form reads recordings in the data folder. The description command reads the
     committed name lines (`FIXTURES`) and sample folders the test writes in its own temporary folder; its templates are
     copied to a temporary folder, as `tests/test_description_font.py` does.
   - Inks in the expected file are written as their shape and rows of `#` and `.`, so a difference can be read.
2. *A one-off comparison with the old code* during implement, not committed: a script in the scratch folder loads
   `minimap_font.py` and `description_font.py` as they are at the commit before the refactor (`git show`), and compares
   their `_words` and `_groupings` with the new ones on seeded random inks, texts and known letters (including
   two-character keys), at least 20,000 cases for each of the four functions. The count and the number of differences
   (which must be 0) go in the implement round's notes.
3. *Each kept difference is shown to be covered*: in a scratch copy, making each of W1, W2, G1 and G2 behave like the
   other tool's makes the characterisation test fail. This shows the test would catch a refactor that lost one.

The owner's own recordings are not needed for the proof. As an extra check outside the tests (it reads the data folder,
writes nothing there, and its output stays in the scratch folder), each command is run with `--dry-run` before and after on
what the data folder holds for them, and the two outputs are compared.

## Acceptance criteria

1. `leafpeek/tools/letter_groups.py` exists, begins with `from __future__ import annotations`, and defines `Placed`,
   `same`, `entries`, `words` and `groupings`. `words` has a required keyword-only `touching`.
2. `grep -nE "combinations|key=lambda i: -gaps|def _same|def _units" leafpeek/tools/minimap_font.py leafpeek/tools/description_font.py`
   prints nothing.
3. `tests/test_letter_groups.py` and `tests/fixtures/letter_groups/expected.json` are added in a commit that changes no
   file under `leafpeek/`, and the test passes at that commit.
4. The commit or commits that change `leafpeek/tools/` change neither file of criterion 3, and the test passes after them:
   `git diff <criterion 3's commit> HEAD -- tests/test_letter_groups.py tests/fixtures/letter_groups` is empty.
5. `tests/test_minimap_font.py`, `tests/test_description_font.py`, `tests/test_bold_edge.py`, `tests/test_windows_bold.py`,
   `tests/test_font_sets.py` and `tests/test_windows_fonts.py` are unchanged by this item and pass.
6. The characterisation test's inputs reach each of W1, W2, G1 and G2: the implement round lists, for each, the scratch
   change that makes that rule behave like the other tool's and the name of the test case that then fails.
7. The comparison with the old code (Design, proof part 2) ran at least 20,000 cases for each of the four functions with
   0 differences; the implement round gives the counts and the seed.
8. The expected file is under 1 MB and has LF line ends.
9. On the Mac: `.venv/bin/pytest` passes (any failure also failing at bf43ec1 is named as such), `.venv/bin/leafpeek
   check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.
10. Waits for a Windows session: `.venv\Scripts\pytest tests/test_letter_groups.py tests/test_minimap_font.py
    tests/test_description_font.py tests/test_windows_bold.py tests/test_windows_fonts.py` and then the whole suite pass
    on the Windows PC. Until then the implement round says this check has not been made.

## Risks

- **A difference missed.** The table above was built by reading and by trying examples; a fifth difference could hide in
  a corner neither found. Proof parts 2 (random cases against the old code) and 3 (each rule shown to be caught) are there
  for this. Random inks rarely hit W2 or G2 by chance, so the random generator must include few-piece lines with many
  short words, and known letters copied from the line's own pieces.
- **The expected file records today's quirks as correct.** W2's dropped words and the minimap docstring mismatch become
  part of the expected results. That is intended here; a later item that changes W2 changes the expected file on purpose.
- **The test on other computers.** The inputs are drawn arrays and committed PNG crops; nothing
  depends on the screen, the clock or the platform, so the expected file should hold on Windows too. That is not checked
  until criterion 10.
- **Speed.** `description_font._groupings` now builds one more dictionary per call (the filter). The description command
  already builds one there (`{**inks, **known}`, line 119); the cost is small next to the grouping itself.

## Decisions taken without the owner

- **One parameter for each difference, not a narrowed item.** The four differences are few, each belongs to one tool and
  maps onto a single switch: `touching` covers W1 and W2 (both are minimap-font's allowance for letters that touch;
  W2 is a side effect of it, kept for exact results), `pairs` covers G1 as it does today, and G2 is kept out of
  description-font by leaving two-character entries out of what it passes, rather than by a third switch. G3 is handled in
  minimap-font's wrapper. None of this needs the item to be narrowed.
- **The shared code lives in a new module in `leafpeek/tools/`**, not in `minimap_font.py` (which description-font already
  imports `frames` from) and not in `leafpeek/engine/glyphs.py` (which the running program loads; these rules are only for
  the learning tools).
- **The tools keep `_words` and `_groupings` as wrappers** so that the existing tests and callers stay untouched; criterion 5
  depends on it.
- **W2 is kept, not fixed.** It cannot be reached through the minimap command with any real title, and the request forbids
  changing results. It is noted here for a later item.
- **The Windows checks wait** for a Windows session and do not block review on the Mac: the shared code has no
  platform-specific branch and reads no files.

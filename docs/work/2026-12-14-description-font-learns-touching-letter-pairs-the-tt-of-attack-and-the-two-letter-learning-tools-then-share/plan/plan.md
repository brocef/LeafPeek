# Plan: description-font learns touching pairs; then the two letter tools share one grouping helper

Follows the spec (`spec/spec.md`). Base: origin/main at b3c177e, branch `b-letters`. The tests pass after every step.

## Step 0. A baseline over the owner's pictures (no repository change)

In the scratchpad (outside the repository and the data folder), a script reads, without writing, every recording and task
result of `~/LeafPeekData` with `description_font.from_pictures(..., "crossover", ...)` and pickles the name lines it finds
(ink, candidates, label) to the scratchpad. A second script loads a given copy of `description_font.py` (the one at
b3c177e, then the branch's) and runs `learn` over: the committed Windows lines alone; each source's lines with the
committed lines; and all of them together. It records, for each run, the letters written (entry, ink bytes, before, after,
the space) and each line's outcome, or the exception's type and message.

**Done when:** the baseline results file exists for b3c177e.

## Step 1. description-font: one touching pair per word, in a second pass

**Changes** `leafpeek/tools/description_font.py` and `tests/test_description_font.py`.

- `_words(ink, text, pairs=False)`: with `pairs`, a word may have one piece fewer than its letters.
- `_groupings(ink, runs, word, known, pairs=False)`: minimap-font's entry rules (`_units`; a pair is one piece, not a known
  entry's ink, wider than its known letters; a new letter never has a known pair's ink), returning placements as today.
  A function `_settled` gives the single-letter groupings and, only when there is none, those with a pair.
- `_fits(ink, text, known, pairs=False)`: in the second pass uses `_settled`.
- `_settle`: the first pass as today; when no candidate fits, a second pass with `pairs=True`; taken only when exactly one
  candidate fits in exactly one way; otherwise "several fit", or the first pass's reason.
- `_run`: pairs learned printed on their own line; the letters line counts and lists single letters only.
- Tests first, seen red: an Attack line taken with the pair once its other letters are known; `tt` learned only when two
  names agree; a line two candidates fit with single letters stays "several fit" though a pair would also fit; the three
  pair refusals and G2 on description `_fits`; `test_letters_that_touch_are_set_aside` becomes "several fit" with nothing
  known (and is renamed to say so); `_run` prints a learned pair.

**Done when:** `tests/test_description_font.py` and `tests/test_minimap_font.py` pass; the step 0 comparison over this
commit shows no change for any line taken or "several fit" before.

## Step 1b (added after the spec review). Pairs only after today's rounds, all or nothing

**Changes** `leafpeek/tools/description_font.py` (`learn` split into `_rounds` and `_written`; `_settle(..., pairs)`) and
`tests/test_description_font.py` (a pair line whose letter disagrees is set aside and the run learns as without it; a pair
line that agrees may let a "several fit" line be taken, with every earlier letter unchanged). The characterisation file is
written again from this code, with ink digests; it must differ from the step 3 file only by the digests.

**Done when:** both test files pass, and the new set-aside test fails on the step 1 code.

## Step 2. W2 and the empty word, in both copies

**Changes** `leafpeek/tools/minimap_font.py`, `leafpeek/tools/description_font.py` and both test files.

- Each `_words` raises `EmptyWord(ValueError)` (defined in minimap-font for now, imported by description-font; it moves to
  the shared module in step 4) naming the text, when a word is empty.
- `minimap_font._words` returns a reason (text) instead of None, and refuses W2 ("its ink has fewer gaps (N) than the text
  has spaces (M)"); the whole-line check keeps today's widest-gap message. `learn` stops with `SystemExit(f"{text!r}:
  {reason}")` and turns `EmptyWord` into `SystemExit` with its message and "nothing was written".
- Tests first, seen red: minimap `learn` over "a b" on one piece stops naming W2; both tools on "a  b", " ab" and "ab ".
  The minimap `_words` test that compares with None compares with the reason.

**Done when:** both test files pass.

## Step 3. The characterisation test and its expected file

**Creates** `tests/test_letter_groups.py` and `tests/fixtures/letter_groups_expected.json`.

- Synthetic letters drawn by the test (each a small block whose rows follow the letter's code, so two letters never share
  ink), and lines made from them with chosen gaps, touching pairs and split letters.
- Cases: `_words` of both tools (each on lines with: normal spaces; tied gaps; fewer gaps than spaces; a word short by one
  and by two pieces; an empty word); `_groupings` of both tools, minimap with and without `pairs`, with and without a known
  pair; description `_fits` in both passes; minimap `learn` (entries, each ink's size and pixel count, gaps, unsettled);
  description `learn` (entries with size, pixel count, before and after; the report).
- Each result recorded as placements and counts; exceptions (`SystemExit`, `Clash`, `ValueError`) as type and message.
- With `LEAFPEEK_WRITE_EXPECTED=1` the test writes the file (inside pytest, so `tests/conftest.py` guards it) and is
  skipped; without it, it compares.

**Done when:** the file is written on this commit's code, is under 100 KB, and the test passes without the variable.
Committed before step 4.

## Step 4. The merge

**Creates** `leafpeek/tools/letter_groups.py`; **changes** both tools.

- `words`, `groupings`, `settled`, `EmptyWord`, `same`, `units` move into the module from the two tools.
- minimap-font: `_words` = whole-line check + `words`; `_groupings` = a generator over `groupings` giving `(inks, gaps)`,
  `known` passed through; `learn` uses `settled` (its length guards dropped: they skip only cases where the loops find
  nothing anyway).
- description-font: `_words` = `words` + its per-word check; `_groupings` = `groupings`; `_settled` = `settled`.
- One comment above each tool's `_words` replaces the comparison table: what is shared, and W1, which stays.
- A test that changes `known` while each shared generator is running.

**Done when:** `tests/test_letter_groups.py` passes unchanged against the file of step 3; both tool test files pass;
`combinations(` and `order[:spaces]` appear in neither tool.

## Step 5. Comparison, records and documents

- The step 0 script over the branch: letters and outcomes compared with the baseline; counts to the implement round.
- `docs/capabilities/tools/description-font/tcw-capability.yaml`: the gaps text.
- Documentation Sync (one block): `CLAUDE.md` has no Documentation Sync section and the project declares no documentation
  entries. Still: design section 9 (the bold-letters paragraph, "a line whose letters touch is set aside") and
  `docs/recordings.md` ("The bold letters of descriptions' names") say pairs are learned as minimap-font's are.
- Full suite, `leafpeek check-rules leafpeek/`, `tcw validate`.

## Verification (what the tests cannot check)

- The Attack picture and the samples are on the Windows PC. Running the tool there (QA plan, scenario 1) waits for a
  Windows session; this item does not write the windows overlay.

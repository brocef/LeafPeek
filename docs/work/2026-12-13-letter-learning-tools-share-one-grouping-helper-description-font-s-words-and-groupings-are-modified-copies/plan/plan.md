# Plan: the letter-learning tools share one grouping helper

Follows the spec (`spec/spec.md`). The base is commit bf43ec1; "the base" below means that commit. Every step leaves the
whole suite passing. Every new Python file begins with `from __future__ import annotations`. Commands are run from the
repository with its `.venv`.

The order matters: the test that proves nothing changed is written and committed against the base code first (step 1),
and the code moves only after it (steps 2 and 3), so the expected results cannot have been produced by the new code.

## Step 1. The characterisation test, against today's code (commit on its own)

**Creates** `tests/test_letter_groups.py` and `tests/fixtures/letter_groups/expected.json`. Changes nothing under
`leafpeek/`.

`tests/test_letter_groups.py`:

- A module docstring saying what it checks (that both letter-learning tools give the results they gave at bf43ec1), and
  how to rewrite the expected file on purpose: `.venv/bin/python tests/test_letter_groups.py --write`, only when a change
  is meant to alter results, saying so in that change.
- Its own small drawing helpers, copied from the two existing tests rather than imported from them (the tests folder is
  not a package): `drawn`/`touching` from `tests/test_minimap_font.py` (shared title letters, `LETTER_GAP` 2,
  `SPACE_GAP` 5), and the bold `truth()` font and `drawn` from `tests/test_description_font.py`. They read only the
  shared letters (`minimap.title_font()` with the `crossover` set, `Font.load("bold14", "crossover")`), not the Windows
  overlays, so that later Windows learning does not disturb the expected results.
- `serial(value)`: turns any result into plain JSON: an array into `{"shape": [...], "rows": ["#..#", ...]}`, tuples into
  lists, dictionaries with their keys sorted, `TitleFont` into its `dump()`, sets into sorted lists.
- `observe(folder: Path) -> dict[str, object]`: every case, keyed by a case name that says what it is (for example
  `"minimap words: whole line one piece short (W1)"`). It uses `contextlib.redirect_stdout` and `unittest.mock.patch`, not
  pytest fixtures, so the same function runs under pytest and in `--write` mode. The cases:
  1. **Function level, minimap-font** (`minimap_font._words`, `minimap_font._groupings`, `minimap_font.learn`):
     - drawn lines: "Warning Street" with `Wa` touching, "Victoria Road" with `Vi` touching, "VWV" with `VW` touching,
       "Wm" touching, "Wa Vi" (two words, each one piece), "Wai" from "Wa" (two pieces short), and "Warning Street" with
       no letters touching; learned from `known_but("W", "V")` as in the existing test, and from an empty font;
     - the title lines of the five committed crops `tests/fixtures/windows/minimap-hidden-street-free-market-2.png`,
       `minimap-hidden-street-free-market-entrance.png`, `minimap-hidden-street-monkey-swamp-i-1x.png`,
       `minimap-victoria-road-perion-street-corner.png` and `minimap-warning-street-the-swamp-of-despair-i.png`, read
       with `pictures.read` and `minimap.title_lines(area, *minimap._button(area))`, with their titles, in that order: Hidden
       Street / Free Market <2>, Hidden Street / Free Market Entrance, Hidden Street / Monkey Swamp I, Victoria Road /
       Perion Street Corner, Warning Street / The Swamp of Despair I (each is in the maps table; the first three are the
       ones `tests/test_windows_fonts.py:184-186` reads), learned
       from an empty font, from the shared title font, and all five together;
     - hand-made inks (rows of `#`/`.` written in the test, three rows high): W1 ("ab cde" over pieces 1,1,1,4 with gaps
       1,1,5), W2 ("a b" over one piece), G2 (a new letter "x" whose ink equals a known entry "Wa"; with `pairs` off and
       on), no ink at all, a one-letter word with `pairs=True`, two spaces in a row ("a  b"), equal widest gaps, and a
       letter repeated in a word with two different inks;
     - for `_groupings`, the full list, with `pairs` off and on, for every word of every line above.
     A `SystemExit` is recorded as `{"exit": message}`.
  2. **Function level, description-font** (`description_font._words`, `description_font._groupings`, `description_font.learn`):
     - drawn lines from the bold `truth()` font for the twelve `NAMES` of `tests/test_description_font.py`, "Iron Oreo",
       "Red Hat" with candidates "Red Hat"/"Fur Hat", and a line with two letters drawn touching (the `r` and `o` of
       "Iron Ore" pushed together, as that test does);
     - the twelve committed name lines in `tests/fixtures/windows/bold14/` with the names `names.json` gives them, read
       with `description_font.ink_of` (the file list is fixed in the test, not globbed, so a later fixture does not change
       the case);
     - the same hand-made inks as for minimap-font, and the G2 ink with `known` holding "Wa" (here a grouping must be
       found, since description-font never applies G2);
     - `learn` with no letters, with `letters` from the shared bold font, and with `letters` holding a two-character key;
       recorded as `{"letters": ..., "report": ..., "notes": ...}` or `{"clash": message}`.
  3. **Command level, minimap-font**: `minimap_font._run` with `--dry-run`, once with `--font-set crossover` and once with
     `--font-set windows`, with `minimap_font.titled_lines` patched to return the five crops' lines for the titles given,
     and `glyphs.TEMPLATES` patched to a copy in `folder` with the `windows/` overlay files removed (then
     `glyphs.clear_caches()` before and after). A run where nothing fits (a crop's lines given the wrong title) is
     included. Recorded: the exit code or `SystemExit` message, and the printed lines.
  4. **Command level, description-font**: `description_font._run` with `--font-set windows --dry-run`, with
     `description_font.FIXTURES` patched to a folder in `folder` holding copies of the twelve committed name lines and
     their `names.json` (under `windows/bold14/`), `glyphs.TEMPLATES` patched as above; once with no sources, and once
     with a samples folder the test writes in `folder` (drawn lines, as `samples()` in `tests/test_description_font.py`
     writes them), including one sample with touching letters. Recorded: exit code and printed lines.
- `test_results_are_unchanged(case)`: parametrized over the case names in the expected file; compares `observe()`'s
  result for that case with the expected one. `observe()` runs once per test run (a module-scoped fixture using
  `tmp_path_factory`). A second test checks that `observe()` gives no case missing from the expected file and none extra.
- `if __name__ == "__main__"` with `--write`: runs `observe()` in a `tempfile.TemporaryDirectory()` and writes the expected
  file with `json.dumps(..., indent=1, sort_keys=True)`, UTF-8, `newline="\n"`.

**Done when**: `.venv/bin/python tests/test_letter_groups.py --write` run twice gives byte-identical files;
`.venv/bin/pytest tests/test_letter_groups.py` passes; the file is under 1 MB (`wc -c`); `git diff --stat` shows only the
two new files; the whole suite passes. Commit, and record the commit id; criterion 3 and 4 refer to it.

## Step 2. The shared module, and minimap-font moved onto it

**Creates** `leafpeek/tools/letter_groups.py`. **Changes** `leafpeek/tools/minimap_font.py`.

`letter_groups.py` (module docstring: what the two learning tools share, and that each difference between them is a
switch chosen by the tool):

- `Placed = tuple[str, int, int]`.
- `same(a, b)`: today's `minimap_font._same`, unchanged.
- `entries(word, pairs)`: today's `minimap_font._units`, unchanged.
- `words(ink, text, *, touching)`, written as one function:

  ```
  runs = columns(ink)
  words = text.split(" ")
  spaces = len(words) - 1
  gaps = [b[0] - a[1] for a, b in zip(runs, runs[1:])]
  if touching:
      if len(runs) < len(text.replace(" ", "")) - (spaces + 1):   # W1, minimap-font: the whole line
          return None
  elif len(gaps) < spaces:                                         # W2, description-font only
      return None
  order = sorted(range(len(gaps)), key=lambda i: -gaps[i])
  if spaces and len(gaps) > spaces and gaps[order[spaces - 1]] <= gaps[order[spaces]]:
      return None
  cuts = sorted(order[:spaces])
  found, start = [], 0
  for cut in cuts:
      found.append(runs[start:cut + 1])
      start = cut + 1
  found.append(runs[start:])
  if not touching and any(len(pieces) < len(word) for pieces, word in zip(found, words)):   # W1, description-font
      return None
  return found, [gaps[c] for c in cuts]
  ```

  Every early `None` in both copies is reached by the same inputs here, since each copy's tests return None and the
  order of those tests does not change which inputs give None. The docstring states both rules, including that with
  `touching` a line with fewer gaps than spaces is cut at every gap it has (W2), and that the allowance is for the whole
  line, not one piece per word.
- `groupings(ink, runs, word, known, pairs=False) -> Iterator[list[Placed]]`: today's `minimap_font._groupings` loop,
  rules and order, unchanged except that each fitting grouping is yielded as
  `[(c, runs[a][0], runs[b - 1][1]) for c, a, b in zip(units, bounds, bounds[1:])]` (built as it goes, as
  description-font's is). `known` is typed `Mapping[str, np.ndarray]`.

`minimap_font.py`:

- Imports `letter_groups`; removes `_same`, `_units`, the old `_words` and `_groupings` bodies, and the
  `from itertools import combinations` import.
- `_words(ink, text)` returns `letter_groups.words(ink, text, touching=True)`; its docstring says it is the minimap's rule
  and points at `letter_groups.words`.
- `_groupings(ink, runs, word, known, pairs=False)` keeps its signature and docstring and yields, for each `placed`:
  `({c: ink[:, a:b] for c, a, b in placed}, [nxt[1] - prev[2] for prev, nxt in pairwise(placed)])` (`itertools.pairwise`).
- The module docstring is unchanged (it describes behaviour, which does not change).

**Done when**: `.venv/bin/pytest tests/test_letter_groups.py tests/test_minimap_font.py tests/test_font_sets.py
tests/test_windows_fonts.py` passes with neither test file changed; the whole suite passes.

## Step 3. description-font moved onto the shared module

**Changes** `leafpeek/tools/description_font.py`.

- Imports `letter_groups` and `Placed` from it; removes its own `Placed` line, the old `_words` and `_groupings` bodies, and
  `from itertools import combinations`.
- `_words(ink, text)` returns `letter_groups.words(ink, text, touching=False)`.
- `_groupings(ink, runs, word, known)` keeps its signature and returns
  `letter_groups.groupings(ink, runs, word, {c: g for c, g in known.items() if len(c) != 2})`, with a comment saying the
  two-character entries are left out so that the rule about a new letter with a pair's ink (which belongs to minimap-font's
  titles) never applies to the bold letters.
- `_fits` and everything else unchanged.

**Done when**: `.venv/bin/pytest tests/test_letter_groups.py tests/test_description_font.py tests/test_bold_edge.py
tests/test_windows_bold.py` passes with none of those files changed; `grep -nE "combinations|key=lambda i: -gaps|def
_same|def _units" leafpeek/tools/minimap_font.py leafpeek/tools/description_font.py` prints nothing; the whole suite
passes. Steps 2 and 3 may share one commit; neither may touch the files of step 1
(`git diff <step 1 commit> HEAD -- tests/test_letter_groups.py tests/fixtures/letter_groups` is empty).

## Step 4. The comparison with the old code (not committed)

**Creates** only `compare_old.py` in the session's scratch folder.

- Writes `git show bf43ec1:leafpeek/tools/minimap_font.py` and `git show bf43ec1:leafpeek/tools/description_font.py` to
  `old_minimap_font.py` and `old_description_font.py` in the scratch folder and loads them with
  `importlib.util.spec_from_file_location`.
- With `random.Random(20261214)`, builds at least 20,000 cases and compares, for each, old and new: minimap `_words`,
  description `_words`, minimap `_groupings` (with `pairs` off and on, the full list, inks compared by shape and bytes),
  description `_groupings` (the full list). The generator:
  - inks 3 rows high, made of 0 to 8 pieces, each piece one of four fixed patterns of width 1 to 3, so the same ink recurs;
    gaps between pieces 1 to 6, with equal widest gaps on purpose in some cases;
  - texts of 1 to 4 words of 0 to 4 letters from "abW", joined by one space or, sometimes, two; one case in five has far
    fewer pieces than letters (to reach W1 and W2);
  - `known`: a random subset of letters, each given one of the four patterns or the ink of two neighbouring pieces
    together; one case in four also has a two-character key such as "Wa" whose ink is one of the patterns (to reach G2).
- Prints the number of cases for each function, how many reached W1, W2, G1 and G2 (counted from where old minimap and
  old description results differ from each other), and the number of old-against-new differences, which must be 0.

**Done when**: the script reports 0 differences, at least 20,000 cases per function, and a nonzero count for each of W1,
W2, G1 and G2. The counts, the seed and the script's text go in the implement round's notes.

## Step 5. Each kept difference is caught by the test (not committed)

**Changes**, in turn and each undone with `git checkout -- leafpeek/tools/` before the next, `leafpeek/tools/letter_groups.py`
or a tool's wrapper:

1. W1: under `touching=True`, use the per-word check instead of the whole-line one.
2. W2: refuse `len(gaps) < spaces` under `touching=True` too.
3. G1: make `entries` ignore `pairs`.
4. G2 in minimap-font: remove the rule about a new letter with a pair's ink.
5. G2 in description-font: pass `known` unfiltered in `description_font._groupings`.

**Done when**: for each of the five, `.venv/bin/pytest tests/test_letter_groups.py` fails, and the implement round lists
which case names failed for each. If one passes, the corpus misses that difference: add a case to step 1's corpus by
returning to the base code (a new commit on top of step 1's, made with steps 2 and 3 undone, regenerating the expected
file with the base code), and run steps 2 to 5 again.

## Step 6. Whole checks

**Changes** nothing.

- `.venv/bin/pytest` passes. A failure is compared with the base: one that also fails at bf43ec1 is named as such in the
  implement round, not fixed here.
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `head -n 20` of `leafpeek/tools/letter_groups.py` and `tests/test_letter_groups.py` shows
  `from __future__ import annotations`.
- `tcw validate` reports 0 errors.
- `git diff --check` is clean and the new files have LF line ends (`git ls-files --eol`).

## Documentation Sync

Evaluated 2026-12-14. `CLAUDE.md` has no Documentation Sync section and `tcw work docs` reports that the project declares
no documentation entries. The standing rule in `CLAUDE.md` (keep `docs/design.md` up to date when a decision changes)
does not fire: no decision about either tool changes. `docs/design.md:1227` says `description-font`
(`leafpeek/tools/description_font.py`) "cuts the name's exact-white ink at each name's spaces and groups each word's pieces
into its letters", which stays true of the command. README.md lists the commands, which do not change. No capability record
changes (spec, Capability changes). So no documentation step is scheduled; the implement round confirms by
`grep -rn "_words\|_groupings\|_units" docs/*.md README.md` printing nothing new.

## Verification (what the tests cannot check)

- **Windows, waiting for a Windows session.** On the Windows PC: `.venv\Scripts\pytest tests/test_letter_groups.py
  tests/test_minimap_font.py tests/test_description_font.py tests/test_windows_bold.py tests/test_windows_fonts.py`, then the
  whole suite. The expected file must hold there unchanged (it should: nothing in it depends on the platform). Until this
  runs, the implement and review rounds say it has not. It does not block review on the Mac, because the moved code has no
  platform-specific branch and reads no files.
- **The owner's own pictures, on the Mac (outside the tests).** Before step 2 and after step 3, run
  `leafpeek description-font --font-set windows --dry-run` on what the data folder holds for it (`samples/bold14`, and the
  task results the bold-letters item used, if present) and `leafpeek minimap-font --dry-run --title ...` with the
  recordings and titles the minimap touching-pairs item used, if present. Save each output to the scratch folder (never to
  the repository) and compare before and after; they must be identical. Nothing is written in the data folder (every run is
  a dry run). If the data folder holds none of these, the implement round says so. The same runs on the Windows PC wait
  for the Windows session.
- **QA**: the QA plan comment of 2026-12-14 (no product change; the same dry runs give the same output).

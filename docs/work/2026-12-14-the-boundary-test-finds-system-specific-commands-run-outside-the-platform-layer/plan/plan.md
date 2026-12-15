# Plan: check-rules and the boundary test find commands, ordinary-named packages, and two more "is this Windows?" forms

The spec is beside this file. The steps keep the suite passing after each one. The riskiest change, the name table holding
`command:<word>` values (step 3), comes after the simpler call-site check and its tests exist, and before it the comparison
script is written (step 1) so that every step can be checked against origin/main's copy.

## Steps

1. **Comparison scripts** (scratchpad only, not committed). `compare_boundary.py`: loads origin/main's
   tests/test_os_boundary.py (from `git show origin/main:tests/test_os_boundary.py`, written to the scratchpad) and the
   worktree's, runs `sites_in`, `starts_in`, `console_events_in` and `picture_calls_in` over every `.py` file in leafpeek/
   (platform/ included) and tests/, and also over every source in both files' `NEW_SITES` and their must-not-report
   sources, and prints each difference. `compare_rules.py`: the same for `rules.scan` (origin/main's rules.py against the
   worktree's) over leafpeek/, examples/, tools/, tests/, the virtual environment's site-packages and the standard library,
   printing the count with each and every added or lost result. Done when both run and print no difference before any code
   change.
2. **Boundary test, call-site commands** (tests/test_os_boundary.py). Add `COMMANDS`, `RUN_FUNCTIONS`, `_command_word`
   (text, f-string, list/tuple with its first item or `*x`, `a + b`, dictionary and subscript; names come in step 3) and, in
   `_Finder.visit_Call`, the check of the first positional argument or `args`/`command`/`cmd`, plus
   `processes().start`. First add the `NEW_SITES` entries of acceptance criterion 1 that use a literal at the call and the
   must-not-report sources of criterion 2, run them and watch them fail; then the code. Done when
   `pytest tests/test_os_boundary.py` passes and `compare_boundary.py` shows only the new `"<word> command"` kinds (expected in
   leafpeek/platform/ and tests/ only).
3. **Boundary test, commands held in a name** (tests/test_os_boundary.py). `_stands_for` returns `command:<word>` for a value
   `_command_word` reads a command from; `_command_word` reads a `Name` through `self.names`. Tests first: the
   name-assigned, `[*base, p]`, another-function and reassigned cases of criteria 1 and 2, each seen red. Done when the file
   passes and `compare_boundary.py` shows no difference outside the new kind.
4. **Boundary test, the two comparisons** (tests/test_os_boundary.py, `visit_Compare`): the container side for separators
   and the start method read back. Tests first (criterion 1's separator and start-method entries, criterion 2's
   `os.sep in parts`, `== "spawn"`, `!= "spawn"`, not compared), seen red. Check over site-packages that no other library
   defines a method named `get_start_method` (grep), as the spec assumes. Done when the file passes and the comparison shows
   only new lines of the two widened kinds, all in `NEW_SITES` sources.
5. **Boundary test docstring** (tests/test_os_boundary.py lines 1-14): add one sentence on commands run outside the platform
   layer and that a command held in a parameter is not followed.
6. **check-rules** (leafpeek/tools/rules.py): `IMPORTED_PACKAGES`, `COMMAND_WORDS` (with `gps` also added to
   `FORBIDDEN_NAMES`), `COMMAND_ONLY`, the three patterns, and `find_names` merging every pattern's matches in the order they
   appear in the line (the case-sensitive pattern no longer holds the command words, so no position is found twice; a word found at two
   positions is reported twice, as `ReadWriteMemory` is today). Tests first
   in tests/test_rules.py (criteria 4 and 5, parametrized), seen red; then the code. Done when tests/test_rules.py passes
   unchanged plus the new tests, `PYTHONPATH=$PWD leafpeek check-rules leafpeek/` exits 0, and `compare_rules.py` lists only
   added results (expected, from the spec's measurement: two, Pygments' `get-process` in lisp.py:1882 and `gps` in
   shell.py:687; `gwmi` is not on the list).
7. **Records**: docs/capabilities/tools/check-rules/description.md says what the scan now finds and what still slips past.

## Documentation Sync

CLAUDE.md has no Documentation Sync entries; the documents that state the checks' limits are named by the spec (goal 6):

8. rules.py's docstring (with step 6), docs/design.md section 2's "How the rules are checked" bullet (lines 127-141),
   docs/design.md section 14's "Boundary test" line (1818-1821: add commands run outside the platform layer, and drop the
   stale "one exception, the opener in desktop.py, is listed in the test", since `STARTS_ALLOWED` is empty),
   docs/plugins.md:24, and the capability description (step 7). README.md:89 already says "system functions, packages and
   commands" and does not change.

## Verification

- Full suite: `PYTHONPATH=$PWD /Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest -q -p no:cacheprovider tests`.
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no errors.
- Both comparison scripts' output, with counts, goes in the implement round.
- Each new test seen red before its code (or, where it passes first, the rule broken by hand and the test seen red).
- Not checked by tests: Windows. The boundary test reads source text and runs the same on any system.

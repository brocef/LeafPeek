# Spec: tools/test.py with an option that only prints runs one pass

## Capability changes

None. `tools/test.py` is a tool for people working on LeafPeek, not something a player uses. `capabilities.yaml` declares
nothing, and no taxonomy term changes.

## Problem

`tools/test.py` runs pytest twice: the parallel pass, then the timing pass (`-m timing -n 0`). `passes` (tools/test.py,
lines 165-178) leaves the timing pass out only when the arguments ask for one process (`-n 0`, line 170). Every other
option is kept out of the timing pass (lines 173-178), so `--help` reaches the parallel pass only. That pass prints the
help; the timing pass then runs the timing tests for real (`main`, lines 197-203). On the real tree this takes about
12 seconds.

The same happens with every pytest option that makes pytest print something and run no test. Checked on 2026-12-21 in a
small tree (a plain test and a timing test, with this `tools/test.py`): with each of `--help`, `-h`, `-xh`, `-V`,
`--version`, `--markers`, `--fixtures`, `--fixtures-per-test`, `--co`, `--collect-only`, `--cache-show` and
`--setup-plan`, the script printed "The timing tests, in one process:" and then "1 passed, 1 deselected".

## Goals

- When the arguments hold an option that only prints, `tools/test.py` runs the parallel pass alone and exits with its
  code, as it already does for `-n 0`.
- These options count as "only print", in every spelling pytest accepts (pytest 9.2.0 turns off abbreviations,
  `allow_abbrev=False` in `_pytest/config/argparsing.py`, line 508, so only the full spellings exist):
  - `-h`, `--help` (`_pytest/helpconfig.py`, line 74): prints the help.
  - `-V`, `--version` (`helpconfig.py`, line 65): prints the version.
  - `--markers` (`_pytest/mark/__init__.py`, line 120): prints the markers.
  - `--fixtures`, `--funcargs`, `--fixtures-per-test` (`_pytest/fixtures.py`, lines 1668 and 1677): print fixtures.
  - `--collect-only`, `--collectonly`, `--co` (`_pytest/main.py`, lines 154-156): list the tests.
  - `--cache-show` (`_pytest/cacheprovider.py`, line 521): prints the cache.
- Short options written together count too: `-xh` is `-x -h`, `-qV` is `-q -V`.

**Why these, and why leaving the timing pass out is enough for each.** None of them runs a test, so the timing pass
can only add tests run that nobody asked for. What the first pass prints is already whole:

- The help, the version, the markers and the cache do not depend on which tests are chosen.
- `--collect-only` turns pytest-xdist off (`xdist/plugin.py`, lines 385-387), so the first pass collects in one process.
  The tree's conftest leaves timing tests out only in a worker (`tests/conftest.py`, lines 444-448), so the list already
  holds them. Checked: `pytest --co -q tests/test_game_tables.py` lists the timing test `test_lookups_are_quick`.
- `--fixtures` and `--fixtures-per-test` read the same files in both passes; a second pass would print the same again.

## Non-goals

- `--setup-plan` and `--setup-only`. In a run with workers, the workers leave the timing tests out, so leaving the timing
  pass out would drop the timing tests from the plan. The right change there is to give the option to the timing pass
  as well, which is a different change. `--setup-only` also runs fixtures, so it does not only print.
- Options that print more but still run tests (`--debug`, `--trace-config`, `--durations`, `-v`): unchanged.
- The rest of how `passes` splits arguments, and the exit-code rules in `exit_code`.

**Sweep.** `tools/test.py` is the only place in the repository that runs pytest more than once for one command:
`grep -rn -E '"-m", "pytest"|pytest\.main\('` over `tools/`, `leafpeek/` and `tests/` finds only its line 197.

## Design

- `tools/test.py` keeps a fixed list of the option names above, next to `VALUE_IS_A_PATH`.
- `passes` returns no timing pass (`None`) when any part of the command line names one of them, the same way it does for
  `-n 0`. `main` and `exit_code` already handle `None`: the script runs one pass and exits with its code.
- A part names the options of its letters when short options are written together. Only the letters standing before a
  value count, so a value such as `-k h` or `-ph` is never taken for `-h`, and nothing after `--` counts.
- The script's docstring and CONTRIBUTING.md ("Running the tests") say that such an option runs the first pass alone.

## Acceptance criteria

1. For each of `--help`, `-h`, `-V`, `--version`, `--markers`, `--fixtures`, `--funcargs`, `--fixtures-per-test`,
   `--co`, `--collect-only`, `--collectonly` and `--cache-show`, and for `-xh` and `-qV`, `passes` returns the arguments
   unchanged for the parallel pass and `None` for the timing pass.
2. Run as a program in a small tree that holds a timing test, `tools/test.py --help` prints pytest's help, never prints
   "The timing tests, in one process:" nor a "passed" count, and exits 0. The same holds for `--co`.
3. `-k h`, `-kh`, `-ph`, `-p h` and `-- -h` keep the timing pass.
4. `--setup-plan` keeps the timing pass, as today.
5. Every name in the list is an option of the installed pytest (the `--cache-show` check is skipped in a run that left
   out the cache plugin, as the existing tests in `tests/test_tools_test.py` do).
6. The tests in criteria 1 and 2 fail on the code before the change.
7. The script's docstring and CONTRIBUTING.md name the rule.

## Risks

- **A future pytest adds or renames such an option.** A new one would run the timing pass needlessly again, as today;
  criterion 5 catches a rename or removal.
- **A letter taken for `-h` by mistake.** Criterion 3 covers values that contain `h` or `V`.

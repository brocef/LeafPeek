# Implement round 1: every leafpeek command except host-process limits NumPy's OpenBLAS threads

The first implement round; there is no earlier rejection to answer. Before it, the spec and plan were revised after their
review (comment 20261214T171113Z: Codex ACCEPT; the adversarial spec reviewer READY with seven points, decided below).

## What was done, step by step

**Before step 1: the review's decisions written into the spec and plan.**

- Spec decision 1: the reason for leaving `host-process` alone is corrected. The plugins item left the server's memory to
  whoever builds the server; keeping it unlimited here is only to stay inside this item's request, and limiting it too
  (option C) is cheap and for the server item to decide. Non-goals, Risks and Autonomous decisions say the same.
- Spec Tests and plan: the sentence saying pytest's environment is not changed is corrected (it was in the spec's Tests
  paragraph; the plan never said it, but now says why the fixture is needed). A fixture in tests/conftest.py and its tests
  are added (plan step 1a', spec criterion 8).
- Spec Risks and plan step 1: the guess in `limit_threads` (first argument not starting with `-`) holds only while no
  top-level option takes a value; a comment at the guess and a test say so (criterion 8). The Windows criterion is now 10.

**Step 1a: tests first** (tests/test_cli_openblas.py). As the plan says: `EVERY_COMMAND` and
`test_every_registered_command_but_host_process_starts_openblas_with_one_thread` (reads `_commands()`, so later commands are
covered), `test_argument_shapes` (replacing the run/record/browser-app test and `test_other_commands_leave_it_alone`),
`test_a_value_already_set_is_kept` (now `browser-share` "4" and `host-process` "2"), the through-`main` test with
`browser-share`, `overlay`, `--version`, `info --help` (now "1") and `host-process --help` (None). Added from the review:
`test_no_top_level_option_takes_a_value` (every action of the parser itself other than the subcommands has `nargs == 0`),
`test_main_in_pytest_s_process_sets_the_setting` and `test_after_main_the_setting_is_put_back`.

Seen failing, before any change to cli.py or conftest.py: 9 failed, 13 passed, 1 skipped. The failures were exactly the
cases expecting "1" outside the old `LIMITED`: the every-command test, `test_argument_shapes` for `[]`, `["--version"]` and
`["read", "host-process"]`, the through-`main` cases for `browser-share`, `overlay`, `--version` and `info --help`; and
`test_main_in_pytest_s_process_sets_the_setting` (its "put back" partner was skipped because it depends on it). Every
`host-process` case and every `run`, `record` and `browser-app` case passed.

`test_no_top_level_option_takes_a_value` passed on its first run (it checks today's parser), so its behaviour was broken on
purpose: with a temporary `parser.add_argument("--profile")` in `build_parser` it failed. With the conftest fixture turned
off (not automatic), `test_after_main_the_setting_is_put_back` failed with `'1' == None`. Both changes were then undone.

**Step 1b: the rule** (leafpeek/cli.py). `LIMITED` is replaced by `UNLIMITED = ("host-process",)` with its comment;
`limit_threads` sets the variable with `setdefault` unless the command is in `UNLIMITED`; its docstring says every command
but `host-process`, why, that plugins inherit it, that a set value is kept and that it must run before NumPy is imported. A
comment at the guess names the test that guards it. `main` is unchanged.

**Step 1a': the fixture** (tests/conftest.py). `_openblas_put_back`, automatic, saves `OPENBLAS_NUM_THREADS` before each test
and puts it back after (its old value, or no variable).

**Step 2: the documents.** docs/design.md section 12: the sentence now names every command except `host-process`, says no
command uses NumPy's matrix arithmetic, and that a developer who needs more threads sets the variable first. docs/plugins.md
"NumPy's threads" was read and is still true unchanged: under the `leafpeek` command only `run` and `browser-app` start
plugins.

## Test results (run just now)

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_cli_openblas.py`: 23 passed.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, from the worktree): 2906 passed, 46 skipped in 15 min 40 s.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `grep -rn "LIMITED\b" leafpeek tests`: only `UNLIMITED` (cli.py:44 and :58).

## What the plan or spec got wrong

- **The fixture could not use `monkeypatch`, as the orchestrator's note and the first wording of step 1a' said.**
  `monkeypatch.delenv(name, raising=False)` on a variable that is not set records nothing, so at the end of the test it would
  not remove a `1` that `main` set afterwards with `os.environ.setdefault`. The fixture is a plain one that yields and puts the
  old value (or no variable) back itself. The plan says so now.
- **The plan's "seen failing" list left out one test**: `test_main_in_pytest_s_process_sets_the_setting`, added after the
  review, also failed before the change (main did not set the variable for `--version`). That is the expected red, not a
  surprise.
- **The test names for the fixture** in the plan were changed to the ones written
  (`test_main_in_pytest_s_process_sets_the_setting`, `test_after_main_the_setting_is_put_back`); the plan says so now.
- The spec's sentence "so pytest's own environment is not changed" was wrong once other tests call `main` in pytest's
  process (review point 1); corrected before building.

## Records changed

No capability or taxonomy record (`capabilities.yaml` declares nothing; nothing a player can do changes). docs/design.md
section 12 changed. CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`; README.md
does not mention the limit.

## Autonomous decisions

The owner is away; decided by the orchestrator after the spec and plan review:

1. Accepted (adversarial spec reviewer, point 1): an automatic fixture in tests/conftest.py puts `OPENBLAS_NUM_THREADS` back
   after each test, since many tests call `main` in pytest's own process; the sentence saying pytest's environment is not
   changed is corrected.
2. Decided (point 2): `host-process` stays unlimited (option B), but spec decision 1's reason is corrected: the earlier item
   left server memory to whoever builds the server; keeping it unlimited is only to stay inside this item's request;
   limiting it too (option C) is cheap and for the server item to decide. Noted in Risks.
3. Accepted (point 3): a comment at the first-word guess in cli.py, and a test, stating that no top-level option may take a
   value or the guess breaks.
4. Points 4-7: no change (the References' `leafpeek.work/...` form is how TCW writes item ids).
5. Taken while building: the fixture is a plain yielding fixture rather than `monkeypatch` (reason above).

## Waiting for a Windows session

Criterion 10 and QA plan scenarios 1-4 wait for a Windows session on the Windows PC: running
`.venv\Scripts\pytest tests/test_cli_openblas.py` there, and measuring the committed memory of LeafPeek's own Python under
`leafpeek browser-share` (and `leafpeek read` following the game) with the variable unset and set to 16, and of
`leafpeek host-process` with it unset. No Windows session was running during this round. The rule has no Windows-specific
code; on this Mac NumPy uses Accelerate, so nothing changes here.

# Plan: every leafpeek command except host-process limits NumPy's OpenBLAS threads

One code step (tests first, seen failing, then the rule) and one document step. Each leaves the suite passing. No new files; no platform-specific code (spec decision 2).

The cases that check the setting each run in a fresh Python, so they see a clean environment and can check that NumPy is not
yet imported. That does not keep pytest's own environment unchanged: other tests call `main` in pytest's process, and after
this change `main` sets the variable there; step 1a' puts it back after each test.

## Step 1: the tests, then the rule in cli.py

Files: `tests/test_cli_openblas.py`, `tests/conftest.py` and `leafpeek/cli.py` (changed). The tests are written first and seen failing; the
rule follows in the same step, so the step ends with the suite passing.

**1a. Tests** (`tests/test_cli_openblas.py`). Its module docstring says every command but `host-process`.

- A script constant `EVERY_COMMAND`, run in one fresh Python (`subprocess.run([sys.executable, "-c", ...])`, timeout 60,
  `check=True`, environment without `OPENBLAS_NUM_THREADS`, as `limited` does today):
  `import leafpeek.cli`; record `"numpy" in sys.modules`; `names = [entry[0] for entry in leafpeek.cli._commands()]`; for each
  name: `os.environ.pop("OPENBLAS_NUM_THREADS", None)`, `leafpeek.cli.limit_threads([name])`, record
  `os.environ.get("OPENBLAS_NUM_THREADS")`; print JSON `{"numpy_first": ..., "seen": {name: value}}`.
  `test_every_registered_command_but_host_process_starts_openblas_with_one_thread` asserts `numpy_first` is false, that
  `len(seen) >= 19` and `"host-process" in seen`, that `seen["host-process"] is None`, and that every other value is `"1"`
  (acceptance criteria 1 and 5).
- `test_run_record_and_browser_app_start_openblas_with_one_thread` becomes `test_argument_shapes`, parametrized over
  `([], "1")`, `(["--version"], "1")`, `(["--debug", "run"], "1")`, `(["run", "--page"], "1")`,
  `(["record", "--seconds", "5"], "1")`, `(["read", "host-process"], "1")`, `(["browser-app"], "1")`,
  `(["host-process", "players/17"], None)`, `(["--debug", "host-process"], None)`, using the existing `limited` helper
  (criterion 2).
- `test_other_commands_leave_it_alone` is removed (its cases are now in `test_argument_shapes`, with the new answers).
- `test_a_value_already_set_is_kept`: `limited(["browser-share"], already="4") == "4"` and
  `limited(["host-process"], already="2") == "2"` (criterion 3).
- `test_through_main_numpy_is_first_imported_after_the_setting` is parametrized over `run`, `record`, `browser-app`,
  `browser-share`, `overlay` (each with `--help`) and `["--version"]` expecting `"1"`, `["info", "--help"]` expecting `"1"`
  (not a command; argparse exits after NumPy is imported), and `["host-process", "--help"]` expecting `None`
  (criterion 4). The script already catches `SystemExit`, which `--version` and `--help` raise.
- `test_a_plugin_starts_with_the_core_s_setting_and_without_numpy` is unchanged.
- `test_no_top_level_option_takes_a_value`: every action of `leafpeek.cli.build_parser()` itself, other than the
  subcommands, has `nargs == 0` (`--help` and `--version` do), so the first word not starting with `-` is the command
  (spec Risks; criterion 8). It runs in pytest's own process: building the parser imports NumPy, which is harmless there.

**1a'. The fixture** (`tests/conftest.py`). An automatic fixture `_openblas_put_back` that saves `OPENBLAS_NUM_THREADS`
before each test and puts it back after: its old value, or no variable when there was none. It is a plain fixture that
yields, not `monkeypatch`: `monkeypatch.delenv(..., raising=False)` on a variable that is not set records nothing, so it
would not remove a `1` that `main` later set with `os.environ.setdefault`. Pytest's process itself loaded NumPy long before, so the
variable no longer matters to it; what matters is that later tests and the programs they start do not inherit a `1` that
an earlier test's `main` left behind. A test in `tests/test_cli_openblas.py` checks it:
`test_main_in_pytest_s_process_sets_the_setting` calls `leafpeek.cli.main(["--version"])` (catching `SystemExit`) with the
variable removed by `monkeypatch` and finds it `"1"`, and `test_after_main_the_setting_is_put_back`, run after it, finds it
as it was when the file was collected. (The
second test relies on file order, which pytest keeps.)

Seen failing: `.venv/bin/pytest tests/test_cli_openblas.py` fails only in the new or changed cases that expect `"1"` for a
command outside today's `LIMITED` (for example `browser-share`, `overlay`, `--version`, `[]`), and every `host-process` case
and every case for `run`, `record` and `browser-app` passes. Record that failing run in the implement round.

**1b. The rule** (`leafpeek/cli.py`).

- `LIMITED = (...)` (line 44) is replaced by
  `UNLIMITED = ("host-process",)  # runs on a server, not beside the game: left alone (the plugins-on-Windows item)`.
- `limit_threads`: `if command not in UNLIMITED: os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")`, with `command` found as
  today (`None` when there is none, which is limited). Docstring: every `leafpeek` command but `host-process`; NumPy's
  OpenBLAS starts one thread instead of one per logical processor, since each reserves memory on the game's computer as soon
  as NumPy is imported and no command uses NumPy's matrix arithmetic; plugins inherit it (docs/plugins.md, "NumPy's
  threads"); a value already set is kept; it must run before NumPy is first imported.
- `main` unchanged (its comment "first: before anything imports NumPy" stays true).
- A comment at the guess (`command = next(...)`) says it holds only while no top-level option takes a value, and names
  `test_no_top_level_option_takes_a_value`.

Done when: `.venv/bin/pytest tests/test_cli_openblas.py` passes; `grep -rn "LIMITED\b" leafpeek tests` shows only
`UNLIMITED` (criterion 6); the whole suite `.venv/bin/pytest` passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0
(criterion 8).

## Step 2: the documents

File: `docs/design.md` (changed), section 12, the sentence at today's lines 1535-1538: "For every `leafpeek` command except
`leafpeek host-process`, NumPy's OpenBLAS starts one thread unless `OPENBLAS_NUM_THREADS` is already set: on Windows that
keeps about 480 MB less memory committed in each, and as much again in each plugin, which inherits the setting (a plugin can
raise it for itself: docs/plugins.md, \"NumPy's threads\"). None of LeafPeek's commands uses NumPy's matrix arithmetic, so
none loses anything; a developer who needs more threads sets the variable before starting the command. `leafpeek
host-process` runs on a server and is left alone."

docs/plugins.md: read "NumPy's threads" (lines 76-96) and confirm it is still true unchanged: only `run` and `browser-app`
start plugins under the `leafpeek` command (spec fact 7). No edit expected; if the wording turns out to imply other
commands are unlimited, change only that clause.

Done when: criterion 7 holds by reading both; `tcw validate` reports no errors.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation` (`tcw work docs`). CLAUDE.md
asks that design.md be kept up to date when a decision changes: step 2 does that for section 12. README.md does not mention
the limit (searched for "OpenBLAS" and "NumPy"); docs/displays.md does not describe threads. No capability record or taxonomy
term changes (`capabilities.yaml` declares nothing).

## Verification

What the tests cannot check, and what waits for a Windows session (the Windows PC; criterion 9; QA plan scenarios 1-4):

1. `.venv\Scripts\pytest tests/test_cli_openblas.py` on Windows: it has no Windows-specific code, but the Windows session
   runs it once there.
2. Memory on Windows: `leafpeek browser-share` started from a console without `OPENBLAS_NUM_THREADS`; after 20 seconds, read
   LeafPeek's own Python's committed memory with `Get-Process` (`PagedMemorySize64`; LeafPeek's own process, found as a child
   of the `leafpeek.exe` launcher, not the launcher itself, as the overlay-and-run item did). Then the same with
   `$env:OPENBLAS_NUM_THREADS = "16"`. Expected: tens of MB, then hundreds. Repeat the first for `leafpeek read` following
   the game, with the game open.
3. `leafpeek host-process` on Windows without the variable: hundreds of MB, as today.

On the Mac nothing should change (NumPy uses Accelerate there): the suite passing is the check; QA plan scenario 5 confirms
`run`, `overlay` and `doctor` behave as before.

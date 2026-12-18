# Plan: commands that rewrite LeafPeek's own files refuse to write into another tree than the one they are run in

Built in its own Git worktree on this Mac, with the main tree's `.venv` by full path. Never run `leafpeek tables update`,
`build-templates`, `minimap-font`, `description-font` or `python -m leafpeek.look.build` for real against any tree while
building this; the tests below exercise them only where they refuse, or with every write going to a temporary folder.

## Decisions the spec left to the plan

### Where the shared check lives

A new module, `leafpeek/own_tree.py`, at the top of the package. It imports only the standard library and `leafpeek`
itself, so `leafpeek/look/build.py` can use it without importing `leafpeek.tools` or the engine.

**Changed at implement (2026-12-18).** The suggested command no longer starts with `cd`; the spec's "The check" says what it is
and why. `refusal` also takes the tree a script writes into, and a third function, `refuse_script`, uses that for
`tools/learn_pictures.py` and `tools/cut_pointer_hand.py`. The quoting is
`leafpeek.platform.command_line`, since the choice between systems may not sit outside the platform layer.

It holds two functions:

- `working_tree(start: Path) -> Path | None`: the nearest folder among `start` and its parents that holds
  `leafpeek/__init__.py`, or `None`.
- `refusal(words: Sequence[str]) -> str | None`: `None` when the command may go on; otherwise the message. `words` is what
  follows `python` in the command to suggest, for example `["-m", "leafpeek", "tables", "update", "--from", "x"]`.
  It finds the working tree from `Path.cwd()`, takes the running package folder as `Path(leafpeek.__file__).parent`, and
  compares the two `leafpeek` folders with `os.path.samefile` (which follows links and the disk's own rules for capitals).
  When they differ, the message reads, on one or more lines:

  ```
  nothing was changed: this program's files are in <running package folder>, but the working folder is in the LeafPeek copy
  <working tree>. To run that copy's own code, run this in the same folder:
    PYTHONPATH=<working tree> <sys.executable> -P -m leafpeek <the same command and arguments>
  ```

  The command line is joined with `shlex.join` on Mac and Linux and quoted for PowerShell on Windows, so it can be
  copied as it is.

### Where the four `leafpeek` commands call it

In `leafpeek/cli.py`, `main`, after `parser.parse_args(argv)` and before `args.run(args)`, for the commands named in a new
constant `WRITES_OWN_TREE = ("tables", "build-templates", "minimap-font", "description-font")`. This is the one place that
has the exact arguments as typed (`argv`, or `sys.argv[1:]` when `argv` is `None`), it runs before each command's own code
(before any download, picture or file), and `python -m leafpeek` goes through the same `main` (`leafpeek/__main__.py`).
Parsing the arguments first is harmless: no parser of the four reads a file, and `--help` then still works everywhere.

On refusal `main` prints the message and returns 1. For `tables` the message is printed to standard output after
`not updated: `, as its other failures are (`tools/tables.py:314`); for the other three it is printed to standard error
after `<command>: `, as `build-templates` prints its refusals.

Calling a command's `run`/`_run` function directly, as some tests do, is not guarded. That is the spec's non-goal (the guard
sits where a person or agent starts the command).

### `python -m leafpeek.look.build`

`main` in `leafpeek/look/build.py` calls `refusal(["-m", "leafpeek.look.build", *arguments])` first, before `parse_args`
(where `arguments` is `argv`, or `sys.argv[1:]` when `argv` is `None`). On refusal it prints `look.build: <message>` to
standard error and raises `SystemExit(1)`: its exit status is 1, which is the equivalent the spec asked the plan to pick.

### How the tests cover both cases without touching a real tree

- The test suite's own runs are never refused: the root `conftest.py` already makes the running package the tree under
  test, and pytest is started from that tree's top folder or from outside any copy. The existing tests that start a guarded
  command through `cli.main` or `build.main` are given `monkeypatch.chdir(tmp_path)` (a folder inside no copy), so they stay
  allowed even when pytest is started from another copy's folder (for example the main tree's, giving a worktree's tests by
  path).
- Refusal is tested with the working folder set (`monkeypatch.chdir`) to a fake copy made in `tmp_path`: a folder holding
  `leafpeek/__init__.py`. The real running tree's files are only read, to confirm they did not change.
- Allowed cases are tested on `refusal` and `working_tree` only, which write nothing.

## Steps

### 1. The shared check and its own tests

- Creates `leafpeek/own_tree.py` as described above, with a module docstring that says why it exists (the shared `.venv`'s
  editable install points at the main tree; see this item).
- Creates `tests/test_own_tree.py` with:
  - **Nearest copy wins** (acceptance 4): `outer/leafpeek/__init__.py` and `outer/inner/leafpeek/__init__.py` in `tmp_path`;
    `working_tree(outer / "inner") == outer / "inner"`, `working_tree(outer / "inner" / "leafpeek") == outer / "inner"`,
    `working_tree(outer) == outer`, and `working_tree(tmp_path)` is `None` (when `tmp_path` itself is inside no copy; the
    test computes that first and skips that one assertion if not).
  - **Allowed cases** (acceptance 3): with `monkeypatch.chdir` to (a) the running tree's top folder
    (`Path(leafpeek.__file__).parent.parent`), (b) `Path(leafpeek.__file__).parent / "tools"`, and (c) `tmp_path`,
    `refusal([...])` is `None`.
  - **Refused case**: chdir to a fake copy in `tmp_path`; the message contains the running package folder, the fake copy's
    folder, `PYTHONPATH`, `sys.executable` and `-m leafpeek`.
  - **Same folder through a link**: a symbolic link in `tmp_path` to the running tree's top folder; chdir into the link;
    `refusal` is `None`. Skipped where the system cannot make the link (Windows without the right).

**Done when** `.venv/bin/pytest tests/test_own_tree.py` passes and the full suite still passes (nothing calls the new module
yet).

### 2. Guard the four `leafpeek` commands, and keep the existing tests allowed

- Changes `leafpeek/cli.py`: the `WRITES_OWN_TREE` constant and the call in `main`, as described above.
- Changes `tests/test_tables.py`, `test_the_command_leaves_the_tables_alone_when_a_file_is_wrong` (line 95): adds
  `monkeypatch.chdir(tmp_path)` at its start.
- Runs `grep -rn 'cli.main(\["\(tables\|build-templates\|minimap-font\|description-font\)"' tests` and gives every test it
  finds the same `monkeypatch.chdir(tmp_path)`.
- Adds to `tests/test_own_tree.py` one **refusal** test per command (acceptance 2), each run with the working folder set to a
  fake copy in `tmp_path`:
  - `cli.main(["tables", "update", "--from", str(tmp_path / "empty")])` with `tables._download` replaced by a function that
    raises `AssertionError`; returns 1; standard output starts `not updated: `.
  - `cli.main(["build-templates", "x:1"])` and `cli.main(["build-templates", "--levels-only", "x:1"])`.
  - `cli.main(["minimap-font", "--dry-run", "--title", "x", "y", "z"])` and the same without `--dry-run`.
  - `cli.main(["description-font", "x"])` and `cli.main(["description-font", "--dry-run", "x"])`.
  For each: the return value is 1; the printed message contains the running package folder, the fake copy's folder and
  `-m leafpeek`; and every file under the running tree's `leafpeek/tables/` and `leafpeek/builtin/templates/` has the same
  bytes and the same set of names before and after (read into a dictionary before the call, compared after).
- Adds one test that `set(cli.WRITES_OWN_TREE)` is exactly those four names and each is a command `cli.build_parser()` knows,
  so a renamed command cannot slip out of the guard.

**Done when** the full suite passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

### 3. Guard `python -m leafpeek.look.build`

- Changes `leafpeek/look/build.py`, `main`: the call described above, first thing.
- Changes `tests/test_look.py`: the tests that call `build.main` (lines 99, 102 and 113) get `monkeypatch.chdir(tmp_path)`.
- Adds to `tests/test_own_tree.py` the look build's refusal test: with the working folder in a fake copy,
  `build.main([])` raises `SystemExit` with code 1; standard error contains the running package folder, the fake copy's
  folder and `-m leafpeek.look.build`; and `leafpeek/look/look.css`, `leafpeek/look/mark.svg`, `docs/look.md` and every file
  in `web/library/look/` of the running tree have the same bytes before and after.

**Done when** the full suite passes (including `tests/test_look.py` and `tests/test_web_library.py`, which compare the look's
outputs with what the build would write).

### 4. Capability record

- Adds `leafpeek.capabilities/tools/writes-stay-in-own-tree` with the wording in the spec's "Capability changes", linking
  `leafpeek.taxonomy/fixed-game-table`, `leafpeek.taxonomy/template` and `leafpeek.taxonomy/look` as subjects, using the
  `tcw:capabilities-create` skill. Creates `docs/capabilities/tools/writes-stay-in-own-tree/` (`description.md`,
  `tcw-capability.yaml`).

**Done when** `tcw validate` reports no errors and the record matches `capabilities.yaml`.

### 5. Documentation Sync (one block, at the end)

Every entry was checked against this change:

- **AGENTS.md [Agent-Rules]: fires.** One bullet in "Development", after the worktree bullet (line 47): in a worktree,
  `tables update`, `build-templates`, `minimap-font`, `description-font` and the look build must run the worktree's own
  code, from the worktree's top folder, as `<main>/.venv/bin/python -m leafpeek <command>` (or `-m leafpeek.look.build`);
  the `leafpeek` program by full path refuses there; `check-rules` and pytest by full path stay correct. Points to
  CONTRIBUTING.md.
- **CONTRIBUTING.md [Development-Workflow]: fires.** A short paragraph after the worktree paragraph in "Running the tests"
  (line 66-70) saying the same, and at the look build line (line 29) a pointer to it.
- **docs/game-data.md [Game-Tables]: fires** (how `tables update` is run changes). In "Bringing the tables up to date"
  (line 94-98), one sentence: from a Git worktree, run `<main>/.venv/bin/python -m leafpeek tables update` from the
  worktree's top folder; the main program refuses there.
- **README.md [Public-CLI-API]: does not fire in a way README shows.** Its "Commands" table (line 291) and line 296-297 say
  what the commands are for, which is unchanged; the refusal only happens in a second copy of the source. Left as it is.
- **docs/design.md**: section 5 names the platform layer's new function, `command_line` (changed at implement). What `tables
  update` does is unchanged, and the guard is development tooling, not part of the design.
- **docs/compatibility.md [Compatibility]: does not fire**: no system, picture source, window size or reader changes.
- **Release notes [User-Visible]: does not fire**: only developers working in a second copy of the source see it.
- **README [Public-API], [Public-Engine-API], examples/, docs/plugins.md, docs/displays.md, docs/recordings.md,
  docs/items.md: do not fire**; none of what they cover changes.

**Done when** the three documents say the above, and `tcw validate` passes.

## Verification (what the tests cannot check)

- **Acceptance 5, by hand at implement, read-only.** From the worktree's top folder:
  `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek tables update --help`,
  `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek.look.build --help`, and
  `/Users/brian/Projects/LeafPeek/.venv/bin/python -c "import leafpeek; print(leafpeek.__file__)"` (prints the worktree's
  file). Report the output. The `-m leafpeek.look.build --help` run goes through the guard first; from the worktree's top
  folder it is allowed and then only prints help.
- **The real refusal cannot be seen before merge.** In a worktree, the main tree's program (by full path, or `python -m`
  from a subfolder) imports main's code, which has no guard until this change is merged, and the worktree's own code never
  disagrees with the worktree. So no read-only run of a real program can show the refusal at implement; the refusal tests in
  steps 2 and 3 stand in for it until qa.
- **Acceptance 6, at qa, after merge.** As the QA plan comment says. One correction for whoever runs it: step 2's
  `leafpeek minimap-font --dry-run x` is stopped by argument parsing (exit status 2, `--title` is required) before the
  check; use `leafpeek minimap-font --dry-run --title x y z` instead.
- Before committing: the full suite, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate`.

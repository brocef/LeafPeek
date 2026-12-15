# Plan: check-rules recognises the list file of the tree it checks

## Step 1: the tests, failing first

Change `tests/test_rules.py`. Add a helper that copies every `.py` file of the tree's own `leafpeek/` (`ROOT / "leafpeek"`)
into `tmp_path / "copy" / "leafpeek"`, keeping their folders, and these tests (spec, "Tests"):

- `test_a_copy_of_leafpeek_in_another_folder_passes`: `cli.main(["check-rules", str(copy)])` returns 0, and
  `rules.scan(copy / "tools")` is empty.
- `test_a_copy_of_leafpeek_still_catches_real_uses` (one case each, parametrised): a new ordinary file, a file named
  `rules.py` in `plugins/`, the copy's own list copied to `host/rules.py`, and a nested fake package `vendor/leafpeek/` with
  `__init__.py` and `tools/rules.py` (the list). Each is found by `rules.scan(copy)` with its file, and `cli.main` returns 1.
- `test_nothing_is_skipped_outside_a_leafpeek_package`: a folder holding `leafpeek/__init__.py` and
  `leafpeek/tools/rules.py` (the list) below it, scanned from that folder, reports names in that file.

Done when: run against today's code, the "passes" test fails (138 names in the copy's `tools/rules.py`), and the others pass.

## Step 2: the fix

Change `leafpeek/tools/rules.py`:

- Remove `_THIS_FILE`.
- Add `_list_file(folder: Path) -> Path | None`: resolve `folder`; among it and its parents take the outermost folder named
  exactly `leafpeek` that holds `__init__.py`; return its `tools/rules.py`, or `None` when there is none.
- `scan` works out the list file once and skips only the file whose resolved path equals it.
- Reword the module docstring's last line to say which one file is skipped.

Done when: `.venv/bin/pytest tests/test_rules.py` passes.

## Step 3: prove the tests guard the fix

By hand, then reverted, not committed:

- Put back the `_THIS_FILE` comparison in `scan`: `test_a_copy_of_leafpeek_in_another_folder_passes` fails.
- Make `scan` skip every file named `rules.py`: `test_a_copy_of_leafpeek_still_catches_real_uses` fails (its `plugins/rules.py`
  and `host/rules.py` cases).
- Make `_list_file` take the nearest `leafpeek` package instead of the outermost: the nested fake package case fails when the
  scan starts inside it. (If that case scans from the copy's top, it does not tell the two apart; the test scans
  `vendor/leafpeek` as well to pin it.)

## Step 4: the capability record

Change `docs/capabilities/tools/check-rules/description.md`: add one sentence saying the scan skips only LeafPeek's own list,
`tools/rules.py` inside the `leafpeek` package that holds the scanned folder, wherever that package is.

## Documentation Sync

Each entry whose trigger might fire, evaluated:

- `README.md` [Public-CLI-API]: the command's name, options and one-line description ("Scans Python files for what the rules
  forbid") stay true. Not changed.
- `docs/plugins.md` [Public-Plugin-API]: a plugin author scanning their own folder gets the same answer as before (no
  `leafpeek` package above it, so nothing was or is skipped). Not changed.
- `docs/design.md` [Design-Decision]: section 2 offers the scan as a command and says nothing about which file it skips; no
  design decision changes. Not changed.
- `CONTRIBUTING.md` [Development-Workflow] and `AGENTS.md` [Agent-Rules]: the command they give now works in a worktree as
  written; no rule or command changes. Not changed (the request's docs route was rejected in the spec).
- `docs/release-notes/upcoming/` [User-Visible]: neither a player nor a plugin author notices; tooling for LeafPeek's own
  developers. Not fired.
- The others (Public-API, Public-Engine-API, examples, Public-Display-API, Recordings, Game-Tables, Item-Pictures,
  Compatibility) do not fire: no change to what they cover.

## Verification

Beyond the tests:

- `PYTHONPATH=<worktree> /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/` exits 0
  (acceptance 4).
- `PYTHONPATH=<worktree> /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules /Users/brian/Projects/LeafPeek/leafpeek`
  exits 0; before the fix it exits 1 (acceptance 3).
- Full suite: `/Users/brian/Projects/LeafPeek/.venv/bin/pytest`. `tcw validate`: no errors.
- Acceptance 5 (the main tree's program inside a worktree) can only pass once this is on main; it is QA scenario 1.

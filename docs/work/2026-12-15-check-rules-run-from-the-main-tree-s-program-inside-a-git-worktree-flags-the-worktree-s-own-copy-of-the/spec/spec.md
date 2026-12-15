# Spec: check-rules recognises the list file of the tree it checks, not the program's own copy

## Capability changes

- Changed: `leafpeek.capabilities/tools/check-rules`. The scan skips exactly one file, the forbidden-names list inside the
  `leafpeek` package that the scanned folder belongs to, wherever that package sits. Before, it skipped only the copy of
  the list belonging to the program that was running, so a checkout of LeafPeek in another folder (a Git worktree, a second
  clone) failed the check on its own list. The capability's description gains one sentence saying what is skipped.
- No taxonomy changes: `leafpeek.taxonomy/rules-check` already covers this.

## Problem

The forbidden-names list lives in `leafpeek/tools/rules.py` (`FORBIDDEN_NAMES`, line 35 onwards), so that file names every
forbidden name, in its list, its comments and its docstring. The scan has to skip it. Today it does this by comparing each
file it reads with the running program's own file:

- `leafpeek/tools/rules.py:186`: `_THIS_FILE = Path(__file__).resolve()`
- `leafpeek/tools/rules.py:217`: `if path.resolve() == _THIS_FILE: continue`

In a Git worktree there is no `.venv` of its own, so AGENTS.md (line 60) and CONTRIBUTING.md (line 23) have the agent run
the main tree's `.venv/bin/leafpeek`. That program is an editable install of the main tree, so its `_THIS_FILE` is
`/Users/brian/Projects/LeafPeek/leafpeek/tools/rules.py`. The worktree's copy sits at
`<worktree>/leafpeek/tools/rules.py`, a different path, so the scan reads it as ordinary code.

Confirmed on 2026-12-15 in this item's worktree:

- `/Users/brian/Projects/LeafPeek/.venv/bin/leafpeek check-rules leafpeek/` exits 1 with "138 forbidden name(s) found",
  and every one of the 138 lines it prints is in `leafpeek/tools/rules.py` (none remains after filtering that file out).
- `PYTHONPATH=<worktree> /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/` exits 0, because
  that program's `_THIS_FILE` is the worktree's copy.

The answer depends on which copy of the program runs, not on the code being checked. That is wrong for a tool whose job is
to judge any folder it is given (design section 2, "the same source scan is offered as a command ... so authors can run it
on their own code").

## Goals

1. The scan's answer for a tree depends only on that tree's files: the main tree's program gives the same answer in a
   worktree, or any other copy of LeafPeek, as it gives on main.
2. Exactly one file can be skipped in any scan, and only one that sits where LeafPeek's own list sits inside the package being
   scanned. A file merely named `rules.py` anywhere else, or a copy of the list put anywhere else, is read like any other file.
3. Tests that pin both halves, as the request asks: a copy of the tree in another folder passes, and a real forbidden use in
   that copy is still caught.

## Non-goals

- Changing what counts as forbidden, or how names are found in a line (`find_names`).
- Checking a worktree's code against the worktree's own list. The main tree's program uses the main tree's list; a branch
  that adds names to the list is checked against them by its own tests (`tests/test_rules.py`, which the root `conftest.py`
  runs against the worktree's code). That is unchanged.
- Guarding against someone who deliberately disguises a plugin as LeafPeek's own package (a folder named `leafpeek` holding
  `__init__.py` and `tools/rules.py`, scanned from inside). The scan is "an early warning, not proof" (its docstring, line 17);
  see Risks.
- `leafpeek tables update` writing into the running program's own `leafpeek/tables` (`leafpeek/tools/tables.py:51`). It is
  also tied to the program's own folder, but it writes the program's own data rather than judging another folder, so it is
  a different question. Not changed here.

## Design

### Why fix the code rather than the docs

The request offers a second route: tell agents to run the worktree's own program (`PYTHONPATH=<worktree> .venv/bin/python -m
leafpeek check-rules leafpeek/`) in AGENTS.md and CONTRIBUTING.md. That route is rejected:

- The fault is in the tool, not in how it was run. `check-rules <folder>` is documented as a check for any folder (design
  section 2, README's command table, docs/plugins.md). Its verdict on a folder should not depend on where the program checking
  it was installed. The docs route would leave that wrong for every other case too, such as a second clone or a copy made for
  review.
- The docs route depends on every agent remembering a longer command, in a repository where the short command is already
  written in several places. Forgetting it produces a false failure, which teaches people to ignore the check.
- The code fix is small and leaves every existing command and document correct as written.

### Which file is skipped

The scan of folder `F` works out the list file once, before reading any file:

1. Resolve `F` (follow links, make absolute).
2. Among `F` itself and each of its parent folders, find the **outermost** folder that is named exactly `leafpeek` and holds an
   `__init__.py`. Call it the package being scanned.
3. If there is one, the list file is that package's `tools/rules.py`. If there is none, no file is skipped.

Every `.py` file under `F` is read, except the one whose resolved path equals the list file. The comparison with the running
program's own path (`_THIS_FILE`) goes away; the running program's own file is not special.

How this meets the goals:

- On main, `check-rules leafpeek/` finds `<main>/leafpeek` and skips `<main>/leafpeek/tools/rules.py`, as today. In a
  worktree it finds `<worktree>/leafpeek` and skips that tree's copy. Scanning `leafpeek/tools/` or any folder inside the
  package finds the same package. So the answer no longer depends on which program runs (goal 1).
- A file named `rules.py` anywhere else is not that package's `tools/rules.py`, so it is read (goal 2).
- A copy of the list put anywhere else in the tree is read. A whole nested fake package
  (`leafpeek/vendor/leafpeek/tools/rules.py`) is read too, because the outermost `leafpeek` package wins, not the nearest.
- Only parents are looked at, never folders inside `F`. A plugin author scanning `myplugin/` gets nothing skipped, even if
  `myplugin/leafpeek/tools/rules.py` exists. Scanning a repository's root folder (`check-rules .`) now also reads
  `leafpeek/tools/rules.py`; that scan already fails on the test fixtures (`tests/fixtures/rules/forbidden_example.py`), and no
  document or test runs it.
- The name must match exactly, `leafpeek` in small letters. On a Mac's disk, which ignores capitals, a folder typed in other
  capitals simply skips nothing and fails loudly; it cannot let a file escape.

The module docstring's last line ("This file holds the list itself, so the scan skips this one file and nothing else") is
reworded to say which file is skipped under the new rule.

### Tests

In `tests/test_rules.py`, each test copies the tree's own `leafpeek/` `.py` files into a new folder under the test's
temporary folder, so the copy's list file sits at a different path from the running program's (the worktree situation):

- **The copy passes.** `cli.main(["check-rules", <copy>])` returns 0, and so does a scan of `<copy>/tools`.
- **The copy still catches real uses.** With the copy in place, each of these is found, with its file and line, and the
  command returns 1:
  - a forbidden use in a new ordinary file in the copy;
  - a file named `rules.py` elsewhere in the copy (`<copy>/plugins/rules.py`) holding a forbidden use;
  - the copy's own list file copied to another place in the copy (`<copy>/host/rules.py`): its names are found;
  - a nested fake package (`<copy>/vendor/leafpeek/` with `__init__.py` and `tools/rules.py`): its list is found.
- **Nothing is skipped outside a package.** A folder that is not inside a `leafpeek` package but holds
  `leafpeek/tools/rules.py` below it is scanned, and that file's names are found.

## Acceptance criteria

1. `leafpeek/tools/rules.py` no longer compares scanned files with its own path: no `_THIS_FILE`, and `scan` skips only the
   file described under "Which file is skipped".
2. The new tests above exist in `tests/test_rules.py` and pass. With `scan` changed back to the old `_THIS_FILE` comparison,
   the "copy passes" test fails; with `scan` changed to skip every file named `rules.py`, the "still catches" test fails.
   (Both checked by hand during implement and reported, then reverted.)
3. From the worktree, the worktree's program checking the main tree's package exits 0:
   `PYTHONPATH=<worktree> /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules /Users/brian/Projects/LeafPeek/leafpeek`.
   Before the fix this exits 1, the mirror image of the reported fault.
4. From the worktree, `PYTHONPATH=<worktree> /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/`
   exits 0.
5. After this change reaches main, `/Users/brian/Projects/LeafPeek/.venv/bin/leafpeek check-rules leafpeek/` run inside any
   worktree exits 0. (It cannot pass before then, because that program is main's code; checked at qa.)
6. The full test suite passes; `tcw validate` reports no errors.
7. `docs/capabilities/tools/check-rules/description.md` says which single file the scan skips.

## Risks

- **A disguised package.** Someone could name their plugin's folder `leafpeek`, add `__init__.py` and hide forbidden code in
  `tools/rules.py`, then scan from inside it. The same was possible before by placing code in the program's own file. The
  scan is an early warning, not proof, and the plugin guide already says to use only plugins you trust (docs/plugins.md).
- **The main tree's list in a worktree.** The main tree's program checks a worktree against main's list. If a branch adds
  names, the main program will not look for them until the branch is merged. The branch's own tests cover that (Non-goals).
- **Behaviour when scanning a repository's root.** `check-rules .` now reads `leafpeek/tools/rules.py`. That scan already
  failed on test fixtures, and nothing runs it, so no one relies on it.

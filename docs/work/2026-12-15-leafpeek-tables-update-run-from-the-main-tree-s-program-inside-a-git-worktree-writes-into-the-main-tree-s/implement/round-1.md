# Implement round 1

Built in the worktree `.claude/worktrees/tables-worktree`, on branch `tables-worktree`, from main 641ea9cf. Not merged. No
table update, template build, letter learning or look build was run for real. The orchestrator read the branch at 7019c776 and
asked for two more things, and then for the second script; they are in this round too ("Two gaps closed").

## What was done

1. **The shared check**, `leafpeek/own_tree.py`: `working_tree` finds the nearest copy of LeafPeek above a folder, and
   `refusal` gives the message, or nothing when the command may go on. The suggested command is quoted by a new function of the
   platform layer, `command_line`.
2. **The four `leafpeek` commands.** `cli.main` asks `refusal` after reading the options and before the command's own code, for
   the names in `WRITES_OWN_TREE`.
3. **The look's build** asks it first, before its options are read, and ends with exit status 1. The other check planned for
   that place can go right after it.
4. **The capability** `tools/writes-stay-in-own-tree` is recorded as Supported, with the three subjects the spec names.
5. **The documents**: AGENTS.md (CLAUDE.md is a link to it), CONTRIBUTING.md and docs/game-data.md. The plan left
   docs/design.md alone; section 5 now names `command_line`, as it names the platform layer's other functions.

## Two gaps closed after the orchestrator's reading

1. **The suggested command changed what a relative path meant.** It began with `cd` to the copy's top folder, so `--from ../x`
   typed in `docs/` then named another folder.
   - It now runs in the same folder, with every word as typed: `PYTHONPATH=<copy> <python> -P -m leafpeek ...`.
   - It does not rewrite paths, so it holds for `--from x`, `--from=x` and the look build's four options. It also holds for the
     recordings and folders `description-font` takes by path, which no list of options would have covered.
   - `-P` keeps the working folder off the import path. Without it, the command fails in a copy's `leafpeek` folder, whose
     `platform` hides the standard library's.
   - On Windows the line is for PowerShell, and removes the variable again at its end.
2. **`tools/learn_pictures.py` and `tools/cut_pointer_hand.py` wrote one tree's files with another tree's code.** Both now refuse
   through one function, `own_tree.refuse_script`. It compares the tree the script is in with the `leafpeek` it imported, whatever
   the working folder is, and the printed command names the script's tree in `PYTHONPATH`.
   - `cut_pointer_hand.py` refuses with every option, `--check` and `--out` too, as `--dry-run` does not excuse the letter commands.

**No third script in `tools/` has the fault.** Every file there was searched for writes:

- `build_letters.py` writes into its own tree, but puts that tree first on the import path, so code and files are one copy's.
- `measure_browser_gains.py` writes into the folder it is given, and `check_share_page.py` into a temporary folder.
- The other six write no files.

The spec's list, its message and its criteria, the plan, the capability record, AGENTS.md, CONTRIBUTING.md and docs/items.md say
so.

## The plan checked against main as it is now

- **No newer `leafpeek` command writes into the program's own tree.** Every use of `__file__` and every write in `leafpeek/` was
  listed again. The spec's five are still the only ones there; its sweep had left out `tools/` (above).
- `browser-share`, `browser-app` and the host changed since the plan. They write only in the data folder.
- The line numbers in the plan for AGENTS.md and CONTRIBUTING.md had moved; the places it describes are still there.
- Only one test starts a guarded command through `cli.main`, and two start the look's build through `build.main`, as the plan
  says. `tests/test_built_app.py` runs the look's build as a program inside a copy with that copy's own code, so it is allowed
  and needed no change.

## Tests

`tests/test_own_tree.py` is new, with 69 cases:

- each command's refusal, with and without its options, and that the files it would write are unchanged;
- the suggested command, run as printed against a made-up copy that prints which code ran, in which folder and with which
  words, from the copy's top folder, from `docs/` and from `leafpeek/`;
- each of the two scripts in a whole copy of the package: refused with another copy's code, its suggested command run, and
  allowed with its own code;
- each command going on in its own tree, below it, and in no copy, with the command's own function replaced;
- how a command is quoted on a Mac, on Linux and on Windows;
- the nearest copy, a tree reached through a link, and a command that is not guarded.

A refusal test cannot write into the real tree even if the check is missing: the download and the writing steps of
`tables update` and of the look's build are replaced by ones that fail the test.

### Seen failing

With the check written but not yet called, the 22 refusal cases failed. The others passed at once, so the code was then broken
on purpose, one change at a time, and put back:

| Changed | Cases that failed |
|---|---|
| The outermost copy wins | 19 |
| Refuses in its own tree too | 19 |
| Refuses in no copy | 9 |
| Compares the folders as text | 1 (the link) |
| Any folder named `leafpeek` counts as a copy | 1 |
| The `cd` line without quotes | 23 |
| The command line without quotes | 3 |
| Every command guarded | 1 |
| A guarded name that is no command | 5 |
| The Mac's quoting on every system | 1 |
| The suggestion goes to the copy's top folder first, as before | 6 (those started below it) |
| The suggestion without `-P` | 9 |
| The Windows line without the variable | 1 |
| `learn_pictures.py` without the check | 1 |
| `learn_pictures.py` comparing the working folder | 2 |
| The scripts' shared function comparing the working folder | 4 |

The rows above the last six were tried on the first version, whose message had the `cd` line. The tests for the two gaps were
written before their code, and failed (33 of 67). So was the refusal of `cut_pointer_hand.py` (1 of 69).

## Checks

| Check | Result |
|---|---|
| Full suite, in the worktree | 4977 passed, 115 skipped, on commit 31deeeb0; only this round came after it |
| `test_tables.py`, `test_look.py` and `test_own_tree.py`, started from the main tree's folder | 192 passed |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors, 0 warnings |
| From the worktree's top folder: `python -m leafpeek tables update --help` and `python -m leafpeek.look.build --help` | both print their help |
| There too: `python -c "import leafpeek; print(leafpeek.__file__)"` | the worktree's file |
| In the worktree's `docs/`: the suggested form, `PYTHONPATH=<worktree> <python> -P -m leafpeek tables update --help` | prints its help |

Not checked: the real refusal, and Windows, where the PowerShell line has only been compared as text. The main tree's code has the
check only after the merge, so the refusal is for qa. Until then the two scripts, started in this worktree with the main
tree's Python, stop on importing `own_tree`, before they write anything.

## What the plan or spec got wrong

- **The quoting could not sit in `own_tree.py`.** The plan chose between the Mac's and Windows' quoting there, which
  `tests/test_os_boundary.py` forbids outside `leafpeek/platform/`. The first full run failed on that one test (1 failed, 4962
  passed, 115 skipped), so the choice moved to `leafpeek.platform.command_line`.
- **`own_tree.py` imports that function only when it refuses.** Importing it at the top loaded NumPy before `cli.main` sets
  NumPy's thread limit. `tests/test_cli_openblas.py` failed on it, and passes now.
- **The suggested command** in the spec broke relative paths, and the spec's sweep missed `tools/` (both above).
- **The refusal test for the look's build** would have written into the real tree if the check were missing. Its writing step is
  replaced, which the plan did not say.
- CONTRIBUTING.md got a short section of its own, not only a paragraph, so that the other two documents can point to it. The web
  tests that followed now have a heading too.
- The QA plan needs two corrections: the one the plan gives for `minimap-font`, and step 1's "a command starting `cd`", which
  now starts with `PYTHONPATH=`.

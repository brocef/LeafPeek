# Implement round 1

Built in the worktree `.claude/worktrees/tables-worktree`, on branch `tables-worktree`, from main 641ea9cf. Not merged. No
table update, template build, letter learning or look build was run for real.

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

## The plan checked against main as it is now

- **No newer command writes into the program's own tree.** Every use of `__file__` and every write in `leafpeek/` was listed
  again. The five commands are still the only ones.
- `browser-share`, `browser-app` and the host changed since the plan. They write only in the data folder.
- The line numbers in the plan for AGENTS.md and CONTRIBUTING.md had moved; the places it describes are still there.
- Only one test starts a guarded command through `cli.main`, and two start the look's build through `build.main`, as the plan
  says. `tests/test_built_app.py` runs the look's build as a program inside a copy with that copy's own code, so it is allowed
  and needed no change.

## Tests

`tests/test_own_tree.py` is new, with 56 cases:

- each command's refusal, with and without its options, and that the files it would write are unchanged;
- the suggested command, run for real against a made-up copy that prints which code ran and with which words;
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

## Checks

| Check | Result |
|---|---|
| Full suite, in the worktree | 4964 passed, 115 skipped, on commit 7019c776; only this round and one line in docs/design.md came after it |
| `test_tables.py`, `test_look.py` and `test_own_tree.py`, started from the main tree's folder | 179 passed |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors, 0 warnings |
| From the worktree's top folder: `python -m leafpeek tables update --help` and `python -m leafpeek.look.build --help` | both print their help |
| There too: `python -c "import leafpeek; print(leafpeek.__file__)"` | the worktree's file |

Not checked: the real refusal (the main tree's program has the check only after the merge, so it is for qa), and Windows.

## What the plan or spec got wrong

- **The quoting could not sit in `own_tree.py`.** The plan chose between the Mac's and Windows' quoting there, which
  `tests/test_os_boundary.py` forbids outside `leafpeek/platform/`. The first full run failed on that one test (1 failed, 4962
  passed, 115 skipped), so the choice moved to `leafpeek.platform.command_line`.
- **`own_tree.py` imports that function only when it refuses.** Importing it at the top loaded NumPy before `cli.main` sets
  NumPy's thread limit. `tests/test_cli_openblas.py` failed on it, and passes now.
- **Paths given from a folder below the tree's top.** The suggested command repeats the words as typed, as the spec asks, after
  a `cd` to the top folder. A relative path typed in `docs/`, such as `--from ../files`, then means another folder. Built as
  specified; the person has to correct such a path.
- **The refusal test for the look's build** would have written into the real tree if the check were missing. Its writing step is
  replaced, which the plan did not say.
- CONTRIBUTING.md got a short section of its own, not only a paragraph, so that the other two documents can point to it. The web
  tests that followed now have a heading too.
- The example commands in the QA plan need the correction the plan already gives for `minimap-font`.

## Left for another item

`tools/learn_pictures.py` and `tools/cut_pointer_hand.py` write into the tree their own file is in, but import `leafpeek` from
the installed copy. Started in a worktree, they write the worktree's files using the main tree's code. They are not `leafpeek`
commands and are older than the plan, so they are left as they are.

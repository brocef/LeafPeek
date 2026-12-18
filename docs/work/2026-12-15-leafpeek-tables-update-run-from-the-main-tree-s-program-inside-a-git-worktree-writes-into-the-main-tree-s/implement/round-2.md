# Implement round 2

Four findings from the review's reading of round 1, sent by the orchestrator, and one wrong sentence in the spec. Built in the
same worktree, `.claude/worktrees/tables-worktree`, on branch `tables-worktree`, after merging main at eaf0c647, and again at 44868084. Not merged into
main. No review round existed when this was written.

## The findings

1. **A script's refusal said something untrue.** It said that the script "writes into" its copy, also for `cut_pointer_hand.py
   --check`, which writes nothing, and `--out`, which writes elsewhere.
   - It now says that the script belongs to that copy, and that it refuses with every option. What is refused has not changed.
2. **The Windows line was not quoted for PowerShell.** `it's` came out bare, which opens a string that never closes, and PowerShell
   would have put a variable's value into `"$x y"`.
   - `command_line` now puts each word in single quotes and doubles the quotes inside it. PowerShell takes curly single quotes for
     straight ones, so those are doubled too, also in a variable's value.
   - A word stays bare only when it is letters, digits, `_` and `-`, and starts with a letter after at most two dashes.
   - The line always starts the program with `&`, which a quoted program path needs.
   - Not handled, as the docstring says: Windows PowerShell 5.1 passes on a wrong word when it holds a double quote, or holds a
     space and ends in a backslash, and it leaves out an empty word.
3. **The Windows line lost the window's own `PYTHONPATH`.** It now keeps the old value and puts it back. It does so in a `finally`,
   so that stopping the command with Ctrl+C puts it back too. `$old_PYTHONPATH` stays defined in that window.
4. **In a deleted working folder the commands ended in a traceback.** `own_tree.refusal`, which all five commands and both scripts
   go through, now answers with one line, and the exit status is 1.
   - It asks for the working folder before anything else, so the scripts are covered as well. `learn_pictures.py` used to go on
     there, and `cut_pointer_hand.py` failed later with a traceback of its own.

## Records corrected

- **Spec:** it said docs/design.md is not touched. It now names the line added there, and says what happens in a deleted folder and
  that `PYTHONPATH` is put back.
- **Plan:** the same about docs/design.md, and the Windows quoting it named.
- **Capability** `tools/writes-stay-in-own-tree`: one sentence about a deleted folder.
- AGENTS.md, CONTRIBUTING.md, docs/design.md, docs/game-data.md and docs/items.md are still true, and did not change.
- Round 1 is left as it was written. Its sentence that the Windows line "removes the variable again" is replaced by finding 3.

## Tests

`tests/test_own_tree.py` has 95 cases, up from 69. Run before the fixes, 27 failed and 68 passed:

| Finding | Cases that failed without the fix |
|---|---|
| 1, the script's message | 2 |
| 2, the quoting | 13, one of them the corrected expectation |
| 3, the old value put back | 1 (it also checks the quoting) |
| 4, the deleted folder | 11 |

The other three new cases passed from the start. They run the suggested command with `it's $HOME`, `$HOME` and `-a.b`, in the
terminal of the system the tests run on. On the Mac that quoting was already right; on Windows they run the PowerShell line.

By hand, each of the seven commands was started in a deleted folder, with the code of a scratch copy. Each printed its one line
and ended with exit status 1.

## Checks

| Check | Result |
|---|---|
| `test_own_tree.py`, `test_look.py` and `test_tables.py` | 218 passed |
| Full suite, on commit 4ec3153c, the last that changes code, with nothing uncommitted | 1 failed, 5047 passed, 117 skipped (below) |
| `test_os_boundary.py`, `test_processes.py` and this item's three files, on dde42cc9, after merging main again | 251 passed, 6 skipped |
| `leafpeek check-rules leafpeek/` | exit 0 |
| `tcw validate` | 0 errors, 0 warnings |

**The one failure came with main.** `test_os_boundary.py::test_every_text_read_and_write_names_its_encoding` failed on two lines of
`tests/test_processes.py` from commit 76818835, which this branch does not change. It failed by itself too. Main had fixed them by
then (260ebb4e), so main was merged again. Those two lines are all that differs from the commit the full suite ran on, so the full
suite was not run a second time.

**Not checked: Windows.** The PowerShell line has only been compared as text, since this Mac has no PowerShell. The deleted-folder
tests are skipped on Windows, which does not let a program's working folder be deleted.

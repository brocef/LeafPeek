# check-rules run from the main tree's program inside a Git worktree flags the worktree's own copy of the forbidden-names list

## What happens

AGENTS.md and the implement rule say to run `.venv/bin/leafpeek check-rules leafpeek/` before committing, and in a Git worktree
to use the main tree's `.venv` by its full path. Run that way inside a worktree, the command exits 1: the main tree's program
flags the worktree's own copy of the file that holds its list of forbidden names, as if that copy were code using them. Run
against the worktree's own code (its own import of `leafpeek`), it exits 0.

Seen on 2026-12-15 by the agent building the shared look, in its worktree.

## What is asked

- Find out why: most likely the check recognises its own list file by its path inside the installed package, and the
  worktree's copy sits at a different path.
- Make `check-rules`, run from the main tree's program, give the same result in a worktree as on main: recognise its own
  list file wherever the tree being checked keeps it, without letting any other file escape the check.
- A test that runs the check over a copy of the tree in another folder and expects exit 0, and one that expects a real
  forbidden use in that copy to still be caught.
- If the right answer is instead to run the worktree's own program, say so in AGENTS.md and CONTRIBUTING.md beside the
  worktree rule.

## Origin

Reported by the shared look's builder, 2026-12-15; the owner asked for it to be filed and driven to completion.

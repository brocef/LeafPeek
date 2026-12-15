# leafpeek tables update, run from the main tree's program inside a worktree, writes into the main tree's tables

`leafpeek tables update` writes into the running program's own `leafpeek/tables` folder. The main `.venv` is an editable
install of the main tree, so an agent in a Git worktree that runs `/Users/.../LeafPeek/.venv/bin/leafpeek tables update` (as
AGENTS.md tells it to run the main tree's tools by full path) changes the main tree's tables instead of its own branch's.

Asked: make the command write into the tables of the tree it is run for (for example the working folder's `leafpeek`
package, as `check-rules` now finds its list file), or refuse with a clear message when the running program's tree is not the
current one; and say in AGENTS.md / CONTRIBUTING.md how to run it from a worktree. Check other commands that write into the
package folder for the same problem.

Origin: noticed by the builder of
2026-12-15-check-rules-run-from-the-main-tree-s-program-inside-a-git-worktree-flags-the-worktree-s-own-copy-of-the, 2026-12-15.

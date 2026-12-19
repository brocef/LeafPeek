# Plan: make the design say what exists

One file changes besides this item's own: `docs/design.md`. The work list is the spec's table, with the spec's decisions.

## Steps

1. **Merge origin/main**, so that the edit is made on the newest design.
2. **Sections 1 to 6** (rows 1 to 35). Proof: the listings of `PanelDefinition` and `GroupCheck` are compared with `extend.py`.
3. **Sections 7 to 11** (rows 36 to 52). Proof: `ValueDefinition` is compared with `extend.py`; the event tables are read beside
   `engine/state.py`, `engine/loop.py` and `engine/helping.py`.
4. **Section 12** (rows 53 to 66). Proof: the three rewritten examples (12.2, 12.3, 12.4) are run as printed, on made pictures and
   events.
5. **Sections 13 to 17** (rows 67 to 73). Proof: the commands are compared with `leafpeek/cli.py`, and every entry of the file tree
   with `git ls-files`.
6. **The two branches.** Merge each with this branch in memory (`git merge-tree`), which changes no branch. Name every place
   where their lines could not be left alone.

## Documentation Sync

`docs/design.md` is the change itself. Nothing a player, plugin author or program sees changes, so no release note, README or
other document does.

## Verification

Criteria 2 to 8 of the spec, each with a command; the results go into the implement round. No test suite: no code changes.

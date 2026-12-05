# Spec: rename the project from MapleSyrup to LeafPeek

## Capability changes

None in behaviour. Every capability and taxonomy record keeps its path; their text and their full names change
with the project ID (`maplesyrup.capabilities/…` → `leafpeek.capabilities/…`). Nothing is added, changed in what it
does, or removed, so `capabilities.yaml` declares nothing.

## Problem

The name "MapleSyrup" is buried in searches under the condiment, and its initials are the game's. The owner chose
LeafPeek (request). The name is everywhere: `git grep` counts 1402 `maplesyrup`, 171 `MapleSyrup`, 26
`MapleSyrupData`, 19 `MAPLESYRUP_DATA`, 15 `MAPLESYRUP_LIVE` and 31 `MSy`, in code, tests, docs, taxonomy,
capabilities and work records.

Where the name does something, not just reads as text:

- the package folder `maplesyrup/` and every `import maplesyrup…`;
- the distribution name and the command (`pyproject.toml:6`, `:26`), the parser's `prog` and `--version`
  (`maplesyrup/cli.py:30`, `:33`);
- the data folder, `MAPLESYRUP_DATA` or `~/MapleSyrupData` (`maplesyrup/frames/data.py:14-15`);
- `MAPLESYRUP_LIVE`, which turns on the live tests (`tests/platform_contract/test_mac_capture.py:12`);
- the logger name `maplesyrup` (for example `maplesyrup/host/host.py:19`);
- the recording header's version field, `"maplesyrup": __version__` (`maplesyrup/frames/recording.py:62`); nothing
  reads it back (`git grep '"maplesyrup"'` finds only this line and logger names);
- the TCW project ID (`.tcw/tcw-config.yaml:2`), part of every full name in 152 record files;
- three work-item folders whose names contain `maplesyrup` or `msy`.

## Goals

1. Every mention becomes LeafPeek, finished records included (owner's choice): `maplesyrup` → `leafpeek`,
   `MapleSyrup` → `LeafPeek`, `MAPLESYRUP_` → `LEAFPEEK_`, `MapleSyrupData` → `LeafPeekData`, "MSy server" →
   "LeafPeek server", other "MSy" → "LeafPeek".
2. The package, command, settings, logger and recording field use the new name, with no fallback to the old ones
   (clean break).
3. The TCW project ID becomes `leafpeek`; the three work items whose folder names carry the old name are renamed
   with `tcw work rename`.
4. The owner's data folder moves from `~/MapleSyrupData` to `~/LeafPeekData`.
5. After the commit and with the owner's leave (given in chat), history is squashed to one commit, with the old
   history kept on a local backup branch.

## Non-goals

- This item's own request, spec, plan and folder name keep the old name: they describe the rename.
- The contents of the owner's data folder are not rewritten. 29 recording and label files there say what wrote
  them (`"maplesyrup": "0.0.1"`, `drafted_by: maplesyrup collect`); that is a record of the past, nothing reads it
  as a name, and rewriting 8.8 GB of recordings risks them for nothing.
- Renaming the GitHub repository and the local folder (the owner does both); force-pushing (only on the owner's
  word in chat).
- Any change of behaviour.

## Design

A scripted text replacement over tracked text files (`git grep -I`), in a fixed order so the longer names go first
(`MAPLESYRUP_`, `MapleSyrupData`, `MapleSyrup ("MSy")`, `MSy server`, `MSy`, `MapleSyrup`, `maplesyrup`), leaving out
this item's folder. Before it, the three work items are renamed with `tcw work rename`, which rewrites references to
them. The package folder moves with `git mv`, the editable install is redone, and the stale `maplesyrup.egg-info`
is deleted.

## Acceptance criteria

1. `git grep -Ii 'maple *syrup\|\bmsy\b'` outside this item's folder prints nothing.
2. `.venv/bin/leafpeek --version` prints `leafpeek 0.0.1`; `.venv/bin/maplesyrup` does not exist.
3. `.venv/bin/python -c "import maplesyrup"` fails; `import leafpeek` works.
4. With `LEAFPEEK_DATA` unset, `leafpeek.frames.data.data_folder()` is `~/LeafPeekData`; with it set, that folder.
   `MAPLESYRUP_DATA` has no effect.
5. `~/LeafPeekData` holds what `~/MapleSyrupData` held (same file count and size); `~/MapleSyrupData` is gone.
6. `.venv/bin/pytest`: the same counts as before the rename (575 passed, 4 skipped).
7. `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports 0 errors; `tcw work list` names items
   `leafpeek.work/…`.
8. After the squash: `git log --oneline` on main shows one commit, its tree is the same as the rename commit's
   (`git diff <rename commit> main` is empty), and a local branch keeps the old history.

## Risks

- A blind replacement hits something it should not. Mitigated by the order above and by reading the diff of
  non-mechanical spots (the `("MSy")` phrase, slugs, the old-name history in this item).
- Commit hashes cited in records (for example 82c550d) point nowhere after the squash. Accepted by the owner's
  choice; the backup branch keeps them locally.
- A force push leaves the old commits reachable on GitHub by hash for a while; that is GitHub's behaviour.
- After the owner renames the project folder, Claude Code's memory for this project lives under a folder named
  after the old path; the closing report says how to move it.

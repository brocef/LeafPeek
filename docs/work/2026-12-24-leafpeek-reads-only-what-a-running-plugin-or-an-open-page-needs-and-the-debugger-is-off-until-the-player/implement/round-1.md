# Implement round 1

Branch `debugger-off`, worktree `.claude/worktrees/debugger-off`. **Only part 1 of the request: the Debugger is off by default.** Part 2, reading only what is needed, is
still to be planned; it has no spec and no plan. Part 1 was built straight from the request.

## What was done

1. **`on: false`** in `leafpeek/plugins/debugger/plugin.yaml`. That covers `leafpeek run`, a browser page's reader and a host of one's own.
2. **`leafpeek run` says at its start** which plugins run and which are turned off. It used to name all of them as running.
3. **Tests that need the Debugger** turn it on themselves (`tests/debugger_on.py`), and so does the browser check of `tools/browser_reading/reading.py`.
4. **The documents** say that it is off at first and how to turn it on. The capabilities in `capabilities.yaml` were changed with it.
5. **In a commit of its own:** the README's picture of the Market Analyzer is 867 page pixels high, not 850, so the shop's whole card is in it (251,144 bytes).

## Decisions

- **Old settings files are left as they are.** LeafPeek wrote `started: true` into the Debugger's file at the first start, so the file does not say whether the player chose it.
  Whoever used LeafPeek before therefore keeps the Debugger on until they turn it off, also a player who never chose. Turning it off for them would also turn it off for a
  player who had turned it on again. The owner may decide otherwise.
- **Development mode does not turn it on.** A plugin's first setting is written into the player's file at the first start, so another default there would write the player's
  settings. The owner's own files say `started: true` if they were made before this change.

## What the request got wrong

It takes for granted that LeafPeek knows who has chosen. It knows it of `started: false` only (above).

## Tests

- 2,475 passed and 2 were skipped (both need Windows' fonts), in the 30 test files near the change, with two workers. The full suite was not run.
- With `on: false` taken out, 13 tests failed. The test of an old settings file passes without the change, as it should; it failed once the host was made to ignore the file.
- The small page of the browser reader was built, and its test turned the Debugger on there with Run.
- **Not run:** the official web app's browser tests, whose texts changed (`official-web-app/test/browser/share.test.ts`, `test/real-reader.ts`), nor its type check. Its packages are not installed in this worktree.
  Only the script that makes the hanging reader was run by itself, and it worked.
- **Not run:** anything on Windows.
- `check-rules` found nothing, and `tcw validate` gave no errors.

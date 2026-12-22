# Implement, round 1

Branch `server-part-1`, worktree `.claude/worktrees/server-part-1`. It answers the review of the spec and plan in the comment of
2026-12-22 05:17:22 UTC; there is no earlier rejection.

## What was done

1. **Spec and plan** corrected by the review's seven findings, before any code.
2. **`submit`** returns the pixels it took.
3. **`Hide`** (`leafpeek/host/hide.py`), and logs, views and `problem` events that use it. `Host(hide_computer=True)`.
4. **Held plugins:** `Host(checking=True)` and `begin()`. All are subscribed before the first program starts.
5. **Answers:** the asked `M`, `D`, and `about` and `ask` in `E`.
6. **`R`**, the last picture again.
7. **`--checking` and `S`.**
8. **The process hides**, the answer to a `G` included, with a test that searches a real run for leaks.
9. **`TZ`:** a time zone Python cannot use stops the start with code 2.
10. **Documents and records:** `docs/displays.md`, `docs/design.md`, `docs/plugins.md`, the release note, the capability `host/process` and the term
    `host-process`. The README does not change: it says nothing of `submit`, and only names `host-process`.

## Test results

- The files the change touches and their neighbours (13 files, `-n 2`): 777 passed. Timing tests of `test_hide.py` and `test_host_process.py`
  (`-n 0`): 34 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. Nothing under `leafpeek/platform/` and no dependency changed.
- No existing test was edited; `tests/test_host.py` and `tests/test_engine.py` only gained tests.
- The full suite was not run: the orchestrator runs it.

**Tests that passed at their first run**, since they keep what already works: the time zones Tokyo, `Nowhere/Bad`, `AAA-14:00` and none; what ends the
process today (C8). The gain message told once (C3) was written together with `R`; the helper that counts gains holds it too, so it stays green even if `R` is not marked as
"again". The tests of `again` itself do go red then (tried).

## Attempts to get a path past the cleaning

- **By script:** about 190,000 texts for each of a dozen seeds: known folders with odd names (quotes, accents, brackets, emoji, spaces) in 15 forms after odd
  beginnings, and quoted unknown paths after odd titles. The last three runs found nothing.
- **A real process** reached through links, with a plugin that prints every path it knows: its views and every file in the player's folder were searched.
- **64,000 odd messages and damaged pictures** to `Process.handle`: none ended it.

Found this way and fixed, each with a test: a name with both kinds of quote; text quoted more than once; bytes; `C%3A%5C` in an address; a folder right after `…`; a folder
beside a known one (`op{y}`); the operator's home when `HOME` is another; Python's version in `python314.zip`; half a folder at the end of a cut line.

**Still open, by decision or by nature:**

- an unknown path with a space and no quotes, or right after a letter;
- what a plugin draws: the plugin library shows an error's text in the panel, path included;
- unknown paths in a plugin's own lines.

## What the plan or spec got wrong

- `Hide` is in a file of its own, not in `logs.py`, so that `logs.py`, which `web-controls` changes, changes little.
- The spec shortened a quoted path of one part (`'/tmp'`). It stays as it is: shortening hides nothing there.
- `~/…` paths are shortened in LeafPeek's lines too, and a folder that holds a known one is only `…`: its name could be the operator's.
- The spec's list of forms was too short; it now has what the search found.

## Merging

`main` (33d68f3c) merges cleanly. `web-controls` conflicts in `docs/design.md`; it did with `main` alone, before this change. The code merges.

## Not checked

- Windows and Linux. Windows paths were tested as text only.
- A real browser share, a real game, many processes at once.
- The QA plan's steps by hand; tests cover steps 2 to 5 in part (`R` was not sent for ten seconds).

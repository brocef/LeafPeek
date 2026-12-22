# Round 1

Branch `hide-forms`, worktree `.claude/worktrees/hide-forms`, from main bd6f43c7. Merging is left to whoever moves the item on.

## What was done

1. **Decoded copies** (`leafpeek/host/hide.py`). The search that reads the text also reads a copy with an address's codes decoded, and one with those
   of JSON and Python decoded too. What it finds is replaced at its place in the text. 50 new cases were seen failing first.
2. **The time.** 24 new pieces in the timing test, all within its limits.
3. **The panel** (`leafpeek/host/plugins.py`, `leafpeek/host/ui_parts.py`). The texts of a plugin's panel are cleaned once per drawing, on the thread
   that checks it, by step 1. Ids stay. The test was seen failing first in a host that hides; in one that does not, the error stays whole.
4. **Documents:** `docs/displays.md`, `docs/plugins.md`, `docs/design.md` (section 12.5 and the review history), the release note.

Record changed: `leafpeek.capabilities/host/process`.

## Measured, on this Mac

- 7,246 made-up texts of 40,000 letters, the most that is ever read: many percent signs, codes within codes, broken codes, random mixes. The worst took 182 ms:
  `\u300c` and then only backslashes. The slowest repeated pieces took 4 times as long as for a quarter of the text, so the time grows with the
  length. Before this change they took a third to a half as long.
- A text of 10 MB for a view: 2 ms, since only its start is read.
- A panel with 20,000 letters of the slowest pieces tried: 66 ms.
- 40,000 random chains of one to three writers (address, JSON, Python's quoting, bytes) around a known folder: found in every one. This was a script,
  not a test of the repository.

## Tests

- 24 test files, with `-n 2`: 2,075 passed, none failed. Their timing tests in one process: 90 passed, none failed.
- `check-rules leafpeek/` exits 0; `tcw validate` finds nothing.
- Not run: the full suite, and Windows.

## What the plan or spec got wrong

- The plan did not see that two existing tests make a plugin's run without starting a program. The run's default is now set where they set it up
  (`_fresh_state`); the tests are unchanged.
- The QA plan is not posted: the worker's rules do not allow it. Its text was handed to the orchestrator.

## What stays uncovered

- A folder right after a letter, in code or not.
- An address encoded more than three times, HTML's `&#x2F;`, base64.
- A plugin's shapes, `data`, ids and own page.
- Paths in no known folder, in a plugin's log and panel, and inside encoded text in LeafPeek's own lines.

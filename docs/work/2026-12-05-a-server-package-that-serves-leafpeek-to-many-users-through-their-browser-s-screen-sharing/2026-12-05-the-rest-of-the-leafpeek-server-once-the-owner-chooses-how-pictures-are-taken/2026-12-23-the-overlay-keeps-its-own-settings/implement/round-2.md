# Implement, round 2

Branch `overlay-settings`, worktree `.claude/worktrees/overlay-settings`, with `main` merged in first. It mends what the code review of round 1 found, and three tests that failed in the full run.

## The failing tests

| Test | What was done |
|---|---|
| Two in `tests/test_settings_window_tools.py` | The stream must hold exactly what the overlay says by itself: its text size, and that it goes (finding 4). Anything else, such as what a started program prints, still fails them |
| `tests/test_web_answers.py`, a setting the host refuses | It uses `log_files_kept` in place of `capture_delay` |

## The findings

| | Finding | What was done |
|---|---|---|
| 1 | A display from before `when` draws the alternatives on top of each other | Right. The spec is corrected, with no second field, as decided. `docs/displays.md` has "Keys that a display must know": `when`, the tone `remembered` and `age`, `problem`, and `reading` or `notices` |
| 2 | A folder that cannot be written keeps a notice on the game | Right. It is told once and logged once, until the file could be written again. It is still tried each second |
| 3 | Documents that name old settings | Right: the five notes and `docs/design.md` (the Debugger's groups). A search of the documents, the library, the guides and the examples found no other |
| 4 | A wrong text size can stay | Right, and small to mend. `leafpeek overlay` says that it goes, with the size `null`. The host then forgets the size, and an overlay that stays says its own. Two that stay say theirs once each and no more |
| 5 | Unknown names in `settings` are dropped | Right. They are kept as they are |
| 6 | Two overlays share one temporary file | Right. Each has a name of its own, and a try that failed leaves no file behind. `docs/displays.md` says that the last to save wins |

## Test results

- Python: the 86 test files that name the overlay, settings, displays, web answers or release notes: 5908 passed, 35 skipped. Their timing tests and the full suite were not run.
- Web: `npm test` passed. No file under `web/` changed, but its tests read `tests/web_cases/answers.json`.
- `check-rules` and `tcw validate` found nothing.
- Each new test was seen failing: before the mend, or with its part of the mend taken out.

## What the plan or spec got wrong

- The spec said that an older overlay shows everything at the usual size (finding 1).
- The spec did not say what becomes of the text size of an overlay that goes. It does now.

## Known limits

- An overlay that is stopped by force, or whose views end, does not say that it goes, so its text size stays until another is said. The program that connects it can send the message for it
  (`docs/displays.md`).
- When an overlay goes, labels are placed for the usual size until the one that stays has said its own, at its next drawing.

## Records changed

No capability or term. `docs/displays.md`, `docs/design.md` (12.5 and the review history), this item's release note and the five others.

## Rejections answered

None: no review round is recorded. The findings came from the orchestrator.

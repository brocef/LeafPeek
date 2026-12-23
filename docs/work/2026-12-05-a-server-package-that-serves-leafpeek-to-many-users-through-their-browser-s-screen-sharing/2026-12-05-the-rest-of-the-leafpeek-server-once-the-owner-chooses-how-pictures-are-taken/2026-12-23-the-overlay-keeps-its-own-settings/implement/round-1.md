# Implement, round 1

Branch `overlay-settings`, worktree `.claude/worktrees/overlay-settings`. `main` is merged into it, with the setting for pictures a second (`picture-rate`) and the share kit.

## What was done

1. **What the old code drew, written down first.** `tests/fixtures/hidden_drawings.json` was made by the code of commit 69f72076: the Market Analyzer's labels and panel for 6 scenes, 4 text
   sizes and all 16 combinations, and the Debugger's drawing with all shown, each kind hidden alone, and none shown.
2. **Groups and `When`.** A plugin declares `groups` in `plugin.yaml`, and `When` puts drawings in them. The host checks both, and the view gives each plugin's groups.
3. **The Debugger** has seven groups and no setting of its own but `started`.
4. **The Market Analyzer** has four groups. It works out a row's labels for each combination that can differ for that row (`by_choice`, `conditions`).
5. **The overlay's own settings** are in `leafpeek/host/overlay_settings.py`. The host only remembers the text size, and offers earlier choices as `earlier`.
6. **The settings window** has a part "On this overlay". It is 536 interface pixels high, 108 more than before.
7. **The web page** has no "Show on game". It, the plain page and the library's reader show each group as declared.
8. **Documents and records:** `docs/plugins.md`, `docs/displays.md`, `docs/design.md`, `README.md`, the release note, eight capabilities, the new term `drawing-group`, and the terms `setting` and
   `settings-window`.

## Test results

- Python: every test file this branch changes, and those of the built app, the look, the logs and the overlay: 3776 passed, 2 skipped (both need Windows). The full suite was not run, as asked.
- Web: `npm test` 631 and 6 passed; `npm run check:next` and `npm run build:app` passed.
- `check-rules` and `tcw validate` found nothing.
- The official web app, whose folder is not changed, with the changed library: its types are right, and 348 of its 349 plain tests pass. `the run answers at 127.0.0.1 alone` fails
  each time on this Mac: it connects to each of the computer's network addresses, and runs out of its 5 seconds. It was not run on `main`. `npm run test:full` was not run.
- Fifteen parts of the change were taken out one at a time; each made at least one of the tests fail.
- **Cost (criterion 5):** a drawing of 6 rows takes 0.4 to 0.9 ms and is at most 7.8 KB. The limits are 20 ms and 60 KB.

## What the plan or spec got wrong

- **More tests than planned used the three settings as examples** (`tests/test_host_settings.py`, `tests/test_settings.py`, the web page's settings tests). They use other settings now.
- **The host's `first_values` and the settings file's `first`** had no user left once the core stopped reading `overlay.json`. They are removed, with two tests and part of a third.
- **A file that cannot be written** is tried again each second, which the spec does not say. The player is told only when the second try fails, since on Windows another program
  can hold a file for a moment.
- **The guess in the spec that groups alone could be enough** for the Market Analyzer was already given up there; nothing new was found while building.

## Known limits

- With two overlays on one host, the labels that plugins place on the game follow the text size said last.
- Who deletes `overlay.json` gets the choices from before this change again, as long as the settings files hold them.
- Not tried on Windows, and not looked at on the game: the spec's QA plan does the second.

## Rejections answered

None; this is the first round.

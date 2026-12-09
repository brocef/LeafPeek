---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), on the uncommitted tree against a1af176.

## Checks

- `.venv/bin/pytest -q`: 1598 passed, 4 skipped. The item's own test files: 96 passed, with the Mac canvas tests run
  rather than skipped.
- check-rules exit 0; `tcw validate` clean.

## Criteria

- 1 to 18 are met, each by named tests in test_settings_window.py, test_host.py, test_settings_window_tools.py,
  test_desktop.py (19 tests, one per sentence of criterion 15), test_targets.py, test_overlay.py and test_plugins.py.
- 19: the check-rules part is met; the rest is QA (items 4 and 5).
- 20 and 21 are QA.
- 22 is met once finding A is fixed.

Departures 1 to 10 are confirmed:
- 1: the window is 428 high locally and 408 remotely. It opens 30 pixels down, so it still fits a 600-high game. A
  one-row notice would cut the spec's own missing-file sentence to about a third.
- 2: the Mac call lists only LeafPeek's own windows, and only the test uses it.
- 3: `host.folder/"recordings"` is the same folder as `recordings_folder()` in `leafpeek run`, and a test proves it.
- 6: "Click again to close" is harmless; the button's width comes from the longest of its texts.
- 10: `build` passes `LocalTargets(host)`.

## Game rules

- Only the button windows and the new dialog window take the mouse. Both are borderless panels that never become
  active, so they never take the keyboard.
- The dialog view drops every mouse event, and the drawing window still ignores the mouse.
- No new code reads the game's window or sends it anything.

## Opening places

- A target is one of four kinds. The only web address is the fixed issues address.
- Local paths come only from `Host.settings_file` and `logs.where`, built from plugin folder names.
- The remote targets never build a path.
- No shell is used, and every path is absolute.
- No test really opens anything.

## Host

`stop()` joins the host's thread before emptying the queue, so a message is neither handled twice nor lost from the
overlay. `settings_file` is a single dictionary read.

## Combined review (deal labels 8520494, screenshot limit a1af176, this item)

- The shared drawing function is the old body, moved, and it keeps `Text.background`. The backing tests pass,
  through both the host and the overlay.
- `plugin.py` and `host/plugins.py` are untouched. `Dialog` never becomes a message.
- The start-up order in run.py is unchanged, with `tidy(host)` before the overlay's loop.
- View screenshots opens the folder the screenshot limit trims.
- No defect comes from the three items landing together.

## Findings

Belongs to this change:
- A. docs/design.md 12.8 still said the overlay "lets clicks and keys through" and "only clicks on a button do not
  reach the game", which the new settings-window paragraph contradicts. Fixed by the orchestrator: it now lets clicks
  through "except on its buttons and settings window" and "never takes the keyboard", and "only clicks on a button or
  the settings window do not reach the game".
- B. With the window open, two buttons read "Hide": the toolbar's and the chosen plugin's. The spec designed it this
  way; watch it at QA.

Needs a separate change (not filed: both are minor, and D is already a known effect in the plan):
- C. A message sent after `stop()` has emptied the queue, for example from the `--page` web thread, is dropped
  without notice. This was already true before this item.
- D. A `started: true` still queued at shut-down starts the plugin and ends it at once.

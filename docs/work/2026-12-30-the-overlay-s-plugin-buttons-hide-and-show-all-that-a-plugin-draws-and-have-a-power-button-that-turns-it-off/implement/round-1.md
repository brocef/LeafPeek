# Implement, round 1

**Written afterwards,** on 30 December 2026, from the commits. The writer did not build the change. The item's stage was moved from request to implement only then, when the code was in `main` already.

Built on the branch `next-dock-buttons`, with a later mend and a live test on `next-round-five`. In `main` since d94293e47.

## What was done

| Plan's step | Commit | What |
|---|---|---|
| 1, 2, 3 | df385a058 | The dock's two buttons for each plugin (`rust/overlay/src/dock.rs`), what a press does and the wait for the plugin's answer (`rust/screen/src/`), and the dock of version 0.3 for the answer books (`rust/dev/src/host/screen.rs`) |
| 4 | e297bfc23 | Documents, capability and release note |
| after a review | 9d83ac581 | Plugins with no room are behind "+N", so Settings and Hide stay in the picture. A clock that goes back ends the wait |
| after a look at the picture | 91e8ee0bc | The power sign is an open ring on a faint dock too. No press on a plugin's place reaches the game |
| beyond the plan | d75fe76ff | The settings window's list cuts titles and problems by their measured width. A long title ran under the word at its right |
| beyond the plan | 0d21e8d95, e67814817 | A live test on Windows: `a_press_on_a_plugins_name_hides_it_and_one_on_its_power_sign_turns_it_off` in `rust/windows-dev/tests/own_overlay.rs` |

**Finished afterwards,** also on 30 December 2026, on the branch `records-after-merge`:

- **A test for the paler name of a hidden plugin that is off,** which had none: `the_name_of_a_hidden_plugin_stays_paler_while_it_is_off` in `rust/screen/tests/dock.rs`. The code was right already.
- **Four of the README's pictures** were made again with `cargo dev readme-pictures`: `overlay.png`, `overlay-unread.png`, `overlay-tracker.png` and `overlay-settings.png`. Compared with the old ones, only pixels in the dock's rows differ. `overlay-equipment.png` came out the same, since no dock is in it. The web page's three pictures show no dock and were not made. The README's text and `alt` texts still fit.
- **The spec's sentences on the dot** say what holds now.

## Test result

Run for this round, on 4d4361793 on a Mac:

- `cargo dev test picture reader market screen overlay web dev`: 723 tests passed, 0 failed, 11 left out. All tests of `rust/screen/tests/dock.rs` are among them.
- `cargo dev host` with `host-loop.jsonl`, and `cargo dev overlay` with `overlay.jsonl.gz`: equal, but for the places that are named as different on purpose. No commit of this item changed a book.

Run after the afterwork, on the same Mac:

- `cargo dev test screen`: 32 tests passed, 0 failed, the new one among them.
- `cargo dev test dev`: 266 tests passed, 0 failed.
- With a fault planted, so that a plugin that is off always counts as shown, the new test failed and the other 16 of that file passed. The fault was taken out again.
- `cargo fmt`, `cargo clippy` and `check-rules`: no complaint.

**On Windows,** the live window tests passed on 230ad1469, the new one among them: 82 passed, 0 failed, 2 left out. This stands in the comment of 31 December 2026, 02:34 UTC, on `2026-12-30-players-run-leafpeek-in-the-browser-plugins-stand-apart-from-the-core-and-the-overlay-only-draws`.

## What the spec got wrong

- **The dot takes a press now.** The spec says, under "Where a press counts", that the dot is part of neither button and that a press there goes to the game. Since 91e8ee0bc the name's button is the whole of a plugin's place, and the power sign's lies on it. So a press on the dot does what the name does. `docs/design.md` says so, and `a_press_meant_for_one_never_does_the_other` holds it. The spec was corrected afterwards, under "Where a press counts" and "Not wanted".
- **Cutting the names was not enough.** With many plugins or large text, Settings and Hide could still lie outside the picture. The spec has "+N" since 9d83ac581.

## Not done, or not on record

- **What the added windows cost on a Mac,** which the plan's step 5 asks for: `docs/design.md` tells only how many there are, two for each plugin. No measured time was found.
- **Planted faults,** also of step 5: no result was found.
- **The power sign's ring** shows brighter spots on a faint dock, where its short lines overlap. This was left for later.
- **The dock in the real game** was not tried.

## Records

- **Capability** `apps/overlay`: changed in e297bfc23. It names the click on the name and the power sign.
- **The file `capabilities-start.yaml` holds the capability as it is after the change,** since the item was moved to implement so late. It does not show the state before.
- **Documents changed:** `docs/design.md`, `docs/displays.md`, `docs/plugins.md`, the release note, and four pictures in `docs/screenshots/`.

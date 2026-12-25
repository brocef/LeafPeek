# Plan: the overlay is minimized before play

Work item: `leafpeek.work/2026-12-25-hide-the-overlay-while-the-launcher-the-login-the-world-and-channel-or-the-character-select-screen-is-shown`.
Written 2026-12-25 from `spec/spec.md` (criteria 1 to 14).

**This item is built and merged first.** It waits for nothing. The other item (`2026-12-06-detect-the-server-and-channel-…`) uses its steps 2 and 3.

Tests pass after each step. Near tests run while building; the full suite once before the merge, on the Mac and on Windows.

## Steps

### 1. The launcher is not the game

- **Files:** `leafpeek/platform/mac/windows.py`, `tests/test_mac_windows.py`.
- `LAUNCHER = (802, 600)`, the size of the whole window. `is_game` answers False for it. The text at the file's top says what was measured.
- **Proof:** criterion 11. Tests with made-up window entries, as the file has them.

### 2. What one picture shows

- **Files:** new `leafpeek/builtin/before_play.py`; new `leafpeek/builtin/templates/before-play.png` (the four marks side by side, cut from picture 11 of `login-channel-2026-12-25`); new `tests/test_before_play.py`; `pyproject.toml` only if its list of packaged files does not take in the new template by itself.
- `shows(pixels) -> "book" | "plain" | None`. The marks' places stand in a table by picture size, with one row, 1366 × 768. `book_at(pixels)` gives the picture at normal size when the book is found, for the other item.
- Look at the cut marks before committing them: no name, ID or logo (criterion 14).
- **Proof:** criteria 6, 7 and 8, on a made-up picture: the marks pasted on noise. The real book from the recordings, where the data folder has them; those tests skip elsewhere, as others do.

### 3. The flag in the engine

- **Files:** new `leafpeek/engine/before_play.py` (`BeforePlay`, fed with each observation, with no clock of its own); `leafpeek/engine/loop.py`; `tests/test_before_play.py`.
- `Engine.process` tells it the time, the window's number, the reason for no picture, whether the status bar's panel was found or `covered`, `again` and `parts`. `shows` is called only when the bar is not there and the picture is whole and new.
- The answer is `state.before_play`, replaced together with `state._looked`.
- To know about the status bar, `process` takes the `level` area and the reason of its reading. Nothing is searched for twice.
- **Proof:** criteria 1 to 5 and 13. The speed is checked beside the others in `tests/test_panel_search_speed.py`.

### 4. The view and the overlay

- **Files:** `leafpeek/host/host.py` (`view`), `leafpeek/host/placing.py` (`bare`), `leafpeek/host/screen.py`, `tests/test_overlay.py`, `tests/test_host.py`, `tests/test_placing.py`, `tests/test_overlay_command.py`.
- `Screen` keeps `_opened`, whether Show was pressed in this stretch. `minimized` is `self.hidden or before_play and not self._opened`; every place that asks `self.hidden` for drawing asks this instead (`screen.py:381`, `:387`). `_toggle` and `_settings_button` set `_opened` before play and `hidden` in play.
- When `before_play` goes on, the settings window is closed; when it goes off, `_opened` is forgotten.
- **Proof:** criteria 9 and 10.

### 5. No debug pictures before play

- **Files:** `leafpeek/host/diagnostics.py`, and its tests (find them with `grep -rl Failures tests`).
- `Failures.of` gets `before_play` and then leaves `status_bar` out, which also ends its time.
- **Proof:** criterion 12.

### 6. Checks

- `check-rules leafpeek/`, `npm test` (the view's examples in `web/library/test/pages/views.ts` get the new key), and `tests/test_reader_in_browser.py` run and not skipped, since the engine changes.
- `npm run build:app` only if anything under `web/library/` or `web/local-app/` had to change; none is expected.

### 7. Documentation Sync

| File | What |
|---|---|
| `docs/design.md` | 5.3: the launcher's size and why the 800 × 600 limit does not leave it out. A short section after 6.3 on the screens before play. 12.5: the overlay before play. |
| `docs/displays.md` | `before_play` in the view. |
| `docs/compatibility.md` | Rows "Minimized before play": supported at 1366 × 768 on the Mac; untested at other sizes, on Windows and from a browser. |
| `docs/privacy.md` | No picture of the login is saved by itself. |
| `docs/recordings.md` | "Debug pictures": the status bar's absence before play is not one. |
| `README.md` | One sentence, only if its part on the overlay tells when it hides. |
| `docs/release-notes/upcoming/<this item's folder name>.md` | "Changed" and "Fixed" (the launcher). |
| Capabilities and taxonomy | As `capabilities.yaml` names them. |

Not fired: `docs/plugins.md` (plugins get nothing new), `docs/screenshots/`, `AGENTS.md`, `CONTRIBUTING.md`.

### 8. Later, when the recording is there

`tasks/before-play-2560.yaml` asks for the screens at 2560 × 1440. When it arrives: measure the four marks there, add a row to the table of places, extend the tests and `docs/compatibility.md`, and delete the task. The merge does not wait for it.

## Verification

What tests cannot show, for the owner's QA (the comment "QA plan"):

- that the overlay leaves and returns quickly enough to the eye;
- that nothing is drawn over the launcher;
- that Show works there.

Old debug pictures of these screens (six on this Mac, named `status_bar`) can be deleted after the merge; that is the owner's choice.

# Plan: the overlay is minimized before play

Work item: `leafpeek.work/2026-12-25-hide-the-overlay-while-the-launcher-the-login-the-world-and-channel-or-the-character-select-screen-is-shown`.
Written 2026-12-25 from `spec/spec.md` (criteria 1 to 14), and corrected the same day after its review (`plan/review-round-1.md`).

**This item is built and merged first.** It waits for nothing. The other item (`2026-12-06-detect-the-server-and-channel-…`) uses its steps 2 and 3.

Tests pass after each step. Near tests run while building; the full suite once before the merge, on the Mac and on Windows.

## Steps

### 1. The launcher is not the game

- **Files:** `leafpeek/platform/mac/windows.py`, `tests/test_mac_windows.py`.
- `LAUNCHER = (802, 600)`, the size of the whole window. `is_game` answers False for it. The text at the file's top says what was measured.
- **Proof:** criterion 11. Tests with made-up window entries, as the file has them.

### 2. What one picture shows

- **Files:** new `leafpeek/builtin/before_play.py`; new `leafpeek/builtin/templates/before-play.png` (the four marks side by side, cut from picture 11 of `login-channel-2026-12-25`); new `tests/test_before_play.py`; `pyproject.toml` only if its list of packaged files does not take in the new template by itself.
- `book_at(pixels)` gives the picture at normal size when the book is found, else None; the other item reads that picture. The marks' places stand in a table by picture size, with one row, 1366 × 768. `known_size(pixels)` says whether the table has the picture's size; the other item asks that too.
- Look at the cut marks before committing them: no name, ID or logo (criterion 14).
- **Proof:** criteria 6, 7 and 8, on a made-up picture: the marks pasted on noise. The real book from the recordings, where the data folder has them; those tests skip elsewhere, as others do.

### 3. The flag in the engine

- **Files:** new `leafpeek/engine/before_play.py` (`BeforePlay`, fed with each observation, with no clock of its own); `leafpeek/engine/loop.py`; `tests/test_before_play.py`.
- `Engine.process` tells it the time, the window's number, the reason for no picture, whether the status bar's panel was found or `covered`, `again` and `parts`. `book_at` is called only when the bar is not there and the picture is whole; one sent again too.
- The answers are two new fields of `Looked`, `before_play` and `played` (this window has shown a status bar), so they are of one picture with the areas. An observation without a picture keeps both; a window that is gone or replaced sets both back.
- `StateView._in_play(time)` answers True when the last picture is the one of that time, `played` is on and `before_play` is off. Step 5 asks it.
- To know about the status bar, `process` takes the `level` area and the reason of its reading. Nothing is searched for twice.
- **Proof:** criteria 1 to 5 and 13. The speed is checked beside the others in `tests/test_panel_search_speed.py`.

### 4. The view and the overlay

- **Files:** `leafpeek/host/host.py` (`view`), `leafpeek/host/placing.py` (`bare`), `leafpeek/host/screen.py`, `leafpeek/tools/overlay.py`, new `tests/test_overlay_before_play.py`, `tests/test_overlay_page.py`, `tests/test_host.py`, `tests/test_placing.py`.
- `Screen` keeps `_opened`, whether Show was pressed in this stretch. `minimized` is `not self._opened if before_play else self.hidden`; every place that asks `self.hidden` for drawing asks this instead (`screen.py:381`, `:387`).
- `_toggle`, `_hide_all` and `_settings_button` set `_opened` before play and `hidden` in play, through one small method, so that none is forgotten.
- When `before_play` goes on, the settings window is closed; when it goes off, `_opened` is forgotten.
- `placing.bare` keeps `before_play`; `_without_view` in `leafpeek/tools/overlay.py` takes it out, as it does `text_size`.
- **Proof:** criteria 9 and 10.

### 5. Nothing from before play is saved by itself

- **Files:** `leafpeek/host/diagnostics.py`, `leafpeek/frames/clips.py`, `leafpeek/tools/run.py` (`build`), `tests/test_clips.py`, and the tests of `Failures` (find them with `grep -rl Failures tests`).
- **Which picture (found while building).** `Clips.latest` can be the first picture of the login, which the engine has not read yet, while the watcher still acts on the one before. So `Clips.latest_in_play` gives the newest picture noted as play, and a debug picture is of that one.
- **Debug pictures.** Before play, and while `played` is off, `Watcher.step` gives `Failures.of` None for the areas, as without a picture.
- **Automatic recordings.** `Clips` gets a function `in_play`, which `build` sets to the engine's `StateView._in_play`, beside `clips.kept`. Without one it saves everything, as today.
- **When it is asked.** `next()` hands a picture on before the engine has read it. So at the start of the following `next()` `Clips` asks about the picture before, and notes the answer beside it in `_kept`. Only then does it go into an automatic recording. A picture that the engine could not handle is left out; an observation without a picture always goes in. The last one is asked about before the recording ends.
- `save` puts only those pictures of `_kept` into the queue that were noted as play. When none is left, `_write` makes no recording instead of failing on its first picture.
- `capture`, `capture_to`, `record_to` and `save(…, until_closed=True)` (`--record`) take every picture at once, as today.
- **Proof:** criterion 12, with a made-up source and an `in_play` that the test sets. One replay of `auto-new-level-digit-20261216-130102`: a recording asked for at picture 25 begins with picture 21.

### 6. Checks

- `check-rules leafpeek/`, `npm test` (the view's examples in `web/library/test/pages/views.ts` get the new key), and `tests/test_reader_in_browser.py` run and not skipped, since the engine changes.
- `npm run build:app`: the examples in `views.ts` count as an input of the built web app, so its `built-from.json` changes, and nothing else in it.

### 7. Documentation Sync

| File | What |
|---|---|
| `docs/design.md` | 5.3: the launcher's size and why the 800 × 600 limit does not leave it out. A short section after 6.3 on the screens before play. 12.5: the overlay before play. Where it tells of automatic recordings and debug pictures: what they leave out. |
| `docs/displays.md` | `before_play` in the view. |
| `docs/compatibility.md` | Rows "Minimized before play": supported at 1366 × 768 on the Mac; not yet at other sizes; untested on Windows and from a browser. |
| `docs/privacy.md` | At "What it saves by itself": pictures of the login, the channel and the character screens are left out where LeafPeek recognises them, at 1366 × 768. At another size one can still be saved after logging out of the game. |
| `docs/recordings.md` | "Debug pictures": the status bar's absence is none before play, nor until the window has shown one. Automatic recordings: what they leave out, and that captures, tasks and `--record` stay whole. |
| `README.md` | One sentence, only if its part on the overlay tells when it hides. |
| `docs/release-notes/upcoming/<this item's folder name>.md` | "Changed" and "Fixed" (the launcher). It says that this works at 1366 × 768, and that at every other window size, such as 1920 × 1080 or 2560 × 1440, the overlay stays open on these screens for now. |
| Capabilities and taxonomy | As `capabilities.yaml` names them. |

Not fired: `docs/plugins.md` (plugins get nothing new), `docs/screenshots/`, `AGENTS.md`, `CONTRIBUTING.md`.

### 8. Later, when the recording is there

`tasks/before-play-2560.yaml` asks for the screens at 2560 × 1440. When it arrives: measure the four marks there, add a row to the table of places, extend the tests and `docs/compatibility.md`, and delete the task. The merge does not wait for it.

`tasks/logging-out.yaml` asks for a logout at 1366 × 768 (the spec's first risk). When it arrives: replay it, and see that no picture with the login in it counts as play. If one does, leave out the pictures just before the book too. The merge does not wait for it either.

## Verification

What tests cannot show, for the owner's QA (the comment "QA plan"):

- that the overlay leaves and returns quickly enough to the eye;
- that nothing is drawn over the launcher;
- that Show works there.

Old debug pictures of these screens (six on this Mac, named `status_bar`) can be deleted after the merge; that is the owner's choice.

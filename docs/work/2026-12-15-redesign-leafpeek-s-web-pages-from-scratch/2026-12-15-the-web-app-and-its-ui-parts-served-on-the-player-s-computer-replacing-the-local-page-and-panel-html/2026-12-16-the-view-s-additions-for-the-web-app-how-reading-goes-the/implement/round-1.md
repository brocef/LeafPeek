# Implement, round 1

Built in the worktree `.claude/worktrees/agent-a401670c0d3969e7a` on the branch `worktree-agent-a401670c0d3969e7a`, after
fast-forwarding it to main at `047b4643`. Not merged; that is left to whoever moves the item on.

## What was done, step by step

1. **`data_folder`'s description** (`0ed76e31`). `leafpeek/host/settings.yaml` now says "On Windows, write it with / between
   folders."; the two tests that looked for "double quotes" now check the new words and that the quotes are gone, and a new
   test checks the description exactly. The spec was edited as the orchestrator's plan comment (20261216T221305Z) asked: the
   non-goal "A grace period for brief capture failures" and the risk "A brief capture failure shows as 'no picture'" are gone;
   "When it changes" states the brief-failure rule; criterion 4 is restated and 20 and 21 are added; a line under the
   header says the spec was edited here.
2. **One setting's declaration as JSON** (`cb1e2b9f`). `settings.declaration(setting)` gives exactly the seven keys, `local` left
   out. Test in `tests/test_settings.py`.
3. **The engine's `reading`** (`0d4e5f9c`). New `leafpeek/engine/reading_status.py` (`ReadingStatus`, `WAITING`, `PictureRate`,
   `COUNTED`). `loop.py` gains `BRIEF`, used by `_explain` and by the new `_reading_after`, which reads `_failing` after
   `_explain` has run, so a brief failure changes nothing until the notice is due (`FAILING`). `state.reading` is set right
   after the values, so an observation whose handling raises changes neither it nor the count. Tests in the new
   `tests/test_reading_status.py` (criteria 1 to 4, 6's second half, 20, 21, and the raising case). Breaking the brief rule
   on purpose turned criteria 20 and 21 red, as expected.
4. **The view's four keys** (`fcc57bca`). `Host.view()` gains `reading` and `declarations` (built fresh at each view, `choices`
   added to the core's `font_set` from `glyphs.CHOICES`); each plugin entry, now built by `_plugin_view`, gains `settings` and
   `own_page` (`self.page(name) != PANEL`). Every old key keeps its expression. Tests in `tests/test_host.py` (criteria 5, 6,
   12, 13's key sets) and `tests/test_host_settings.py` (7 to 11).
5. **`/send`** (`dd852731`). `do_POST` reads the body in `_message()` (refusing, without reading, a `Content-Length` that is
   missing or not plain ASCII digits) and then calls the host as a separate step. A `ValueError` from the host answers its
   text encoded with `backslashreplace`; anything unreadable answers `UNDERSTOOD`, "Not a message LeafPeek understands.".
   `PAGE`, `do_GET`, `listen`, `start` and `serve` are unchanged. Tests in `tests/test_web_page.py` (14 to 16, the extra
   length forms, and a reason holding a lone surrogate).
6. **Documents and records** (this round's commit). `docs/displays.md` ("The view and the messages" and "On a web page"),
   README's "Using LeafPeek from Python" (`engine.state.reading`), the release note
   `docs/release-notes/upcoming/2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the.md`, and the
   `apps/displays` capability record. The other documentation entries were checked as the plan's table says and do not
   fire; no example reads the engine's state beyond `snapshot()`.

## Test result

Run just now on the final tree: `.venv/bin/pytest`: **4283 passed, 112 skipped** in 13 minutes 27 seconds.
`.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0. `tcw validate`: 0 errors, 0 warnings,
0 unresolved.

## What the plan or spec got wrong

- **Two existing tests the spec's search missed** had to change. `tests/test_engine.py`,
  `test_nothing_is_kept_before_the_first_picture_or_by_default`, lists the engine state's public names; it now includes
  `reading`. `tests/test_host.py`'s fake engine state `_State` (used by the view's areas test) needed a `reading`
  attribute, since `view()` now reads it. Neither changes what the tests check.
- **The plan's `/send` cases "５" and " 5" cannot reach the server.** Python's HTTP server reads headers as Latin-1 and strips
  the space before a header value, so a full-width digit arrives as other letters and " 5" arrives as "5". The test uses
  "+5" and "5 " instead (both taken by `int()`, both now refused); the code's rule (ASCII digits only) is as planned.
- **The plan's deeply nested body does not raise `RecursionError` on Python 3.14**: `json.loads` reads 4,900 levels, and the
  host then refuses it with its own `ValueError`. The `RecursionError` catches stay, as the plan says, for other Pythons; no
  test reaches them.
- `tests/test_host_settings.py`'s helper `make` now makes its folder's parents, so one test can make two hosts side by side.

## Records changed

- `docs/capabilities/apps/displays/description.md` (changed, as `capabilities.yaml` declares). No taxonomy change.

## Rejections answered

None: this is the first round.

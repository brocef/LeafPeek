# Implement round 2: joined to today's main

2026-12-26. The branch `covered-bar-mac` was reviewed on 18 December and never merged. It is merged into `covered-bar-2`, made from main 014e94bc, in the
worktree `.claude/worktrees/covered-bar-2`. Merging that into main is left to whoever moves the item on. No rejection is answered.

## What the joining changed

- **The player reads a sentence and no notice.** Main says what does not read in one sentence for each panel (`leafpeek/reasons.yaml`). `StatusBar.locate`
  now names the part `bar` with the code `another_scale`, and the words stand there. The words' own reader can be named (`reader: level_badge`), since
  what `locate` says goes by the panel's first reader.
- **It goes with the first picture that does not show the fault.** The branch's notice stood until the bar was read again: also in the Cash Shop, before
  play, during a map change and over a covered bar.
- **The events `problem` and `problem_ended` stay** for plugins, and name the `panel`. The host leaves a problem that names a panel to its sentence. The
  branch gave the `problem` again after each `capture_resumed`, for the host's notice alone; that is gone.
- **A picture sent in parts** (new on main since then) may not look for the bar. The count took that for a readable bar and began anew. It now ignores it.
- **`leafpeek events` stopped with an error** at a `problem_ended`, on the branch too: its list of texts lacked it.
- **A plugin's `problem_ended` text** is cleaned of this computer's paths like that of a `problem`, so that the two stay equal.

## What the plan and the spec got wrong

- The spec's notice lasted too long (above); the spec has an amendment of today.
- The spec's list of what acts on events missed `leafpeek events`.

## Stored pictures

A script that only read them, not kept, went over the Mac's data folder: 91 recordings, 7,763 pictures in time order, and 714 single pictures.

| | Pictures |
|---|---|
| Bar drawn at another scale | 208, all in the three recordings made with UI Size Default (`m0-p2-dell-2`, `m0-p2-settings` and `m0-p2-sizes-2026-12-03`), score 0.973 to 0.990 |
| Of those, the sentence stands | 166; the other 42 are the first 5 seconds of a stretch |
| Any other picture | 0; highest score 0.397, and the bound is 0.79 |

Among the others are 167 pictures of the screens before play, the four map-change recordings and 3 pictures with a covered bar. **No stored picture on
the Mac is recognised as the Cash Shop**, so that screen is tested only with the made-up one of `tests/cash_shop_screen.py`.

## Tests

- **New,** in `tests/test_engine.py`: the sentence after 5 seconds, without a notice, and its end; none on a map change, a covered bar, the book at both sizes,
  or the Cash Shop, and gone with the first such picture; none without a picture, for every reason; other problems are still notices; pictures in
  parts; `leafpeek events`. `tests/test_now.py` has the words and `tests/test_reading_privacy.py` the new word.
- **Seen failing** with the behaviour taken away, one at a time: pictures in parts, the panel's name in the events, the 5 seconds, the line in `leafpeek events`.
- **Near tests, 20 files** (engine, status bar and its recordings, sentences, plugins, host, overlay's layout, Debugger, reader in the browser): 1,713 passed, 4
  skipped, 1 failed. It was the privacy test's list, which lacked the new word. After adding it, that file, `test_now`, `test_engine` and two more: 233 passed.
- `test_reader_in_browser.py` ran, but for one test that needs the built web library and one for Windows.
- **Not run:** the full suite, the timing tests, and anything on Windows.
- `leafpeek check-rules leafpeek/` exits 0; `tcw validate` finds nothing.

## Known limits

- The overlay's line lies over nothing and moves nothing. Where the cards leave no free place at the dock it is left out, and only the web page says it.
- A browser that sends halved pictures, after a change from Ideal to Default at the same window size (design 6.2, "Limit").
- The scale is measured on the Mac's pictures and on enlarged ones from Windows; `tasks/ui-size-default-windows.yaml` asks for real ones.

## Records

Design 6.2, 6.4, 7.5 and 9; docs/plugins.md ("Problems, and their end"; the status bar's part), docs/displays.md, docs/compatibility.md, README.md's events; the
release note; the capabilities `reading/status-bar`, `reading/display-mode` and `tools/read`.

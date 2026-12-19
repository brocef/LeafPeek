# Implement round 1

Way A, as agreed with the orchestrating session on 2026-12-18. Plan steps 1 to 6 are done.

## The code

**`leafpeek/builtin/status_bar.py`.**
- `locate`, where it answered `unsupported_display_mode`, now looks for the LV. badge at UI Size Default's scales
  (`default_scales`, `drawn_badge`, `other_scale`). It answers `another_scale` at `OTHER_SCALE` (0.79) or more, and
  `display_mode_unknown` otherwise. `covered` is as before.
- `DisplayModeCount` gives the public reasons and the notice's start and end.
- `advice` and `IDEAL_SUPPORTED` choose "Set" or "Try setting".

**`leafpeek/engine/loop.py`.**
- One count per `Engine`, applied right after `analyse`. The system is `FrameInput.pictures_from`, the computer the pictures
  come from, so a replayed recording advises for its own computer. That is no new name in `leafpeek/platform/`.
- A `problem` at the 20th picture, logged with the scales tried; `problem_ended` when the count clears. It also clears when
  the window is gone.

**`leafpeek/host/host.py`.**
- It subscribes to `problem_ended` and clears its notice when the text matches.
- Its event handling moved into `_noticed`, unchanged otherwise, so a test can give it the engine's real events.

**`leafpeek/tools/read.py`** keeps one count for each run, with Goal 5's two texts. **`leafpeek/tools/browser_check.py`** gives each
picture a new count.

### Spec D4, refined

On a wide screen many full-screen resolutions give one scale: at 3840 × 2160, 1024 × 768 in full screen gives the same 2.8125×
as the window itself. So "Set when any way is supported" would almost always say "Set" on a Mac. The advice now goes by the
game at the picture's own size, in a window or in full screen, the likely one: "Set" when Ideal is supported for it. When no
way has the picture's size, it says "Set" only when all the ways that give the scale are supported. Criterion 7 holds: Windows
full screen 2560 × 1440 says "Set", 1920 × 1080 says "Try setting".

## Decision for the owner: `problem_ended`

It is a new event that plugins can see (README's event list, design section 7's table, displays.md's `notices`). A plugin
that asks only for `problem` sees no difference.

If the owner refuses it, I would instead make the notice a value: an `unsupported_display_mode` state the host reads from the
engine's status each pass, showing the notice while it holds. That needs no new event, but adds a field to the host's view
that every display must learn.

## Tests

Each was seen failing before the code it tests: the engine and host tests without `loop.py` and `host.py`'s changes, and the
`leafpeek read` and browser-check tests without the tools' changes. The status bar tests failed on the missing names.

- `tests/test_status_bar.py`:
  - **the bound:** the badge at 1.4062× (1920 × 1080 window), 1.3177× filtered (1366 × 768 in full screen on 1800 × 1168) and
    1.9467× (800 × 600 likewise) is found at its scale; pictures whose bar at normal size is painted over, at 1366 × 768,
    1920 × 1080 and in Default, and a black picture, are not;
  - the count's rule;
  - the advice's cases;
  - `IDEAL_SUPPORTED` equals docs/compatibility.md's Ideal column, read from the page;
  - `leafpeek read`'s texts on a made recording of each kind.
- `tests/test_engine.py`:
  - covered and absent bars never give a problem;
  - the 20th picture gives one `problem` and the reason `unsupported_display_mode`; no `another_scale` reaches `GameState`;
  - the bar read again gives `problem_ended`, and so does the window gone;
  - the host's notice shows the text and goes;
  - a newer problem is not ended by another's end.
- `tests/test_browser_check.py`: one picture at another scale says `display_mode_unknown`.
- Updated to the new reasons: `tests/test_status_bar_recordings.py` (the owner's recordings; skipped here) and
  `tests/test_state.py`'s frame without a bar.

## Measurements

**The bound.** The spec's "The measurements": the badge at its right scale on the Mac's 208 real Default pictures scores
0.973 to 0.990. Nothing else on either computer scores above 0.611. `OTHER_SCALE` is 0.79. The measuring script is not kept.

**Cost** (criterion 10). `analyse` with every built-in extension, on 6 pictures of 2560 × 1440 with nothing found (5 recorded
frames with the bar painted over, and a black one), 50 runs each. The "before" figure is the same code with the new check
returning nothing.
- First run: 18.75 ms before, 19.68 ms after, **+0.93 ms**.
- Second run: 18.87 ms before, 19.76 ms after, **+0.89 ms**.
The check is under 5 ms, including the four halved starts the browser search tries at that height.

## Records

- `docs/design.md`: 6.2's "As built", and section 7's event table.
- `README.md`: the event list.
- `docs/displays.md`: `notices`.
- `docs/compatibility.md`: the Default notes, and a paragraph on telling the two apart.
- The release note.
- Capability records:
  - `reading/status-bar`: the three reasons;
  - `reading/display-mode`: the notice. Its status goes from Missing to Partial, since Ideal and Default at 768 tall or less
    are read; gaps added;
  - `tools/read`: the texts.
- The doctor's part is filed as 2026-12-18-the-doctor-reports-the-display-mode.

## Not done here

- The collection task `tasks/ui-size-default-windows.yaml` will confirm the bound on Windows when its result arrives.
- `tcw validate` reports one error that is on main, in the overlay dimmed-card item, not this one.

## The orchestrator's review (2026-12-18), and what changed

1. **The notice was lost after a pause** with `timed_out`, `failed` or `permission_missing`. Those keep the count, and the host
   clears its notice at `capture_resumed`. Fixed by giving the `problem` again after a `capture_resumed` while the notice still
   holds; the count is not cleared at a brief failure, as the orchestrator advised. Tested for every `CaptureReason` through the
   engine and the host. The spec has an amendment to Goal 4.
2. **The two lists of the game's sizes.** `leafpeek/platform/mac/windows.py` imports on Windows, so a test now compares it with
   `status_bar.GAME_SIZES`.
3. **Design section 9** no longer says the doctor reports `unsupported_display_mode`.

## Independent review (2026-12-18)

A read-only reviewer that did not write the change went over 18a06578. I checked each finding myself.

1. **Accepted: the notice was lost if handling the 20th picture raised.** The count had changed before `_learn`, `_name`,
   `observe` and the helpers ran, so the `problem` was never passed on and never given again. Reproduced. Now `_display_mode`
   compares the count's notice with `_told`, the one last passed on, which is set only after `publish`. An engine error also
   resets it, since the error's problem then takes the host's notice. Both the notice and its end are given at the next picture.
2. **Accepted: a wrong "Set" on Windows in a window of 2560 × 1440.** The full screen of that size is supported, but a window
   is untested, and the picture cannot tell them apart.
3. **Accepted: a wrong "Set" on a Mac in full screen at 1920 × 1080 or 1920 × 1200.** The fix for 2 and 3: "Set" needs every
   way of the picture's own size to be supported (`all`, not `any`). It is now said only where nothing untested could give the
   picture. Spec criterion 7 changes with it (amendment).
4. **Rejected: each brief time-out gives the `problem` again**, and the host logs "the overlay shows" again. Each time-out
   gives `capture_paused` and `capture_resumed`, and the host really does take the notice off and put it back, so the log line
   is true. A plugin subscribed to `problem` sees a repeat after each gap, as it sees `capture_resumed`. Changing when the host
   clears its notice would change every problem's behaviour, which is outside this item. If time-outs turn out to be frequent in
   play, the log line can say less.
5. **Accepted: `leafpeek read` kept its count when the window went.** It now clears it at the same reasons as the engine
   (`GONE`).

Each fix's test was seen failing without it: the failed picture, the advice's cases, and `leafpeek read`'s count.

The reviewer found nothing in the count's other rules, the order of events in one picture, a newer problem surviving another's
end, the badge places of merged ways, or browser pictures (their system is unknown, so "Try setting").

It also noted something outside this change: a full screen at 1280 × 720 on a 2560 × 1440 screen is a Default scale of exactly
2, which the 2× reading takes as Ideal and partly reads. That is the scale-2 case design 6.2 leaves open (Default at a whole
step), not this item's.

## One text (2026-12-18, the orchestrator's decision)

D4 and criterion 7 are replaced (spec, "Added (2026-12-18, one text)"). The notice is always "LeafPeek cannot read the game at
this UI Size. Try setting UI Size to Ideal in the game's options." `leafpeek read`'s line says "try setting" too.

Removed:
- `IDEAL_SUPPORTED`, `advice`, `WINDOW` and `FULL_SCREEN`;
- `DefaultScale.ways`;
- the system passed to `DisplayModeCount`, and the engine's line that set it from `pictures_from`;
- the tests of the advice and of the table against docs/compatibility.md.

`GAME_SIZES` and its test against the platform layer's list stay. Updated with it: design 6.2, docs/compatibility.md, the
release note, `reading/display-mode`'s record, and the QA plan (posted again).

**Decisions for the owner:**
1. The text above.
2. `problem_ended` (above).


## Checks

On 848dfe10, the review's fixes with origin/main (5694f3e4, the descriptions fix) merged in:
- the full Windows suite: 5105 passed, 320 skipped;
- `leafpeek check-rules leafpeek/` exits 0;
- `tcw validate` reports only the other item's error named above.

An earlier run on 70b4e6f6, before the reviews, gave 5089 passed and 321 skipped.

After the one-text change: the touched test files (test_status_bar, test_engine, test_browser_check, test_host, test_state,
test_status_bar_recordings) gave 433 passed and 16 skipped; check-rules exits 0; tcw validate reports only the other item's
error. The engine lost only the line that set the count's system, so the full suite was not run again, as the orchestrator
said.

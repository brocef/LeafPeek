# Spec: tell a covered status bar from an unsupported display setting

The decisions below were agreed with the orchestrating session on 2026-12-18: way A of three, the reasons' names, the texts and
the `problem` event. They follow design section 6.2 as written.

## Capability changes

- `reading/status-bar` (changed). A status bar that is not found gives one of three reasons:
  - `covered`: part of the bar is found;
  - `display_mode_unknown`: nothing is found, or the bar is drawn at a scale LeafPeek does not read but not yet for 20 pictures;
  - `unsupported_display_mode`: it has been drawn at such a scale for 20 pictures.
  Today `unsupported_display_mode` is given after one picture with nothing found.
- `reading/display-mode` (changed). When the game draws its interface at a size LeafPeek cannot read, the player is told once,
  on the overlay and in the log, to set UI Size to Ideal. The notice goes away when the bar is read again.
- `tools/read` (changed). `leafpeek read` says which of the two it is.

## Problem

`StatusBar.locate` (`leafpeek/builtin/status_bar.py:78-86`) answers `unsupported_display_mode` from one picture. It does so when
neither the LV. badge at its normal place (line 80) nor one of the HP, MP and EXP labels (line 83) is found, and no badge sits
above a black bar (line 86).

That happens in three different situations:
- something covers the whole bar;
- the game shows no bar: login, loading, the character selection;
- the interface is drawn at a scale LeafPeek does not read (UI Size Default above 768 tall, and full-screen stretches).

Only the last is an unsupported setting. Design 6.2 (`docs/design.md:638-640` and `656-659`) wants the setting called
unsupported only after 20 passes in which an anchor is visible at some scale, and a `problem` event then. Neither is built:
- LeafPeek has no way to see the bar at another scale;
- `analyse` holds no state between pictures (`leafpeek/engine/analysis.py:153`);
- nothing emits that `problem` event.

### What acts on the reason today

1. **The status bar's values.** `StatusBar.locate` returns the reason for the panel, so every value the panel gives is None with
   it: level, job, name, HP, MP, EXP and their maxima.
2. **`leafpeek read`.** `describe` (`leafpeek/tools/read.py:21-25`) prints "no status bar found at its normal size: this window
   size or UI Size setting is not supported yet, or it is covered" when every reading has that reason.
3. **`leafpeek browser-check`.** It prints "not read: unsupported_display_mode" for each value
   (`leafpeek/tools/browser_check.py:49`).
4. **Plugins and pages.** The readings file and the host's messages carry the reason (`leafpeek/host/readings_file.py:36`,
   `leafpeek/host/host.py:231`). The web pages show the values as unknown; none names this reason.
5. **The Progression Tracker.** Any reason means "not read" (`leafpeek/plugins/progression_tracker/main.py:311,317`), the same as
   covered.
6. **Development-mode diagnostics.** `Failures` (`leafpeek/host/diagnostics.py:62`) counts "status_bar not found" whatever the
   reason, and saves a debug picture after `FAILING` seconds.
7. **The debugger.** It draws no status bar area, since the panel is not found.
8. **The doctor.** It says nothing about the display mode today (no mention in `leafpeek/tools/doctor.py`), although design
   section 6.2 says it should. This is left out (Non-goals).

### The notice on the overlay

The host shows the newest `problem` event's text as a notice (`leafpeek/host/host.py:348-350`, `223`). Any other event it
subscribes to clears the notice: `capture_resumed` (it subscribes to `problem`, `capture_resumed`, `game_window_found` and
`game_window_lost` at `host.py:109`, and the last two are handled before the clearing line). So no event can end a problem
of this kind when the bar is read again.

## Goals

1. **Covered or absent is not unsupported.** A picture in which nothing of the bar is found, at any scale, gives
   `display_mode_unknown` and never counts towards unsupported.
2. **Another scale is told apart.** When the normal search, "covered" and the black-bar search all find nothing, LeafPeek looks for
   the LV. badge enlarged to each scale UI Size Default can give at that picture's size:
   - windowed: the picture's height ÷ 768;
   - in full screen: each resolution the game offers, stretched to the picture by the smaller ratio and centred, times its own
     scale;
   - each smoothed, plain and with the filter drawn as design 6.2 says.
   It never reads a value there.
3. **Unsupported after 20 in a row.** A badge found at another scale counts one; a badge at its normal size (or doubled, or above
   a black bar) clears the count; a picture with nothing found neither adds nor clears. At 20 the reason becomes
   `unsupported_display_mode`, and it stays so until the count is cleared.
4. **One notice.** When the count reaches 20, the engine emits one `problem` event with the text "LeafPeek cannot read the game
   at this UI Size. Set UI Size to Ideal in the game's options." (D4 gives when it says "Try setting" instead). The log gets the
   same line and the scales that were tried. When the bar is read again, the engine emits `problem_ended` with the same text,
   and the host's notice goes away.
5. **`leafpeek read`'s texts:**
   - all readings `display_mode_unknown`: "no status bar found: it may be covered, or the game is not showing it";
   - all `unsupported_display_mode`: "the status bar is drawn at a size LeafPeek cannot read: set UI Size to Ideal in the game's
     options";
   - `covered`: as today (each value unknown).

## Non-goals

- **Reading anything at another scale.** UI Size Default above 768 tall stays unsupported; only being told so is new.
- **The doctor.** It does not report the display mode today; adding that is a separate change.
- **Detecting the filter.** It changes nothing at 1×, and at another scale the setting is unsupported with or without it. So the
  filter is never the reason, and the text does not mention it (design 6.2's suggestion to turn it off applies to a filtered scale
  that drawing does not match; with no reading at other scales, that case does not arise).
- **Other panels.** Panels that need the status bar's place keep doing what they do when it is not found.
- **The faster search of large frames** (the other half of the original item) is done in its own item.

## Design

**D1. The check at other scales**, in `leafpeek/builtin/status_bar.py`.
- It runs only where `locate` would answer `unsupported_display_mode` today.
- It matches the badge drawn at each candidate scale (Goal 2) within a few pixels of its place, by normalised correlation as the
  other searches do.
- A best score at or above `OTHER_SCALE` gives the reason `another_scale` for that picture. This reason is internal: D2 turns it
  into one of the two public reasons before any reading leaves the caller.
- `OTHER_SCALE` is 0.79, midway between the lowest score at the right scale on real Default pictures (0.973) and the best
  wrong score on everything else (0.611); see "The measurements" below.

**D2. The count (`DisplayModeCount`, in the same file).**
- `seen(readings)` replaces `another_scale` with `display_mode_unknown` or `unsupported_display_mode` by Goal 3's rule.
- It also says when the count has just reached 20 (with the scales tried) and when it has just been cleared after that.
- Where it lives, for each user of `analyse`:
  - **The engine** (`leafpeek run`, its overlay and plugins, and replays, which go through the same engine): one count per
    `Engine`, applied in `process` right after `analyse` (`leafpeek/engine/loop.py:191`), so that learning, naming, samples and
    `GameState` see only the public reasons. It is cleared when the picture's size changes (design 6.2: a size change makes the
    mode unknown at once) and when the window is gone.
  - **`leafpeek read`**: one count for each run, in `_show` (`leafpeek/tools/read.py:48`), before `describe`.
  - **`leafpeek browser-check`**: each picture is checked on its own, so a new count for each. It then says
    `display_mode_unknown`, never unsupported, from one picture.
  - **`description-font` and `minimap-font`**: they do not analyse the status bar (`leafpeek/tools/description_font.py:52`,
    `leafpeek/tools/minimap_font.py:44`), so nothing changes there.
- `analyse` itself stays stateless. It can return `another_scale`, and a test checks that each caller above applies a count.

**D3. The events.**
- When D2 reaches 20, the engine adds one `problem` event (`GameState.report`, `leafpeek/engine/state.py:194`) and logs the text
  with the scales that were tried.
- When the count is cleared after that, it adds `problem_ended` with the same text. This is a new framework event, added to
  design section 7's table.
- The host subscribes to `problem_ended` and clears its notice when the texts match. No other part of the host changes.

**D4. "Set" or "Try setting".**
- docs/compatibility.md lists UI Size Ideal as Supported:
  - on a Mac: in a window of 1024 × 768, 1280 × 720, 1366 × 768, 1920 × 1080, 1920 × 1200 or 2560 × 1440, and in full screen
    at 1024 × 768, 1280 × 720 or 1366 × 768;
  - on Windows: in full screen at 2560 × 1440.
- Elsewhere it is Untested. The text says "Set UI Size to Ideal" when the picture's size is one of those for the system LeafPeek
  runs on, and "Try setting UI Size to Ideal" otherwise.
- The sizes go in one small table in `status_bar.py`, which names docs/compatibility.md as its source. The system is asked
  through the platform layer, never `sys.platform` in the reader.

**D5. The texts of `leafpeek read`** are Goal 5's. With a mix of reasons (some values covered), the line shows each value as
"unknown", as today.

## Acceptance criteria

1. **Covered and absent.** A made 1× frame whose bar is covered by a plain block, and a black frame: every status bar value gives
   `display_mode_unknown`, for 25 pictures in a row, through the engine.
2. **Covered with a label.** A frame where one of HP, MP and EXP labels shows but not the badge still gives `covered`.
3. **Another scale.** A made frame with the interface drawn smoothly at 1920 × 1080 (1.40625×):
   - through the engine, pictures 1 to 19 give `display_mode_unknown` and picture 20 gives `unsupported_display_mode`;
   - exactly one `problem` event, with the text of Goal 4;
   - a picture with nothing found between them neither resets nor adds;
   - a 1× frame after them clears the count and gives exactly one `problem_ended` with the same text.
4. **The host's notice.** After 3, the notice shows the text and is gone after the `problem_ended`.
5. **`leafpeek read`** on a made recording of 25 such pictures prints the unknown line, then the unsupported line (Goal 5); on
   covered frames it prints the unknown line only.
6. **browser-check** on one such picture says `display_mode_unknown`.
7. **"Set" and "Try setting".** On Windows at 2560 × 1440 full screen, the text says "Set"; at 1920 × 1080 it says "Try setting".
8. **No public `another_scale`.** No reading that leaves `Engine.process`, `leafpeek read` or browser-check has the reason
   `another_scale`; a test runs each.
9. **Separation, measured.** The badge's score at its right scale on real Default pictures (the Mac's `sizes-lg-2026-12-03`,
   and Windows' collection task when it arrives) is above `OTHER_SCALE`. The best score on every other kept picture is below it:
   bar read, bar covered, nothing found, bar painted over, browser pictures. Both figures and the picture counts are recorded in
   the implement round.
10. **Cost.** On a 2560 × 1440 picture with nothing found, `analyse` takes at most 5 ms more than before (median of 50 runs,
    measured before and after).
11. **Records.** design 6.2 and section 7's event table name `display_mode_unknown`, `problem_ended`, the count and the
    texts. docs/compatibility.md says Default above 768 tall "is reported as unsupported after 20 pictures, and the overlay says
    to set UI Size to Ideal", replacing "is reported as unsupported". A release note is in
    `docs/release-notes/upcoming/<item-folder>.md`.
12. The full Windows suite, `leafpeek check-rules leafpeek/` and `tcw validate` pass.

## The measurements

**Method** (a script, not kept, run on both computers on 2026-12-18).
- Each PNG picture of the data folders was sorted as today's code sorts it: bar read, covered, or nothing found.
- The LV. badge was enlarged with smoothing, plain and with the filter drawn as design 6.2 says, to every scale UI Size Default
  can give at the picture's size: windowed at height ÷ 768, and each game resolution stretched to the picture and centred.
- At each scale it was matched within a few pixels of the place the interface would put it, and the best score kept.
- Also scored:
  - a copy of each bar-read picture with its bottom rows replaced by the rows above, so the bar is gone and the world remains;
  - on Windows, 1× pictures enlarged smoothly to 1080 and 1200 tall, as a stand-in.

**The right scale, real Default pictures on the Mac** (208, all "nothing found" today):
- `m0-p2-dell-2-2026-12-03`, 1920 × 1080, 60 pictures: 0.989 to 0.990, at 1.4062× smoothed;
- `m0-p2-settings-2026-12-03`, 1800 × 1168, 58: 0.982, at 1.3177× filtered;
- `m0-p2-sizes-2026-12-03`, 1800 × 1168, 90: 0.973 to 0.990, best at 1.9467× smoothed.

The Windows stand-ins: 0.957 to 0.976 (209 pictures).

**Wrong, the best of each kind:**
- Mac, 6,488 pictures with the bar read and 540 with nothing found:
  - bar read, scored at other scales: 0.609 (1366 × 768, at 1.28×);
  - bar painted over: 0.609;
  - nothing found, the other 332 pictures: 0.397.
- Windows, 1,661 game pictures:
  - bar painted over: 0.611; bar read: 0.568; nothing found (67): 0.126.
- Windows, 720 browser pictures, read as a browser's: at most 0.430.

No picture of any kind scored between 0.611 and 0.957. `m0-p2-dell-2026-12-03` has 87 pictures scoring 0 with a bar visible, since
an early capture drew the game into a quarter of the picture. `display_mode_unknown` is right there.

**Cost:** 0.60 ms a picture (median), 1.11 ms at most, at 2560 × 1440, only on pictures with nothing found.

A test holds the bound: the badge drawn at 1.4062×, 1.3177× filtered and 1.9467× is found, and a picture whose bar at normal
size is painted over is not. The collection task `tasks/ui-size-default-windows.yaml` confirms the bound on Windows later; the
item does not wait for it.

## Risks

- **A wrong match at another scale.** A smoothed badge found at a looser bound could match something else: a covered bar's
  remains, the world, a window. The measurements above put 0.36 between the two (0.611 and 0.973), with the bound in the
  middle.
- **A wrong notice.** A wrong match on 20 pictures in a row, with no normal-size badge between them, would tell a player with a
  supported setting to change it. The count's rule makes one stray match harmless, and the bound is set with a margin.
- **Cost.** Measured at 0.60 ms a picture (median), 1.11 ms at most, at 2560 × 1440, only on pictures where nothing is found.
- **A plugin that waits for `unsupported_display_mode`.** None does in the repository (all uses are listed above). An outside
  plugin would now see `display_mode_unknown` for a covered bar; the release note says so.

## Added (2026-12-18, review of round 1)

Goal 4's "one `problem` event" holds while pictures keep arriving. After a moment without a picture for a reason that does not
clear the count (`permission_missing`, `timed_out`, `failed`), the next picture gives `capture_resumed`, at which a display
clears its notice; the engine then gives the same `problem` again after it, while the notice still holds. For the reasons
that clear the count (`window_gone`, `minimized`, `off_screen`, `stream_lost`), the notice ends with `problem_ended` and is
given anew after 20 pictures. A test covers each reason, through the engine and the host.

## Added (2026-12-18, the independent review)

- **Criterion 7 changes.** A window and a full screen of the picture's own size give the same picture, so "Set" needs Ideal
  supported for both. Windows at 2560 × 1440 now says "Try setting" (a window of that size is untested there), and so does a
  Mac at 1920 × 1080 (full screen at that resolution is untested). "Set" is said only where every way that could give the
  picture is supported, so it is never said where docs/compatibility.md does not mark Ideal supported.
- **The notice survives a failed picture.** The engine gives the `problem` and its `problem_ended` from what the count holds
  against what it last passed on, so when handling a picture raises after the count, they are given at the next picture.
- **`leafpeek read` starts counting again when the window goes**, as the engine does.

## Added (2026-12-18, one text)

At the orchestrating session's decision, D4 and criterion 7 (and the earlier amendment to it) are replaced. The notice is always
"LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options.", and `leafpeek read` says
"the status bar is drawn at a size LeafPeek cannot read: try setting UI Size to Ideal in the game's options". Since the review's
correction, "Set" was almost never said, and for the player both mean the same step; one text is never wrong. The table of
sizes where Ideal is supported, its comparison with docs/compatibility.md, the ways of showing the game and the system passed to
the count are gone. `GAME_SIZES` and its comparison with the platform layer's list stay. The owner approves the text at qa.

## Added (2026-12-26, joined to today's main)

Since 2026-12-24 LeafPeek says what does not read in one sentence for each panel (design 6.4, `leafpeek/reasons.yaml`), and since 2026-12-25 it
knows the screens before play. This replaces Goal 4's notice, criteria 3 and 4 where they speak of it, and the first review amendment:

- **The player reads the status bar's sentence, and no notice.** On the web page: "LeafPeek cannot read the game at this UI Size. Try setting UI Size to
  Ideal in the game's options." On the overlay, which has room for 48 letters: "This UI Size does not read: try Ideal".
- **It stands only while the picture shows it.** It comes after 5 seconds of pictures with a bar at another scale, and goes with the first picture that
  shows anything else or could not be taken. The old notice stood until the bar was read again, so also in the Cash Shop, on the login screens, during
  a map change and over a covered bar.
- **The events stay, for plugins and other programs.** `problem` at the 20th picture and `problem_ended`, once each, also after a moment without a
  picture. Both name the panel in `panel`, by which the host leaves them to the sentence.
- **A picture sent in parts** in which the bar was not looked for neither adds to the count nor clears it.

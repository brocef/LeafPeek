# Plan: tell a covered status bar from an unsupported display setting

Each step is seen failing first, and the tests pass after it. Python commands run with the main tree's `.venv` and
`PYTHONPATH=<worktree>`.

## 0. The bound (before any code)

- Collect the Mac's output of `tools/measure_status_bar_scales.py` on `sizes-lg-2026-12-03` (and other recordings it has), and
  the Windows task `ui-size-default-windows` if it has arrived.
- Set `OTHER_SCALE` midway between:
  - the lowest right-scale score on real Default pictures;
  - the highest wrong score on everything else.
- If the gap is under 0.15, stop and tell the orchestrator (way B; the spec returns to spec).
- **Done when:** both figures and `OTHER_SCALE` are written in `implement/round-1.md`'s first section.

## 1. The check at other scales

- **Files:** `leafpeek/builtin/status_bar.py` (`OTHER_SCALE`, `GAME_SIZES`, `default_scales(width, height)`,
  `drawn_badge(scale, filtered)` cached, `find_at_other_scale(pixels)`; `locate` gives `another_scale` where it gave
  `unsupported_display_mode`, otherwise `display_mode_unknown`); `tests/test_status_bar.py`.
- The game sizes are copied from the measuring script (the same reference list as `leafpeek/platform/mac/windows.py:35`, which a
  reader must not import).
- `tools/measure_status_bar_scales.py` then imports `default_scales` and `drawn_badge` from the reader instead of its copies.
- **Tests:**
  - a made 1× frame drawn smoothly to 1920 × 1080 gives `another_scale` from `locate`;
  - a black frame and a frame with the bar painted over give `display_mode_unknown`;
  - a frame with one label shows `covered`;
  - the existing frames read as before.
- **Done when:** these pass, and the files that use `unsupported_display_mode` from one picture (tests included) are updated to
  the new reasons.

## 2. The count

- **Files:** `leafpeek/builtin/status_bar.py` (`DisplayModeCount` with `seen(readings, size) -> Counted`, where `Counted` holds the
  readings with public reasons, `became_unsupported: bool`, `ended: bool` and `scales: list[float]`; `clear()`);
  `tests/test_status_bar.py`.
- The rule is Goal 3. A change of the picture's size clears the count.
- **Tests:** 19 then 20 pictures at another scale; nothing found between them; a 1× picture clearing it; a size change clearing
  it; `ended` only after `became_unsupported`.
- **Done when:** these pass.

## 3. The texts and their table

- **Files:** `leafpeek/builtin/status_bar.py`:
  - `IDEAL_SUPPORTED` (system → sizes, windowed or full screen), naming docs/compatibility.md;
  - `advice(system, size, windowed) -> str`.
  `leafpeek/platform/` already says which system it is. The engine passes that answer in; the reader does not ask `sys.platform`.
  If no existing name gives it, stop and ask the orchestrator before touching `leafpeek/platform/`.
- **Tests:** "Set" for Windows full screen 2560 × 1440 and Mac windowed 1920 × 1080; "Try setting" for Windows windowed
  1920 × 1080 (criterion 7).

## 4. The engine and the host

- **Files:**
  - `leafpeek/engine/loop.py`: a count per `Engine`, applied after `analyse` in `process`. A `problem` event with the advice
    when it becomes unsupported; `problem_ended` with the same text when it ends. Log lines with the scales. Cleared when the
    window is gone.
  - `leafpeek/engine/state.py`: a `make` of `problem_ended`.
  - `leafpeek/host/host.py`: subscribe to `problem_ended`, and clear the notice when the text matches.
  - `tests/test_engine*.py` (the file that tests `process` with made frames), `tests/test_host*.py`.
- **Tests:** criteria 1, 2, 3 and 4 through the engine, and the host's notice shown then gone; no `another_scale` leaves
  `process` (criterion 8).

## 5. `leafpeek read` and browser-check

- **Files:** `leafpeek/tools/read.py` (a count per run in `_show`; `describe` gives the two texts of Goal 5);
  `leafpeek/tools/browser_check.py` (a new count per picture); `tests/test_read*.py`, `tests/test_browser_check*.py`.
- **Tests:** criteria 5 and 6, and no `another_scale` (criterion 8).

## 6. Cost

- Measure `analyse` on a 2560 × 1440 picture with nothing found: median of 50 runs, before (origin/main) and after.
- **Done when:** the difference is recorded in the implement round, and it is at most 5 ms, or the orchestrator has been told.

## Documentation Sync (one block, after step 6)

- **[Design-Decision] `docs/design.md`:**
  - 6.2: the check at other scales, the count, the two reasons, and the `problem`/`problem_ended` pair;
  - the `problem` paragraph says the advice, not the filter;
  - section 7's framework event table gains `problem_ended`.
- **[Public-Engine-API] `README.md`:** the event list (line 386) gains `problem_ended`.
- **[Public-Display-API] `docs/displays.md`:** `notices` (line 77) says the core's problem goes away at its `problem_ended`.
- **[Public-CLI-API] `README.md`:** `leafpeek read`'s line is unchanged in what the command does; not fired.
- **[Compatibility] `docs/compatibility.md`:** Default above 768 tall is reported as unsupported after 20 pictures, and the
  overlay says to set or try UI Size Ideal (each row that says "reported as unsupported").
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting.md`:
  - for players: a covered bar is no longer called unsupported, and the new notice;
  - for plugin authors: `display_mode_unknown` and `problem_ended`.
- **Capability records** (after the item enters implement): `reading/status-bar`, `reading/display-mode`, `tools/read`.
- **Not fired:** plugins.md (no change to how plugins are written), recordings.md, game-data.md, items.md, CONTRIBUTING.md,
  AGENTS.md, examples/.

## Verification beyond the tests

- Criterion 9 (step 0): real Default pictures from the Mac, and Windows' when the task's result arrives.
- QA by the owner, as the QA plan says: the notice in play at UI Size Default, and none with the bar covered.

# Plan: the Development panel wraps long text, and a card scrolls when its lines do not fit

Work item: `leafpeek.work/2026-12-16-development-plugin-panel-wrap-long-text-instead-of-cutting-it-with-an-ellipsis-and-scroll-the-panel-when-it`.
Written 2026-12-16 at the plan stage, from `spec/spec.md` (Decisions 1 to 7, criteria 1 to 26). The owner asked for
autonomous work, so the open points below are settled here, each with its reason.

## Overview

Ten steps. The tests pass after each one.

1. The `wrap` field of the `row` part (kit and host checks).
2. The layout draws a `wrap` row on as many lines as it needs.
3. The web page breaks a `wrap` row at the page's width.
4. The Development panel: rows with `wrap` and tones, buttons under the heading.
5. The `ScrollArea` shape, which every canvas accepts and so far ignores.
6. The layout draws a scrolling card.
7. The screen keeps each card's scroll position and adds up wheel steps.
8. Windows: the controls window takes the mouse and the wheel in a scroll area.
9. The Mac: a window per scroll area that takes the mouse and the wheel.
10. Checks, the speed measure, and the documentation block.

Steps 1 to 4 are the wrapping half. After step 4 the owner's main complaint is fixed on both systems, with nothing
scrolling yet. Steps 5 to 9 are the scrolling half. The two platform steps (8 and 9) are the riskiest and come last, once
the shape, the layout and the screen they rely on exist and are tested.

## Decisions settled in this plan

**P1. The host's lenient reader gives `wrap` only when it is true.**
`_read_row` (`leafpeek/host/ui_parts.py:700`) adds `"wrap": True` to a row only when the part's `wrap` is exactly `true`,
and leaves it out otherwise.
- Why: every existing row case in `tests/ui_parts/display.json` stays as it is, and so does any display reader written to
  those cases. `mono` is always given because it existed from the start; `wrap` is new, and leaving it out is what a reader
  that does not know it would do anyway.

**P2. A wrapped row's later lines, and a row that fits, follow fixed rules.**
- A `wrap` row whose pieces fit on one line at the card's widest inner width (`Cards.inner`) is built by the same `_line`
  call as today, so its shapes are identical (criterion 4).
- A row that does not fit gives one `CardLine` per line. The first keeps `starts=True` (the usual gap between parts); later
  ones have `starts=False`, so no gap opens inside one row (spec Decision 2).
- Every line of a row that wraps reports `width = Cards.inner`, so `make_card` makes the card as wide as a card may be
  (spec Decision 2, "A card holding a row that wraps is as wide as a card may be").

**P3. Breaking text: one piece per text fragment, measured exactly.**
- The breaker works on the row's pieces in order. A text piece is split at spaces (runs of spaces count as one break, as
  `str.split()` does). Words on one line are joined with one space into one `Piece`, so the width check measures the very
  string that is drawn.
- Widths use the same rule as `_pieces_width`: each piece's own width, plus `column_gap / 2` between two pieces on a line.
- A word wider than a whole line is cut between letters at the last letter that fits (a binary search on `width`, as `cut`
  does, without the "…"). The rest of the word starts the next line, and is cut again if it is still too wide. (Settled at
  implement: such a word starts in the room left on the current line, after a space, when at least one letter fits there,
  so a mark is never left alone on a line before it.)
- A button is never split. A button that does not fit after what is already on its line starts the next line. A button
  wider than a whole line on its own is put on a line of its own and drawn as today (its text cut by `_draw_pieces`); this
  is the one case where a `wrap` row still shows "…", and only for a button no real panel has.
- The tone's mark piece, when there is one, stays first on the first line.

**P4. The scroll position counts card lines, and the window is filled by height.**
- The position is an index into the card's `CardLine` list (`Card.lines`), not into the cap's units. "Lines a–b of n"
  counts the same lines: `a` is the position plus 1, `b` the last line shown, `n` is `len(card.lines)`.
- Why: a line is what the player sees move by one with Up and Down. For the Development card, and for every row, one line
  is one unit, so the two counts agree there. A notice part (up to 3 units in one `CardLine`) moves as one line.
- The room for the window is the height of the body that today's `card_shapes` draws for the cap the placement gives: the
  sum of the first-`cap` lines' heights and gaps (`shown_lines(card, cap)`), exactly as `card_height` adds them. From the
  position, whole lines are taken while their heights (with the usual gap before a line that `starts`, never before the
  first line of the window) fit in that room. At least one line is always taken.
- The card's rectangle, and so its height, is the placement's, unchanged (criterion 8: the open height of today).
- The last position (`most`) is the smallest index from which the window reaches the card's last line. It is found by
  walking back from the last line while the lines fit in the room.
- A card scrolls when "N more" is open (`Placed.opened`) and `most > 0`. A card with "N more" open and `most == 0` is drawn
  exactly as today, "Fewer ▴" alone (criterion 9).

**P5. The foot line of a scrolling card.**
- Left to right: "Fewer ▴" where it is today; then the place text in the caption step, Lichen; then "Up" and "Down".
- "Up" and "Down" are drawn at the right end of the foot line (right-aligned to the card's inner edge), in the same style as
  "N more" (`leaf_button`, caption font, Lantern). Their places depend only on the card's rectangle, so neither moves under
  the mouse as the place text changes.
- The place text takes the room between "Fewer ▴" and "Up", and is cut with `cut` when the card is too narrow for all of it.
  (Corrected at implement: at a card's least width that room holds about two letters, so a place cut down to "…" alone is left
  out rather than drawn.)
  Why: a card is at least 180 text-size-scaled pixels wide, too narrow for all four at the largest counts; the place text is
  the one item that is a label and not a button, and the layout's rule already cuts labels.
- The text uses an en dash: `Lines 5–18 of 40`.

**P6. The scroll hand-over between layout and screen: a `Scroll` value.**
- A new frozen dataclass in `leafpeek/host/overlay_layout.py`:
  - `at: int`: the position the screen has kept;
  - `by: Callable[[int, int], object]`: `by(lines, most)` moves the position by that many lines, never below 0 or past `most`;
  - `wheel: Callable[[float, int], object]`: `wheel(steps, most)` hands on a wheel turn (positive steps show later lines).
- `card_shapes` gains one keyword argument, `scroll: Scroll | None = None`. With `None` nothing scrolls, so every existing
  caller and test is unchanged. It clamps `at` to `0..most` for drawing.
- Up calls `by(-1, most)`, Down calls `by(1, most)`, and the `ScrollArea`'s wheel calls `wheel(steps, most)`. Each passes
  the `most` of the drawing it came from.
- Why moves by a difference and not a new position: on the Mac several wheel events can arrive between two drawings. A move
  by a difference from the position the screen holds now adds them up; a new position computed at drawing time would repeat
  the same target.

**P7. The screen keeps the position, clamped, and adds up wheel steps.**
- `Screen._scroll: dict[str, int]` and `Screen._wheel_rest: dict[str, float]`, per card, kept while LeafPeek runs, never
  saved (like `_more`).
- `by(name, lines, most)`: the position held now is first taken as `min(held, most)`, so a position past the end after the
  card lost lines is treated as the last one (criterion 11). Then it moves by `lines`, kept within `0..most`.
- `wheel(name, steps, most)`: adds `steps` to the rest kept for the card; the whole part (rounded toward zero) moves the
  position through `by`, and the fraction stays for the next turn (criterion 12: two half steps make one line).
- Closing "N more" (`_more_or_fewer` when the name leaves `_more`) drops both the position and the rest (criterion 10).

**P8. The wheel's direction and units on each system.**
- Positive steps show later lines (the wheel turned toward the player, or two fingers moved up the trackpad with macOS's
  usual natural scrolling).
- Mac: `steps = -event.deltaY()`. AppKit gives `deltaY` in lines, fractional for a trackpad, and already follows the player's
  scrolling direction setting, so the card turns the way other Mac programs do.
- Windows: `steps = -delta / 120`, where `delta` is the signed high word of the message's `wParam` (`WHEEL_DELTA` is 120).
- Checked at qa, scenario 2: the card moves the way the wheel moves other windows.

**P9. Windows wheel messages are handled before `action`, from screen to window coordinates.**
- `WM_MOUSEWHEEL` carries the pointer in screen pixels, not window pixels. The controls window lies exactly on the game's
  drawing area (`self._area` in `leafpeek/platform/win/overlay.py:462`), so the window point is the screen point less
  `self._area`'s corner. No Windows call is added for this.
- `WM_MOUSEWHEEL` stays in `DROPPED` for `action`. The window procedure looks at `WM_MOUSEWHEEL` first, before `action`, and
  asks `controls.wheel_at` whether it is over a scroll area. If it is, the area's wheel is called; either way the message is
  taken and dropped, as today. `WM_MOUSEHWHEEL` (sideways) stays dropped.

**P10. Every Development row becomes a typed row with `wrap`, rows of only buttons included.**
- Spec Decision 6 names the text rows. The rows that hold only buttons (Report, the kinds rows, Capture alone) also get
  `wrap`. Why: the kinds rows hold four buttons, and with `wrap` a button that does not fit moves to the next line instead
  of being cut. A row of buttons that fits is drawn as today (P2).
- Tones: `bad` where the colour was `RED`; `good` where it was `GREEN`; `neutral` where it was `USUAL` or the default. The
  constants `GREEN`, `RED` and `USUAL` are removed from `tasks.py`, and `Panel.answer` holds a tone in place of a colour.
- The kit refuses `Row(..., colour=..., wrap=True)` with a `TypeError`, as it refuses a colour with a tone today.

**P11. One item, not split.**
- The spec, the QA plan and the capability declarations are one, and the owner asked for both halves together. The step
  order already gives a natural checkpoint after step 4 (wrapping done, nothing scrolling).
- If the orchestrator wants the wrapping half sooner, the split line is between steps 4 and 5; criteria 1 to 7, 20 to 24
  belong to the first half and 8 to 19 to the second.

## Steps

### Step 1. The `wrap` field of the `row` part

What changes:
- `leafpeek/ui_parts.py`, `class Row` (line 401): a keyword argument `wrap: bool = False`. A row is typed when it has a tone,
  a mark, `mono` without a colour, or `wrap`. `message()` holds `"wrap": True` only when set. A colour with `wrap` raises
  `TypeError` (P10). The docstring names `wrap`.
- `leafpeek/host/ui_parts.py`:
  - `FIELDS["row"]` (line 58) gains `"wrap"`;
  - `_check_row` (line 330) checks `wrap` with `_bool` and the place, as it does `mono`;
  - `_read_row` (line 700) gives `"wrap": True` only when the part's `wrap` is `True` (P1).
- `tests/ui_parts/valid.json`: one case, a `row` with `"wrap": true` and one with `"wrap": false`, kept as given.
- `tests/ui_parts/refused.json`: one case, `"wrap": "yes"`, refused with the place named (the same form as the `mono` case
  there).
- `tests/ui_parts/display.json`: two cases, `wrap: true` read as `"wrap": true`, and `wrap: 1` left out.
- `tests/test_ui_parts_kit.py`: `Row("text", wrap=True, tone="good").message()` holds `"wrap": True`; `Row("text")` holds no
  `wrap`; `Row("text", colour="#ff5050", wrap=True)` raises `TypeError`.

Done when: those tests pass (criterion 7) and `.venv/bin/pytest` passes. Nothing draws `wrap` yet.

### Step 2. The layout wraps a `wrap` row

What changes, in `leafpeek/host/overlay_layout.py`:
- A new function beside `cut`: `break_word(measure, text, font, most) -> tuple[str, str]`, the longest start of `text` that
  fits in `most` (at least one letter) and the rest. No "…".
- A new method `Cards._wrapped(pieces, font) -> list[list[Piece]]`, which lays the pieces into lines no wider than
  `self.inner` by P3.
- `Cards._part`, the `row` branch (line 503): when `part.get("wrap")` and `self._pieces_width(pieces) > self.inner`, it
  returns one `CardLine` per line of `_wrapped`, built with `_line`, the first with `starts=True` and the rest `False`, each
  with its `width` replaced by `self.inner` (P2). Otherwise it does what it does today.
- `Cards.lines` (line 475) needs no change: it already drops the gap on the first line of a row that follows a row, and
  keeps every other line's `starts` as given.

Tests, in `tests/test_overlay_layout.py`, with its exact measure:
- Criterion 1: a `wrap` row three card-widths long gives at least three `Text` shapes on successive lines, each measuring no
  wider than `Cards.inner`, none with "…", their words in order equal to the row's words.
- Criterion 2: one 200-letter word, no "…", the pieces joined give the word.
- Criterion 3: long text then two buttons: each is one `Button` with its full text, in order, and pressing each sends its
  own id.
- Criterion 4: a `wrap` row that fits gives the same shapes as the same row without `wrap`.
- Criterion 6: 20 `wrap` rows of 3 lines each, room for 14 lines closed: 14 lines shown and "46 more ▾".
- Criterion 5 is the existing tests in that file, which must pass unchanged.

Done when: the new tests and every existing test pass.

### Step 3. The web page breaks a `wrap` row

What changes, in `leafpeek/host/web/panel.html`:
- `row(part)` (line 30) gives `wrap: part.wrap === true`.
- The row's class is `row`, plus `mono` and `wrap` as they apply.
- One rule after `.row` (line 9): `.row.wrap { white-space: pre-wrap; }`.

Test, in `tests/test_ui_parts_host.py` beside the panel test at line 450: the page holds the `.row.wrap` rule with
`white-space: pre-wrap`, `.row` keeps `white-space: pre`, and the script reads `part.wrap === true` (criterion 24).
- This test reads the page's text. It cannot show the page breaking a line; the QA plan's glance at the web page does.

Done when: that test passes.

### Step 4. The Development panel

What changes:
- `leafpeek/devtools/development/tasks.py`:
  - `wrap` (line 125) becomes `steps(text) -> list[str]`: one entry per step, a step being a line that begins "1." or "-" as
    today, its inner line breaks made spaces. No 70-letter breaks and no limit on rows. The `textwrap` import goes.
  - `Panel.rows` (line 216): every row is `Row(..., tone=..., wrap=True)` (P10). The task's row of buttons, or the line
    standing in for it (the no-tasks-folder line, the recording line, the discarding line, the discard question, the
    countdown, Start Recording, Capture), is built by a new method `_task_row(now) -> list[Row]` (empty while the Report menu
    counts down or saves). The order after the heading becomes: `_task_row`, then the answer line, then the instructions.
    The states with no task (no tasks folder, no tasks) keep their order, the answer last.
  - `GREEN`, `RED`, `USUAL` are removed; `self.answer` holds `(text, tone, time)` with tone `bad` or `neutral` (lines 331,
    345, 350, 352, 370, 374).
- `leafpeek/devtools/development/menu.py`, `Menu.rows` (line 49): every row gets `wrap=True` and `tone="neutral"`.
- `tests/test_development.py`:
  - The 70-letter, 15-row test (line 380) is replaced by criterion 20: 1000 letters in 3 steps give 3 rows, each with
    `wrap`, holding every word. `test_a_numbered_step_begins_its_own_row` (line 387) is kept, calling `steps`.
  - Every check of `.colour == tasks.RED` or `tasks.GREEN` (lines 219, 277, 279, 361, 367, 370, 430, 536, 638, 640, 742,
    824) checks `.tone == "bad"` or `"good"` instead.
  - Criterion 21: in every state that `test_no_button_text_is_used_twice_in_any_state_of_the_panel` walks, every row's
    message is a typed `row` with `"wrap": True`.
  - Criterion 22: in each of those states with a task, the row after the heading is the task's row (or its stand-in), then
    the answer when there is one, then the instructions.
  - Tests that assert row positions by index (for example `rows[2]`, `rows[-1]`) are updated to the new order.

Done when: `tests/test_development.py` and the whole suite pass. The wrapping half is complete here.

### Step 5. The `ScrollArea` shape

What changes:
- `leafpeek/overlay.py`:
  - A frozen dataclass `ScrollArea(x, y, width, height, wheel)`, after `Dialog`: LeafPeek's own, not for plugins. `wheel` is
    called with a number of steps, positive for later lines. A method `turned(steps)` calls it safely, as `Button._safely`
    does, so a mistake in it never ends the overlay.
  - `Shape` (line 261) includes `ScrollArea`; the `TypeError` text in `Overlay._shapes` names it.
- `leafpeek/platform/base.py`, `Canvas` docstring (line 149): a `ScrollArea` takes every click and drag inside it that is
  not on a button, and the wheel where the system gives it to the overlay; buttons inside it are above it. The Windows
  sentence about the wheel says the controls window acts on one it is given inside a scroll area.
- `leafpeek/platform/mac/overlay.py`, `MacCanvas.show` (line 372): the drawing view's shapes leave out `ScrollArea` as they
  leave out `Button` and `Dialog`. (The windows for it come in step 9.)
- `leafpeek/platform/win/overlay.py`: no change needed yet; its filters already pass only drawing shapes, buttons and the
  dialog. The step checks that a `ScrollArea` among the shapes changes neither window's picture.
- `leafpeek/devtools/canvas_sample.py` and `tests/fakes.py`: whatever they do with each shape type, they ignore a
  `ScrollArea`.
- `tests/test_overlay.py`: a `ScrollArea` is accepted by `Overlay`; its `turned` passes the steps and swallows an exception.
- `tests/test_win_overlay_logic.py`: a drawing with a `ScrollArea` paints the same two pictures as without it.

Done when: those tests pass. Nothing makes a `ScrollArea` yet.

### Step 6. The layout draws a scrolling card

What changes, in `leafpeek/host/overlay_layout.py`:
- `Scroll` (P6), beside `CardLine`.
- `scroll_window(card, sizes, cap, at) -> tuple[int, int, int]`: the first line shown, how many, and `most`, by P4.
- `card_shapes` (line 766) gains `scroll: Scroll | None = None`. When `more_open`, `scroll` is given and `most > 0`:
  - the body draws the window's lines from the clamped position, instead of `shown_lines(card, cap)`;
  - the foot line holds "Fewer ▴", the place text, "Up" and "Down" by P5; Up and Down do not count against `budget`;
  - a `ScrollArea` from under the title bar to the card's bottom (`rect.x`, `rect.y + sizes.bar`, `rect.width`,
    `rect.height - sizes.bar`), whose wheel calls `scroll.wheel(steps, most)`, comes right after the card's surface, so the
    card's buttons are later in the list.
  - Otherwise it draws exactly what it draws today.

Tests, in `tests/test_overlay_layout.py`, calling `card_shapes` with a `Scroll` that records its calls:
- Criterion 8: a card of 40 lines, open, with room for 14: lines from the position, whole lines only; the rectangle's height
  is `card_height(card, sizes, cap, False, True)`; the foot holds "Fewer ▴", "Lines 1–14 of 40", "Up", "Down"; one
  `ScrollArea` covering the body.
- Criterion 9: closed, or open with every line shown, or `scroll=None`: no `ScrollArea`, no "Up", no "Down", the same
  shapes as before this step.
- Criterion 10 (layout half): at 0, Up calls `by(-1, most)` and the window is the same; at `most`, Down calls `by(1, most)`.
- Criterion 11 (layout half): `at` past `most` draws the last window, whose last line is the card's last line.
- Criterion 13: after scrolling, a plugin button in the window is a `Button` that sends its id; one above or below is not
  drawn and the `used` count leaves it out.
- Criterion 14: with `budget` 0, a scrolling card still draws Up and Down.
- The existing test at line 565 ("Fewer ▴" and "row 39" not shown) still passes: it does not pass a `Scroll`.

Done when: the new tests and every existing test pass.

### Step 7. The screen keeps the position and the wheel's rest

What changes, in `leafpeek/host/screen.py`:
- `Screen.__init__` (line 128): `self._scroll` and `self._wheel_rest` (P7).
- `_more_or_fewer` (line 303): dropping the name from `_more` drops both.
- Two methods, `_scroll_by(name, lines, most)` and `_wheel(name, steps, most)`, by P7.
- `_layout_shapes` (line 454, where it calls `card_shapes`): passes `scroll=Scroll(self._scroll.get(name, 0), …, …)` to `card_shapes`, bound to the card's
  name.

Tests, in `tests/test_overlay_layout.py`, through the screen helpers it already has (`screen.now(picture=…)`):
- Criterion 10: open "N more" on a 40-line card; Down shows line 2 first; Up goes back; Up at the top and Down at the bottom
  change nothing; "Fewer ▴" then "N more ▾" shows line 1 first.
- Criterion 11: at the bottom, remove 5 lines from the plugin's panel: the last line shown is the card's last line, and one
  Up then moves one line up from there.
- Criterion 12: the `ScrollArea`'s `turned(1)` moves one line, `turned(3)` three, `turned(0.5)` twice one.

Done when: those tests pass. Scrolling now works with Up and Down on both systems; the wheel and the click-taking are not
yet wired.

### Step 8. Windows: the controls window and the wheel

What changes:
- `leafpeek/platform/win/controls.py`:
  - `hit` (line 42): after the dialog and the buttons, a `ScrollArea` holding the point is returned (taken, nothing done).
  - A new `wheel_at(shapes, x, y, scale) -> ScrollArea | None`: the scroll area under the point, or None where the dialog
    covers it or none is there.
  - A new `wheel_steps(wparam) -> float`, by P8.
- `leafpeek/platform/win/drawing.py`:
  - `rect_of` (line 472) and `bounds` (line 548) take a `ScrollArea`, so the changed-area comparison repaints where one
    appears, moves or goes.
  - `controls` (line 623): for each `ScrollArea`, `_floor` over its rectangle (alpha 1 of 255 where nothing is drawn).
    (Corrected at implement: after the buttons and the dialog, not before. `_floor` only fills pixels that are still empty,
    so painting it last leaves every button's pixels exactly as without the area; a button painted over the floor would be
    blended onto it.)
- `leafpeek/platform/win/overlay.py`:
  - `_look` (line 76): a `ScrollArea` is `("scroll", x, y, width, height)`, without its function.
  - `show` (line 465) and `_redraw_controls` (line 559): the controls window's shapes include `ScrollArea`.
  - `_procedure` (line 622): `WM_MOUSEWHEEL` to the controls window is handled first, by P9: the point from `lparam` less
    `self._area`'s corner, `wheel_at`, then `turned(wheel_steps(wparam))`; it returns 0 (taken) either way.
  - `_mouse("press")` (line 649) is unchanged: a press that `hit` gives a `ScrollArea` for is not a `Button`, so nothing
    is done.

Tests:
- `tests/test_win_controls.py`, criterion 15: a press inside a scroll area and on no button gives the area; on a button
  inside it gives the button; outside it on nothing gives None; `wheel_at` inside gives the area and outside gives None;
  `wheel_steps` of +120 is -1 and of -240 is +2.
- `tests/test_win_drawing.py`, criterion 16: the controls picture is at alpha 1 across a scroll area's empty pixels, a
  button inside it keeps its own pixels, and the picture is at 0 wherever a card without a scroll area lies.
- `tests/test_win_overlay_logic.py`: a wheel message inside a scroll area calls its function once with the right steps;
  one outside calls nothing and is still taken.

Done when: those tests pass (they are pure, so they also run on the Mac).

### Step 9. The Mac: a window per scroll area

What changes, in `leafpeek/platform/mac/overlay.py`:
- A `ScrollView(AppKit.NSView)`, beside `DialogView`: flipped; first click accepted; `mouseDown_`, `mouseDragged_` and
  `mouseUp_` do nothing; `scrollWheel_(event)` calls `self.area.turned(-event.deltaY())` (P8).
- `MacCanvas.__init__`: `self._scrolls: list = []`, one panel per scroll area, made with `_panel(..., clicks=True)` when first
  needed, kept and reused like `self._buttons`.
- `MacCanvas.show`: the scroll-area windows are placed with `_place` and ordered directly above the drawing panel. The
  buttons are then ordered above the highest of them (the `below` argument of `_show_buttons`), and the dialog above the
  highest button, or above the highest scroll window when there is no button. Unused scroll windows are put away.
- `_all()` includes `self._scrolls`, so `hide` and `close` cover them.

Tests, in `tests/test_mac_overlay.py` (they run on the Mac only, as the file's others do):
- The scroll view takes clicks and drags and does nothing with them, and a wheel event with `deltaY` 1 calls the area with
  -1 (as `test_the_dialog_s_view_takes_every_click_and_wheel_turn_and_does_nothing_with_them`, line 97, does for the dialog).
- A scroll window takes the mouse, lies above the drawing panel and below every button's window; the dialog stays above
  every button (as the test at line 151).
- With no scroll area its windows are put away, and `hide` and `close` leave none (as the test at line 171).

Done when: those tests pass on the Mac and the suite passes.

### Step 10. Checks, the speed measure, and the documents

Checks:
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0 (criterion 17). Also search the change for `SetWindowsHookEx`,
  `SendInput`, `PostMessage`, `mouse_event`, `CGEventPost`, `CGWarpMouseCursorPosition` and `SetCursorPos`: none is added.
- `.venv/bin/pytest` and `tcw validate` pass (criterion 26).

The speed measure (spec, Risks: "Speed"), on the Mac:
- Time 100 calls of `Screen.shapes` for a view whose Development panel is the task `pointer-hand-windows` with its answer
  line, with the Mac canvas's measure (`MacCanvas().measure`), on `main` and on this item's branch.
- Write both means in the implement handoff. If this item adds more than 5 ms per drawing, the breaker in step 2 is made
  to measure less (for example, remember each row's lines by its text and the card's inner width) before review.
- This is a measure, not a test: timing in the test suite would fail on a busy machine for no fault.

Then the Documentation Sync block below.

## Documentation Sync

Every entry whose trigger fires, done as one block at the end of the implement stage, with the `documentation-sync` skill.

- `docs/plugins.md` **[Public-Plugin-API]** fires (a plugin may now draw a wrapped row):
  - the parts table's `row` line (line 177) gains `[wrap]`: drawn on as many lines as it needs;
  - the "Rows" notes (line 112) name `Row(..., wrap=True)`;
  - the overlay paragraph (line 5) says that a card with "N more" open and lines still hidden scrolls, with Up, Down and,
    where the system gives it, the wheel.
- `docs/displays.md` **[Public-Display-API]** fires (the view's `row` part may hold `wrap`, and the web panel changes):
  "Reading the view" says a reader gives `wrap` only when it is true (P1), and that the web panel breaks such a row at the
  page's width.
- `examples/web_page.py` **[Public-Display-API]**: checked; it does not draw rows itself, so it needs no change. It must
  still run.
- `docs/design.md` **[Design-Decision]** fires:
  - the cards paragraph (line 1855): wrapped rows, and the scrolling card with its foot line, position and `ScrollArea`;
  - the settings window paragraph (line 1859) and section 5.3a's "Gaps" (line 463): a scrolling card's body takes the
    mouse, the Mac gives it the wheel, and the Windows controls window acts on a wheel message it is given there.
- `docs/compatibility.md` **[Compatibility]** fires (a plugin's limits on Windows change). In "Learning items, the overlay
  and plugins" for the Mac (line 87) and Windows (line 148), one row each: "Scrolling a card with the wheel". The Mac row is
  Untested until qa; the Windows row is Untested, with the note that Up and Down scroll on Windows either way. QA scenario 2
  fills both with their evidence (criterion 19).
- `docs/release-notes/upcoming/2026-12-16-development-plugin-panel-wrap-long-text-instead-of-cutting-it-with-an-ellipsis-and-scroll-the-panel-when-it.md`
  **[User-Visible]** fires. For players: the Development panel shows all its text; a card with "N more" open that still
  cannot show everything scrolls. For plugin authors, under its own heading: `Row(..., wrap=True)`.
- The capability records and the taxonomy term, as `capabilities.yaml` declares (criterion 25), with the
  `capabilities-create` and `taxonomy-create` skills: `leafpeek.capabilities/apps/overlay` (player and developer
  paragraphs), `leafpeek.capabilities/tools/development-tasks`, and the term `leafpeek.taxonomy/overlay` (the windows let
  clicks through except on buttons, the settings window and a scrolling card's body).

Entries that do not fire, and why:
- `README.md` [Public-API]: it does not describe cards or the Development plugin, which is not in a release.
- `README.md` [Public-CLI-API]: no command or option changes.
- `README.md` [Public-Engine-API] and `examples/`: `ScrollArea` is LeafPeek's own shape in `leafpeek.overlay`, like
  `Dialog`, and the package's exported names do not change.
- `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules]: how people and agents work does not change.
- `docs/recordings.md` [Recordings]: what the Development panel collects and how is unchanged; only how it is drawn.
- `docs/game-data.md`, `docs/items.md`: not touched.

## Verification beyond the tests

The QA plan comment (posted at spec) covers these; they are listed here so the implementer knows what the tests cannot show.

- **Criterion 18 (Mac, at qa):** the wheel over a scrolling card scrolls it; the game does not react to the wheel or to a
  click on the card's body; just outside, it does.
- **Criterion 19 (Windows, at qa):** Up and Down scroll; whether the wheel does is written into `docs/compatibility.md`.
- **Criterion 23 (Mac, at qa):** `pointer-hand-windows` shows its instructions in full, no "…" in the card, Capture or
  Start Recording visible without opening "N more".
- **The wheel's direction** (P8): the card moves the way the wheel moves other windows on that system.
- **The web page:** the Development rows break at the page's width (a glance).
- **Speed** (step 10): measured on the Mac, reported in the handoff.

## Files this item touches

For checking the merges with the two items built at the same time.

Code:
- `leafpeek/ui_parts.py`, `leafpeek/host/ui_parts.py`
- `leafpeek/host/overlay_layout.py`, `leafpeek/host/screen.py`, `leafpeek/host/web/panel.html`
- `leafpeek/overlay.py`, `leafpeek/platform/base.py`
- `leafpeek/platform/win/controls.py`, `leafpeek/platform/win/drawing.py`, `leafpeek/platform/win/overlay.py`
- `leafpeek/platform/mac/overlay.py`
- `leafpeek/devtools/development/tasks.py`, `leafpeek/devtools/development/menu.py`
- `leafpeek/devtools/canvas_sample.py` (only if it needs to skip the new shape)

Tests:
- `tests/ui_parts/valid.json`, `tests/ui_parts/refused.json`, `tests/ui_parts/display.json`
- `tests/test_ui_parts_kit.py`, `tests/test_ui_parts_host.py`, `tests/test_overlay_layout.py`, `tests/test_overlay.py`
- `tests/test_development.py`, `tests/test_win_controls.py`, `tests/test_win_drawing.py`, `tests/test_win_overlay_logic.py`,
  `tests/test_mac_overlay.py`, `tests/fakes.py` (only if it needs to skip the new shape)

Documents and records:
- `docs/plugins.md`, `docs/displays.md`, `docs/design.md`, `docs/compatibility.md`
- `docs/release-notes/upcoming/<this item's folder>.md`
- `docs/capabilities/` (the two records), `docs/taxonomy/` (the `overlay` term)

Overlap with the other two items:
- The level digit 9 item (template, test picture, docs) and the EXP item (`leafpeek/builtin/status_bar.py`,
  `leafpeek/engine/state.py`, `leafpeek/helpers/exp.py`, the Progression Tracker) share no code file with this one.
- Documents both may also touch: `docs/design.md` and `docs/compatibility.md`. Different sections are expected; the merge
  should still be read there.

## Dependencies

- No blocker. The layout, UI parts and canvas items at qa are already in `main`'s code, and this plan builds on them as
  they are.
- For the orchestrator: part 6 (`2026-12-15-the-built-in-plugins-draw-with-ui-parts-and-tones`, at request) lists the
  Development plugin. This item moves the Development rows to tones; a note on part 6 saying so avoids a clash (spec, Risks).

## Self-review against the spec

- Criteria 1 to 6: step 2. Criterion 7: step 1. Criteria 8, 9, 13, 14: step 6. Criteria 10 to 12: steps 6 and 7.
  Criteria 15, 16: step 8. Criterion 17: step 10. Criteria 18, 19, 23: Verification, at qa. Criteria 20 to 22: step 4.
  Criterion 24: step 3. Criterion 25: Documentation Sync. Criterion 26: step 10.
- Every step traces to a spec decision: step 1 Decision 1; step 2 Decision 2; step 3 Decision 7; step 4 Decision 6;
  steps 5 to 9 Decisions 3 to 5; step 10 the Risks and the documents list.
- Names used throughout: `wrap` (the field), `steps` (the Development function that replaces `wrap`), `ScrollArea`,
  `Scroll`, `scroll_window`, `break_word`, `_wrapped`, `_task_row`, `_scroll_by`, `_wheel`, `wheel_at`, `wheel_steps`,
  `ScrollView`.

# Spec: the Development panel wraps long text, and a card scrolls when its lines do not fit

Work item: `leafpeek.work/2026-12-16-development-plugin-panel-wrap-long-text-instead-of-cutting-it-with-an-ellipsis-and-scroll-the-panel-when-it`.
Written 2026-12-16 at the spec stage. Every decision below was settled here, with its reason, as the owner asked for
autonomous work. Points that rest on something not yet measured are marked **(assumption)**.

## Capability changes

- **Changed: `leafpeek.capabilities/apps/overlay`.**
  - Player paragraph: a card whose "N more" is open and whose lines still do not fit can be scrolled, with the wheel over the
    card (on the Mac; on Windows where Windows hands the wheel to the overlay) and with Up and Down buttons on every system.
  - Developer paragraph: a plugin's `row` part may ask to be wrapped (`wrap`), and is then drawn on as many lines as it needs
    instead of being cut with "…".
- **Changed: `leafpeek.capabilities/tools/development-tasks`.** The Development panel shows a task's instructions and
  every other line in full, wrapped to the card's width, with the task's buttons directly under its heading.
- **Changed: taxonomy `leafpeek.taxonomy/overlay`.** Its description says the windows "let clicks through except on buttons
  and the settings window". A scrolling card's body now takes the mouse too, so the term changes.
- No capability or term is added or removed.

## Problem

The owner, playing in development mode on 2026-12-16: "the development UI elides text rather than wrapping it. Let's turn
text wrap on and make the UI scrollable."

Text is lost in three places today. Each is grounded in the code below.

### 1. A row is one line, cut with "…" at the card's width

- Every `row` part becomes exactly one card line: `Cards._part` builds one `CardLine` per row
  (`leafpeek/host/overlay_layout.py:502-510`).
- When a line's pieces are wider than the card's inner width, `Cards._draw_pieces` cuts the text piece that crosses the edge
  with `cut` (`leafpeek/host/overlay_layout.py:437-440`), which keeps the longest start that fits and adds "…"
  (`leafpeek/host/overlay_layout.py:108-120`).
- The inner width is at most `card_most` (360 text-size-scaled interface pixels) less both sides
  (`leafpeek/host/overlay_layout.py:84` and `:419`). `make_card` never makes a card wider than that
  (`leafpeek/host/overlay_layout.py:725-731`).
- The layout spec makes this a rule for every card: "Too wide: any text is cut with '…' where the measure says it no longer
  fits" (the new overlay layout's spec, line 194).

### 2. The Development plugin itself drops instructions past 15 rows

- `wrap` in `leafpeek/devtools/development/tasks.py:125-129` breaks a task's instructions into rows of at most 70 letters
  and keeps only the first 15. Nothing marks the cut: the rest is simply not sent.
- Instructions may be up to 1000 letters (`tasks.py:104`). Every task in `tasks/` today is between 324 and 955 letters.
- The 70-letter rows are also wider than a card's line at the default text size, so most of them are then cut again by
  point 1.

### 3. A card shows at most what fits, and the rest is hidden

What decides how tall a card may be:

- **Closed**: at most 14 lines (`MOST_LINES`, `leafpeek/host/overlay_layout.py:40`), fewer when its column has less room,
  never fewer than 4 (`FEWEST_LINES`, same line; `_fewest`, `:1409-1411`). The room ends at the column's end: the band above
  the status bar, less the chat box allowance where the column lies over the chat box (`end_of`, `:1081-1086`). It ends
  sooner above a keep-out area or another card (`Layout._fit`, `:1303-1353`; `Layout._room`, `:1355-1378`).
- **Past the cap**, a "N more ▾" button counts the hidden lines (`card_shapes`, `:798-802`; `shown_lines`, `:734-742`).
- **With "N more" open**, the card stays where it was and shows the lines that fit below that place, down to the band or the
  first thing under it (`_room`, `:1373-1376`; `_open_cap`, `:1381-1391`; for a dragged card, `:1044-1048`). The lines that
  still do not fit are not shown at all. The layout spec says so in so many words ("lines that still do not fit are not
  shown, and 'Fewer ▴' stays", line 161).
- Which cards have "N more" open is kept only while LeafPeek runs (`self._more`, `leafpeek/host/screen.py:128`, toggled at
  `:303-304`).

So a long Development panel loses lines twice: inside the plugin (point 2) and at the card's foot (point 3). Its buttons
come last in the panel (`tasks.py:239-258`), so they are the first lines to fall below "N more".

### Why the wheel needs care

- The overlay's windows let every click through except on buttons and the settings window (`Canvas`,
  `leafpeek/platform/base.py:149-162`). A card's body takes no mouse at all today, so a wheel turn over a card goes to the game.
- **Mac**: a window that takes the mouse also gets wheel turns. The settings window's view takes them and drops them
  (`DialogView.scrollWheel_`, `leafpeek/platform/mac/overlay.py:279-302`). Whether a window takes the mouse is all or nothing
  (`setIgnoresMouseEvents_`, `:318-332`), so a window that takes the wheel takes clicks too.
- **Windows**: a click reaches the controls window only where its picture is not fully see-through (design section 5.3a,
  `docs/design.md:440-443`). The design says the wheel goes to the window with the keyboard focus, which is the game
  (`docs/design.md:463`; `base.py:162`). The controls window already drops a wheel message if one reaches it
  (`DROPPED`, `leafpeek/platform/win/controls.py:27-29`).
- Whether Windows 11 ever hands the wheel to the overlay's window under the pointer is **not measured**. Windows has a
  setting to scroll the window under the pointer; whether it applies to a window that is never activated is unknown
  **(assumption)**.

## Goals

1. Every line of the Development panel is shown in full: wrapped at spaces to the card's width, never cut with "…".
2. Nothing the Development panel sends is dropped before it reaches the overlay.
3. When a card's lines do not all fit even with "N more" open, the player can move through them, on the Mac and on Windows,
   and every button shown keeps working after a move.
4. The wheel scrolls such a card where the system hands the wheel to the overlay (the Mac for certain; Windows if measured to).
5. Everywhere outside a scrolling card's own rectangle, the mouse and the wheel reach the game exactly as today.
6. Other plugins' cards look exactly as today unless they ask for wrapping or their "N more" is open with lines still hidden.

## Non-goals

- **Wrapping other parts.** `pairs`, `table`, `stat`, `progress`, card titles, dock chips and the notices block keep their
  cutting. They are aligned layouts or short labels, and the layout spec decided they cut. Notice parts inside a card keep
  their 3-line limit (`overlay_layout.py:598-618`).
- **Wrapping other plugins' rows.** Rows wrap only when the plugin asks (`wrap`). The Debugger, Progression Tracker and Market
  Analyzer do not ask in this item.
- **Scrolling a closed card.** A card with "N more" closed does not take the wheel. "N more" stays the way to see more lines.
- **The web pages** (`leafpeek run --page`) gain no scrolling and no new look. The one exception is a single style rule, under
  Design, that keeps a wrapped row readable there; without it this item would make the web page worse.
- **The settings window**, and its wheel on Windows.
- **The result text in `tasks/events.jsonl`**, cut to 300 letters (`leafpeek/host/collecting.py:37`, `:172-174`). That is a
  file for agents, not the panel.
- **Keyboard scrolling.** The overlay never takes the keyboard (CLAUDE.md).
- **Converting the Development plugin to UI parts in full.** Part 6 of the overlay redesign does that (see Risks). This item
  changes only its rows, as far as wrapping needs.

## Design

### Decision 1: wrapping is a field of the `row` part, asked for by the plugin

- The `row` part gains an optional `wrap` (true or false, default false). The kit's `Row(..., wrap=True)` sends it.
- **Why a field and not every row:** other plugins pad rows with spaces to line up columns (for example the Progression
  Tracker, `leafpeek/plugins/progression_tracker/main.py:295-303`). Wrapping those at spaces would break their columns, and
  the request forbids changing other cards' look without saying so.
- **Why not a card-wide setting chosen by the host:** the plugin knows which of its rows are prose. A field keeps the host free
  of any special case for the Development plugin.
- Only the typed `row` part takes it. Today's rows (`Row(text, colour=...)`) are a fixed older form and are not extended.
- The host's checks accept `wrap` only as true or false, and refuse anything else with the place named, as for `mono`
  (`leafpeek/host/ui_parts.py:58`, `:331-332`, `:703`).
- `docs/plugins.md` lists it in the parts table (line 177) and in the "Rows" notes.

### Decision 2: how a wrapped row is laid out

- A wrapped row is drawn on as many card lines as it needs. Each line is one line for the card's count of lines, so the
  14-line cap, the fewest-4 rule and "N more" count wrapped lines.
- It wraps only when it does not fit on one line at the widest a card line may be. A row that fits is drawn exactly as today.
  A card holding a row that wraps is as wide as a card may be.
- Text breaks at spaces. A single word wider than a whole line (a long folder path, for example) breaks between letters at
  the last letter that fits. No "…" is drawn for a wrapped row.
- A button is never split. A button that does not fit after the text before it starts the next line. Buttons keep their order.
- The second and later lines of one row start at the card's left edge, with no gap between parts above them.
- A line holding a button is as tall as a button's hit target, as a row with a button is today (`_line`,
  `overlay_layout.py:455-460`).

### Decision 3: a card scrolls only while "N more" is open and lines are still hidden

- Scrolling exists only in the state where lines are lost today: the player opened "N more" and the lines still do not fit
  down to the band or the first thing under the card.
- **Why only then:** a scrolling card's body takes the mouse (Decision 5). Limiting it to a state the player chose keeps every
  other card, and every closed card, letting clicks and the wheel through as today.
- This applies to every plugin's card, not just the Development one. It changes nothing a player sees today except that
  lines now hidden can be reached. This is the one change to other cards' behaviour, stated here as the request asks.

### Decision 4: what a scrolling card draws

- The card shows a window of its lines: the lines from the scroll position down, as many as fit, whole lines only. Its
  height is the same as with "N more" open today.
- Its foot line, where "Fewer ▴" is today, holds, left to right:
  - "Fewer ▴", as today;
  - the place in the lines, as caption text: "Lines 5–18 of 40" (the first and last line shown, counted from 1, and the total);
  - an "Up" button and a "Down" button.
- **Why words and not arrows:** ▴ and ▾ already mean "fold" and "unfold" on the card ("N more ▾", "Fewer ▴"). Up and Down
  cannot be mistaken for them.
- Up and Down are LeafPeek's own buttons, like "N more": they do not count in the plugins' 30 buttons.
- At the top, Up does nothing; at the bottom, Down does nothing. Both stay drawn in the same place so that neither moves under
  the mouse.
- A plugin's button scrolled out of the window is not drawn and is not counted in the 30. A button in the window is drawn
  where it lies and does what it does unscrolled.

### Decision 5: the scroll position, and the wheel

- The scroll position is a number of lines from the top, held per card while LeafPeek runs, like "N more" today. It is not
  saved to `overlay.json`.
- It starts at 0. Closing "N more" ("Fewer ▴") sets it back to 0. When the card's lines change, it is kept, but never past the
  last whole window of lines, so the card never shows empty space at its foot.
- Up and Down move it by one line.
- **A new overlay shape, `ScrollArea`** (LeafPeek's own, not for plugins, like `Dialog`): a rectangle and what to do with a
  wheel turn. A scrolling card draws one over its body, from under the title bar to the bottom of the card.
  - Inside it, every click and drag that is not on a button is taken and dropped, as the settings window does today. Buttons
    inside it are drawn above it and work as before.
  - Inside it, a wheel turn scrolls the card: each whole step of the wheel moves one line. A trackpad's smaller steps are
    added up until they make a whole line.
  - Outside it, nothing changes.
- **Mac**: the scroll area is one more window that takes the mouse, ordered just under its card's buttons. It takes the
  wheel because macOS hands the wheel to the window under the pointer, as for the settings window today
  (`docs/design.md:1859`).
- **Windows**: the controls window paints the scroll area at the least alpha that takes the mouse (1 of 255, measured for the
  drag floor, `docs/design.md:444-446`), so clicks there are taken. A wheel message that reaches the controls window inside a
  scroll area scrolls the card instead of being dropped. Whether one ever reaches it is measured at qa **(assumption)**.
  If none does, Up and Down are the way to scroll on Windows, and `docs/compatibility.md` says so.
- **Why take the clicks too:** on the Mac a window that takes the wheel takes clicks; dropping them on Windows as well keeps the
  two systems alike. A scrolling card covers that part of the game anyway.
- **Nothing is sent to the game.** The scroll area only receives what the system gives the overlay's own window. It uses no
  global mouse hook, posts no event, and never moves the pointer. `leafpeek check-rules` keeps the forbidden calls out.

### Decision 6: the Development panel

- **Instructions:** each step (a line beginning "1." or "-", as `wrap` finds them today) is sent as one row with `wrap`. The
  70-letter breaks and the 15-row limit go. The overlay wraps to the card's real width.
- **Every other text row** of the panel and its Report menu (`menu.py:49-63`) is sent with `wrap` too: the answer line,
  problems, "Results with no task file…", "No tasks folder at …" and the rest.
- **Colours become tones**, because only the typed row takes `wrap` (Decision 1). Red is `bad`, green is `good`, and the
  usual colour is `neutral`. The rows use the interface font, not the fixed-width one, since nothing in them is lined up with
  spaces and the interface font fits more on a line.
- **Order:** the task's button row (Capture, Start Recording, the countdown, the discard question, Stop Recording, or the
  "no tasks folder" line) and the answer line move up, directly under the task's heading line, before the instructions.
  **Why:** with the instructions in full the panel is longer, and the buttons, now last (`tasks.py:239-258`), would be the
  first lines hidden below "N more". Under the heading they are within the first lines, where a closed card shows them.
- Previous and Next stay on the "Development: task N of M" line; the Report menu stays first.

### Decision 7: the web page

- The web panel draws rows with `white-space: pre` (`leafpeek/host/web/panel.html:9`), so a long row runs off to the right.
- A row with `wrap` is drawn with `white-space: pre-wrap` instead, so it breaks at the page's width. No other row changes.
- This is the only web change, and it exists only because Decision 6 makes the Development rows longer.

### Documents this changes

- `docs/design.md`: the cards paragraph (line 1855) and the overlay section (section 5.3a's "Gaps", line 463) for wrapping,
  scrolling and the scroll area taking the mouse.
- `docs/plugins.md`: the `wrap` field (parts table, line 177, and the "Rows" notes, line 112), and the overlay paragraph
  (line 5) for scrolling.
- `docs/compatibility.md`: whether the wheel scrolls a card on Windows, as measured at qa (CLAUDE.md: a reader's or the
  overlay's limits on Windows are recorded there).
- The capability records and the `overlay` term named under Capability changes.

### What this touches in the overlay redesign

- **The new overlay layout** (`2026-12-15-the-new-overlay-layout-dock-cards-notices-and-placement-that-keeps-clear-of-what-is-read`,
  at qa): this item changes its "Too wide" rule for wrapped rows, and its "lines that still do not fit are not shown" for an
  open "N more". Placement, heights and the column rules are unchanged: a scrolling card is exactly as tall as an open card
  today.
- **A card above an area at fewer lines** (`2026-12-15-a-card-could-fit-above-an-area-in-the-middle-of-its-column-at-fewer-lines-but-the-line-cap-only-looks-at-the`,
  at qa): unchanged; the cap it fixed now counts wrapped lines.
- **UI parts and tones in the plugin protocol** (`2026-12-15-ui-parts-and-tones-in-the-plugin-protocol-with-today-s-rows-and-shapes-still-drawn`,
  at qa): this item adds one field to its `row` part.
- **The canvases** (`2026-12-15-overlay-canvases-draw-rounded-surfaces-dashed-lines-dots-and-measured-text-on-the-mac-and-windows`,
  at qa): this item adds the `ScrollArea` shape to both canvases.
- **The built-in plugins draw with UI parts and tones** (`2026-12-15-the-built-in-plugins-draw-with-ui-parts-and-tones`, at
  request, part 6): it lists the Development plugin. This item already moves the Development plugin's rows to tones, so part 6
  will find that part done.

## Acceptance criteria

Unless a criterion says otherwise, "measure" is the tests' exact measure (every letter 0.6 of the font size,
`tests/test_overlay_layout.py:23-26`), at scale 1 and text size 1.

### Wrapping

1. A `row` part with `wrap: true` whose text is 3 times as wide as a card's widest line is drawn as at least 3 `Text` shapes on
   successive lines. Every one of them measures no wider than the card's inner width, none contains "…", and their words,
   in order, are the row's words.
2. A `wrap` row holding one 200-letter word with no space is drawn with no "…", and its pieces, joined, are the whole word.
3. A `wrap` row of long text followed by two buttons: each button is one whole `Button` shape whose text is the button's
   full text, the buttons keep their order, and each one's action sends the click with its own id.
4. A `wrap` row that fits on one line gives the same shapes as the same row without `wrap`.
5. A row without `wrap` is drawn exactly as today: the existing tests in `tests/test_overlay_layout.py` pass unchanged.
6. A card of 20 `wrap` rows of 3 lines each, with room for all 14 lines closed, shows 14 lines and "46 more ▾".
7. The kit: `Row("text", wrap=True, tone="good").message()` holds `"wrap": True`; `Row("text")` holds no `wrap`. The host
   refuses a `row` part whose `wrap` is not true or false, naming the place (the same form as for `mono`).

### Scrolling

8. A card with "N more" open whose lines do not all fit down to the band draws: lines from the scroll position, whole lines
   only, its height equal to the open height today; a foot line with "Fewer ▴", "Lines a–b of n" and the buttons "Up" and
   "Down"; and one `ScrollArea` covering its body from under the title bar to its bottom.
9. A card with "N more" closed, or open with every line shown, draws no `ScrollArea`, no "Up", no "Down", and the same shapes
   as today.
10. Down moves the window down one line and Up moves it back. At the top Up changes nothing; at the bottom Down changes
    nothing. "Fewer ▴" then "N more ▾" shows the card from its first line.
11. With the position at the bottom, removing 5 lines from the card's parts keeps the window full: the last line shown is the
    card's last line.
12. A wheel turn of one step down given to the `ScrollArea` moves one line; three steps move three lines; two half steps move
    one line.
13. After scrolling, a plugin's button in the window is a `Button` whose action sends the click with its id. A plugin's button
    above or below the window is not drawn and does not count in the 30.
14. Up and Down do not count in the 30 plugin buttons: a scrolling card whose plugin uses 30 buttons still draws Up and Down.

### The mouse, and nothing sent to the game

15. Windows, pure test (`leafpeek/platform/win/controls.py`): a press inside a `ScrollArea` and not on a button is taken and does
    nothing; a press on a button inside it presses that button; a press outside it, on no button, is the game's (`hit` gives
    None). A wheel message inside a `ScrollArea` gives the scroll action, and outside one is dropped or left to Windows as
    today.
16. Windows, pure test: the controls window's picture is at alpha 1 of 255 across a `ScrollArea`, and at 0 everywhere a card
    without one lies.
17. `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and no new code calls a mouse hook, posts or sends an input event, or
    moves the pointer.
18. **Mac, at qa:** over a scrolling card, the wheel scrolls it and the game does not react to the wheel or to a click on the
    card's body; just outside the card, the wheel and clicks reach the game as before.
19. **Windows, at qa:** Up and Down scroll the card. Whether the wheel over the card scrolls it is recorded in
    `docs/compatibility.md`, either way.

### The Development panel

20. A task whose instructions are 1000 letters in 3 steps gives 3 instruction rows, each with `wrap`, holding all 1000 letters'
    words; none is dropped. `tests/test_development.py`'s 70-letter and 15-row test is replaced by this one; the step test
    (`test_a_numbered_step_begins_its_own_row`) still holds.
21. Every text row of the panel and its Report menu is a typed row with `wrap`, in tone `bad` where it was red, `good` where it
    was green, else `neutral`.
22. In every state of the panel (the states `test_no_button_text_is_used_twice_in_any_state_of_the_panel` walks), the row with
    the task's buttons, or the line standing in for them, comes directly after the task's heading line, then the answer line
    when there is one, then the instructions.
23. **Mac, at qa, in development mode:** the task `pointer-hand-windows` (955 letters) shows its instructions in full with no
    "…" anywhere in the card; Capture or Start Recording is visible without opening "N more".

### Web, documents and checks

24. The web panel draws a `wrap` row with `white-space: pre-wrap` and every other row with `white-space: pre`.
25. `docs/design.md`, `docs/plugins.md` and `docs/compatibility.md` say what Decisions 1 to 5 decide; the capability records
    and the `overlay` term are changed as declared in `capabilities.yaml`.
26. `.venv/bin/pytest` passes, and `tcw validate` passes.

## Risks

- **The Windows wheel.** If Windows always gives the wheel to the game, a wheel turn over a scrolling card still reaches the
  game, as today: no new harm. Scrolling is then by Up and Down only. Criterion 19 records which.
- **A scrolling card takes the mouse.** While "N more" is open and lines are hidden, clicks on the card's body no longer reach
  the game. This is limited to that state and that rectangle (criterion 9). It could surprise a player who clicks through an
  open card; "Fewer ▴" gives the game its clicks back.
- **One more window on the Mac.** Each scrolling card adds one window that takes the mouse. Usually one card at most is in
  that state.
- **Cards growing taller.** A wrapped row has more lines, so a card reaches its 14-line cap sooner and "N more" shows more
  often. That is the point, but it moves the Development card's height as its rows change (the countdown, the answer line).
  Held heights (`Held`, `overlay_layout.py:312-340`) already smooth this.
- **Speed.** Wrapping measures more pieces of text on each drawing. A Development panel is at most about 1,500 letters of
  rows. The Mac canvas keeps 2,000 measures (`MacCanvas.KEPT`, `leafpeek/platform/mac/overlay.py:339`). The plan should check
  that a drawing of the longest panel does not get slower by more than a few milliseconds.
- **Clashing with part 6.** Part 6 (built-in plugins to UI parts, at request) lists the Development plugin. If it is planned
  without knowing this item moved the Development rows to tones, the two will collide. The orchestrator should note it on
  part 6.
- **Clashing with the layout items at qa.** Their QA was done on today's cutting and hidden lines. This item changes both for
  wrapped rows and open cards only; the owner's layout QA should be read with that in mind.

## Sweep for the same defect elsewhere

Searched the whole repository for text cut short or dropped (`cut(`, `wrap(`, `textwrap`, `[:most]`, "…"):

- `overlay_layout.py`: `cut` in `_draw_pieces` (rows, pairs, table cells), stats, progress, notices, table titles, the card
  title (`:777`) and chip labels (`:908`). Only rows gain wrapping; the rest is a Non-goal, for the reason given there.
- `leafpeek/host/settings_window.py:58-68`: the settings window cuts and wraps to a fixed size. Out of scope (the request).
- `leafpeek/host/collecting.py:172-174`, `:261-262`, `:641-642`: event lines cut to 300 letters, for a file. Out of scope.
- `leafpeek/host/settings.py:55-72`: a value's excerpt in a message. Not panel text.
- `leafpeek/devtools/development/tasks.py:125-129`: fixed by Decision 6.

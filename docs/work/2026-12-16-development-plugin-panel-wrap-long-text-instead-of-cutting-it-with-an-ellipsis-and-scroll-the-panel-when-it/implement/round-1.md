# Implement round 1: wrapped rows, the Development panel, and scrolling cards

The first implement round; there is no earlier rejection to answer. Built on branch `worktree-agent-a73b1051471cf79df`, in
the worktree `.claude/worktrees/agent-a73b1051471cf79df`, fast-forwarded to `main` at 9a3a378b first (the worktree had been
made from an older commit, before this item existed). One commit per plan step, a0be52dd to 99ee0bbe, then this round.

## What was done, by plan step

1. **The `wrap` field** (a0be52dd): `Row(..., wrap=True)` in the kit; the host's check takes only true or false and names the
   place; the lenient reader gives `wrap` only when true. Cases added to valid, refused and display JSON.
2. **Wrapping in the layout** (5f3554c3): `break_word` and `Cards._wrapped`; a `wrap` row that does not fit gives one card
   line per line, each as wide as a card may be.
3. **The web page** (commit after step 2): a `wrap` row has the class `wrap`, drawn with `white-space: pre-wrap`.
4. **The Development panel** (80a91d2a): `steps` replaces `wrap` (no 70-letter breaks, no 15-row limit); every row of the
   panel and the Report menu is a typed row with `wrap` in a tone; the task's buttons (or their stand-in) and then the answer
   come right after the task's heading, before the instructions. Tests that read rows by position now find them by text.
5. **`ScrollArea`** (53416a69): the shape in `leafpeek/overlay.py`, with `turned` handing on wheel turns safely; the canvas
   contract describes it; the Mac drawing view leaves it out.
6. **The scrolling card** (1e8ec4d6): `Scroll`, `scroll_window`, and `card_shapes(..., scroll=)`: a window of whole lines, the
   foot with "Fewer ▴", "Lines a–b of n", Up and Down, and the `ScrollArea` right after the surface.
7. **The screen** (83e778c0): per-card position and wheel remainder, kept while running, dropped when "Fewer" closes.
8. **Windows** (ad262d53): `hit` returns a scroll area under no button; `wheel_at` and `wheel_steps`; the controls window
   floors a scroll area at alpha 1; `WM_MOUSEWHEEL` to the controls window goes to the area under the pointer, taken either way.
9. **The Mac** (e8c2a1de): `ScrollView` and one window per scroll area, above the drawing and below every button.
10. **Checks, speed and documents** (99ee0bbe and this round): see below.

## Test results, from commands run just now

- `.venv/bin/pytest` (whole suite, in the worktree): **4158 passed, 112 skipped** (before the change: 4122 passed, 112 skipped).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found", exit 0. The change's added lines hold none of
  `SetWindowsHookEx`, `SendInput`, `PostMessage`, `mouse_event`, `CGEventPost`, `CGWarpMouseCursorPosition`, `SetCursorPos`.

## Acceptance criteria

- 1 to 6: `tests/test_overlay_layout.py`, the "wrapped rows" tests. Criterion 5 is the file's existing tests, unchanged.
- 7: `tests/test_ui_parts_kit.py` and the JSON cases.
- 8 to 14: the "scrolling cards" tests in `tests/test_overlay_layout.py` (layout and screen).
- 15, 16: `tests/test_win_controls.py`, `tests/test_win_drawing.py`, `tests/test_win_overlay_logic.py`.
- 17: the checks above. 20 to 22: `tests/test_development.py`. 24: `tests/test_ui_parts_host.py`. 25, 26: documents and checks.
- 18, 19, 23: at qa (the Mac and the Windows PC with the game).

## Speed (spec, Risks)

100 drawings of a screen whose Development card is `pointer-hand-windows` with its answer line, with `MacCanvas().measure`,
generated in a script (not the live game): `main` 0.41 ms a drawing (0.48 ms with "N more" open), this branch 0.53 ms
(0.60 ms open). About 0.12 ms more, well under the plan's 5 ms limit, so the breaker is left as it is.

## What the plan or spec got wrong

- **The place text at a narrow card** (plan P5): at a card's least width (180 at text size 1) the room between "Fewer ▴" and
  Up holds about two letters, so the text was cut to "…" alone. It is now left out there. The Development card is as wide
  as a card may be, so it shows the place in full. Plan corrected.
- **The Windows floor's order** (plan step 8): painting the scroll area's floor before the buttons would blend them onto it;
  it is painted last, filling only empty pixels, so buttons are exactly as without it. Plan corrected.
- **A word too long for a line** (plan P3 left open where it starts): it starts in the room left on the current line, so a
  tone's mark is never left alone on a line. Plan corrected.
- **Marks on the Development rows** (not in the spec): rows in tone `bad` and `good` now carry the tone's own mark (✕, ✓)
  before them, since the mark is `auto`. The spec said only that colours become tones. Left as it is; noted for qa.
- **Step 5's Windows test** said the controls picture does not change "yet"; step 8 changes it by design, so the test now
  checks that a scroll area changes only the controls window and only inside it.

## Records changed

- Capabilities `leafpeek.capabilities/apps/overlay` (player and developer paragraphs) and
  `leafpeek.capabilities/tools/development-tasks`; taxonomy term `leafpeek.taxonomy/overlay`.
- `docs/plugins.md`, `docs/displays.md`, `docs/design.md` (cards paragraph, settings window paragraph, section 5.3a),
  `docs/compatibility.md` (a "Scrolling a card with the wheel" row for the Mac and for Windows, Untested until qa), and the
  release note `docs/release-notes/upcoming/<this item's folder>.md`.
- Entries that did not fire: README (no command, export or setting changes; `ScrollArea` is LeafPeek's own like `Dialog`),
  `examples/` (they draw no rows), CONTRIBUTING, AGENTS, recordings, game data, items.

## Still needs the Windows PC

The Windows parts are tested only by their pure unit tests: the alpha-1 floor taking presses over a scrolling card on real
Windows, whether Windows 11 ever gives the never-active controls window a `WM_MOUSEWHEEL`, and that its screen point matches
the drawing area's corner under the overlay's DPI handling. QA scenario 2 records the wheel in `docs/compatibility.md`.

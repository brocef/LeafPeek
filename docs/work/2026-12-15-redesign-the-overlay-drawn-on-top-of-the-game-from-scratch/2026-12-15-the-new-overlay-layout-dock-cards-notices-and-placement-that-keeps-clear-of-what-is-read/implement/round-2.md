# Implement round 2

Answers review round 1 (rejected). Every finding below was accepted by the orchestrator.

## Finding 1: a card slid onto a keep-out area at full strength

- `_fit` now refuses a column where the card's right edge would pass the picture's width. This covers the normal search,
  the "earlier column" path and the forced column hold, which all go through `_fit`.
- The no-room fallback is now a folded title bar (finding 2), drawn dimmed only when even that has no place.
- As a safety net, a card that still meets a keep-out area or another item where it is drawn is dimmed.
- Tests:
  - `test_a_wide_card_never_takes_a_column_too_narrow_for_it_at_the_picture_s_right_edge`: the reviewer's case (1024 × 768,
    columns 360, 300 and 180, then a 360-wide card). It failed before the fix: the card landed at x 664, over the second
    column's card.
  - The same test checks that `_fit` with `force=True` refuses that column.

## Finding 2: fold instead of dim (the orchestrator's decision)

- A card with no free place anywhere is folded to its title bar, which takes the first free place by the same rules.
- Only when the title bar has no place either is it drawn dimmed, folded, in its first slot.
- It unfolds once the open card has fitted for 3 seconds, so it does not fold and unfold with each picture.
- The player can unfold it from its title bar or chip. It is then placed open by the normal rules for the rest of the
  run, dimmed if there is still no room. That choice is not written to `overlay.json`. Folding it again is the player's own
  fold, which is kept.
- Its chip shows the folded dot. The dock's items are now made after placement, so the dot is right in the same drawing.
- Recorded in the spec's "Placement" rules, with the reason: dimmed cards at 150% were left over the status bar band and
  over each other, and a smaller line cap does not fix it.
- Test: `test_a_card_with_no_room_is_folded_and_the_player_can_still_unfold_it`.

### Criterion 1 at 150%

- **Passes at all three sizes**: 1366 × 768, 1280 × 720 and 1024 × 768. The `TOO_BIG` expected-failure marks are gone.
- At each size, the Debugger's and the Long plugin's cards are folded to their title bars.
- The test now also checks that every text lies on a surface, so a folded card really draws its title bar alone.
- Round 1's wording, which said the spec allowed all three cases to fail, is corrected there.
- The capability `apps/overlay` keeps a gap: at 150% beside an open inventory and player shop, one or two cards are
  folded.

## Finding 3: an open "N more" covered the band and the minimap's title

- A card with "N more" open is placed by its closed height, so it stays where it was clicked.
- Its lines are then cut to what fits below that place: down to the band or the first keep-out area or item under it.
  "Fewer ▴" stays while lines are still hidden.
- The 10,000-line cap is gone. `card_height` and `card_shapes` now take the cap as given.
- A dragged card with "N more" open shows the lines that fit down to the band, never fewer than 14.
- Test: `test_an_open_n_more_shows_the_lines_that_fit_below_where_the_card_is` (40 rows at 1280 × 720).

## Finding 4: the column-hold test passed without the hold

- New test: `test_a_card_held_in_its_column_moves_back_after_three_seconds_and_away_again_no_sooner_than_three_after`.
  - The neighbour is short from 1 s to 8 s, then tall again.
  - The card moves back at 7.0 s (the neighbour's held height drops at 4 s, then 3 s of fitting) and away at 10.0 s.
- With `_hold` replaced by "take the natural column", it fails: the moves come at 4.0 s and 8.0 s. Checked by a
  temporary test that patched `_hold`, then deleted.

## Finding 5: the 30 buttons through the screen

- New test: `test_the_30_plugin_buttons_are_shared_through_the_screen`. Two plugins of 25 buttons each, 5 to a row so
  every button lies within 14 lines: the first draws 25, the second 5 and 20 as text. Folding the first gives the second
  all 25. The title bars and the dock are still buttons.

### What the canvases actually allow

- Neither canvas has a maximum number of buttons.
  - The Mac makes one small window per button and adds more as needed (`platform/mac/overlay.py:403-416`).
  - Windows draws every button in one controls window (`platform/win/controls.py`), so it pays nothing per button.
- So the 30 is a cost budget on the Mac, not a limit a canvas enforces. LeafPeek's own buttons plus 30 cannot exceed
  anything, and the plugins' share is left at 30.
- Part 3's comment asked for "30 in all"; the spec chose to keep LeafPeek's own buttons outside the 30. With the three
  built-ins and a fourth plugin, LeafPeek's own are about 17 (the grip, 4 chips, Settings, Hide, a title bar and an "N more"
  per card, and the notices' button), so the Mac can show about 47 button windows, plus the settings window's. That is
  for the orchestrator to weigh; nothing was changed.

## Finding 7: small points

- Report expiry and the seconds-left text use the clock passed to `Screen`, not `time.monotonic`.
- `MARKS` takes ✕ and ! from `look.tone(...).mark`; the "i" stays LeafPeek's own.
- The view test's "edge missing" case now uses what the engine really makes: the last number, kept with `visible`
  false (`minimap_right` stays 172). A case with no edge ever read gives `None`.

## Records changed

- The spec: "Cards" (open "N more"), "Placement" (fold for want of room, narrow columns, the safety net), "Dimming", and
  the Final check answers on criterion 1.
- `docs/design.md` section 12.8, `docs/plugins.md`, and the release note: folding for want of room, and "N more".
- Capability `apps/overlay`: its description and its gap.

## Checks, run just now

- The touched test files (`test_overlay_layout.py`, `test_host.py`, `test_settings_window.py`,
  `test_settings_window_tools.py`, `test_debugger.py`, `test_run.py`, `test_host_settings.py`, `test_ui_parts_host.py`,
  `test_overlay.py`): 531 passed.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Full suite, `.venv/bin/pytest` at 0ccdc1b: **4004 passed, 62 skipped in 807.07 s**, exit 0.
- After it, `tests/test_overlay_layout.py` alone with the Windows twins below: 50 passed, 3 skipped (the twins, on the Mac).

## Windows twins of two Mac-only tests

- `test_the_widths_hold_with_the_windows_canvas_s_real_measure` and `test_the_worst_case_draws_in_under_10_ms_on_windows`
  (at screen scales 1 and 1.5) use a real `WinCanvas`'s measure, with real GDI. They run only on Windows.
- The Windows agent ran both checks by hand on this branch: the widths hold, and the worst case took 2.39 ms at scale 1 and
  2.38 ms at 1.5. The committed tests wait for the Windows agent's run.

# Implement, round 3: review 2's eight fixes

On the Windows PC, with the game closed throughout (the guard found no window of its class before every live run).

1. **A window gone during the walk.** `stacking.walk(start, step, exists)`: when `GetWindow` gives 0, `exists` (`IsWindow`, a
   question, already declared in `_system.py`) is asked about the window it was asked from. If that one has gone, the walk did
   not reach the top. Tests: a walk through a window that went is not complete, the same walk with it still there is; and in
   the canvas, a cover gone during the walk moves nothing.
2. **A walk cut short is logged** at info, once per canvas ("the windows above the game could not all be read ... said once").
   Test: three drawings with a loop above the game give one line.
3. **A topmost game.** The canvas reads the game's `GWL_EXSTYLE` (a question already allowed). `stacking.placement(is_covered,
   ref, game_topmost)` gives `Beneath(R, topmost=True)` over a topmost game, never `NotTopmost`, which would put ours beneath
   the game at every drawing. Tests: the pure placement, and the canvas placing controls beneath a topmost cover with no
   `HWND_NOTOPMOST` when the game is topmost.
   - **Not yet recorded: whether the real game's window is ever topmost.** The game was closed throughout this round.
     A scratch script that asks Windows only (the window list, class names, and `GetWindowLongPtrW(GWL_EXSTYLE)` of each window
     of the game's class, once a second) is ready. It runs the next time the owner says the game is open, in full screen and
     in a window, and its result goes in a comment on this item.
4. **The usual case, live**:
   `test_covered_by_an_ordinary_window_they_return_from_beneath_the_stand_in_to_directly_above_it`.
   - With the stand-in's ordinary cover shown, ours lie directly above the stand-in, not topmost.
   - They are then put at the bottom with `HWND_BOTTOM`, which changes only our own windows and leaves the order a click on
     the game leaves. At the next drawing they are directly above the stand-in again: placing beneath an ordinary `R` lifts
     them, from a program that is not in the foreground.
   - With the placement taken out of the canvas, the test fails.
5. **The unreachable `NotTopmost(None)` branch is gone.** `placement` gives `Topmost` when there is no reference (covered always
   has one), and `NotTopmost.handle` is required.
6. **Measured: `HWND_NOTOPMOST` before placing beneath an ordinary `R` is not needed.** Scratch probe, with LeafPeek's own
   windows only: our two windows made topmost, the stand-in's ordinary cover shown, then controls placed after the cover with
   nothing first. Three times out of three it returned 1, controls was no longer topmost, and it lay directly beneath the
   cover. So that step is dropped from both placements:
   - `Beneath(R)`: controls after `R`, drawing after controls.
   - `NotTopmost(R)`: controls after `R`, then `HWND_NOTOPMOST`, then drawing after controls.

   This also removes the moment the review noted, when controls lay above the covering window. The comment says what was
   measured.
7. **`in_place` checks topmost too.** `stacking.in_place(above, drawing, controls, controls_topmost, placed)` is true only
   when controls is topmost as the placement wants: not for `NotTopmost` and an ordinary `Beneath`, yes for a `Beneath` over a
   topmost game. The canvas reads its own controls window's style. Tests: the pure cases, and the canvas placing again when
   ours lie directly above the game but topmost.
8. **The spec.**
   - Criterion 4: the walk's three stops, none counted as reaching the top; `NotTopmost(R)` as built; `Beneath(R)` over a
     topmost game.
   - Decision 3: placing beneath an ordinary `R` makes ours ordinary (measured), `in_place` and topmost, the topmost game, and
     a walk cut short keeping the previous placement (logged once).
   - Design 5.3a gains the topmost game and the gone window.

## Checks

- **The whole suite**, in a hidden console of its own (TMPDIR unset, TEMP and TMP the user's own): 2051 passed, 247 skipped,
  in 4 minutes 18 seconds.
- **The live tests** (test_win_overlay with part 1's test_win_own_window), guard clear: 25 passed. Messages shared by both runs:
  own cover `0x007f`, `0xc0eb`; owned cover `0x007f`. Nothing was received only with the canvas, and nothing failing.
- **The overlay subset** (test_rules, test_platform_base, test_os_boundary, test_overlay, test_host, test_settings_window,
  test_mac_overlay and every test_win_*): 326 passed, 12 skipped.
- **check-rules**: exits 0.

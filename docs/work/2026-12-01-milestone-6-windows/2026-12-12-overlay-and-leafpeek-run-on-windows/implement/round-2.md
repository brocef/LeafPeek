# Implement, round 2: review 1's twenty fixes

On the Windows PC, with the game closed throughout (the guard found no window of its class before every live run). Each fix is
listed as review/round-1.md numbers it.

## Stacking

1. **A topmost cover.** Measured before changing anything, with windows of LeafPeek's own only (scratch probes, outside the
   repository):
   - `SetWindowPos(HWND_NOTOPMOST)` on a window that is already not topmost leaves it where it is, as the review says
     (Microsoft's documentation).
   - **`HWND_TOP`, the review's fix, does not work either.** From a program that is not in the foreground (LeafPeek never is),
     it is accepted (returns 1) but leaves a window that is not topmost where it was: the controls window put at the bottom
     stayed at the bottom (339 windows above it) after `HWND_TOP`.
   - `HWND_NOTOPMOST` given to a window that *is* topmost does move it, to the top of the windows that are not. From depth 11
     it went to depth 56, above the foreground window (a terminal, depth 59).

   So, as built: covered with a topmost `R`, controls is placed beneath `R` and then given `HWND_NOTOPMOST`. Beneath a topmost
   window ours become topmost, directly beneath it. Not topmost then puts them at the top of the windows that are not: above
   the game, even once a click raised it there, and never above `R` at any moment. Drawing goes after controls.
   - `stacking.NotTopmost` now carries `R` (`handle`). With no `R` (not reachable: covered needs a window above), they are made
     topmost, then not topmost.
   - `HWND_TOP` is not used, so `_act` does not allow it; design §2 lists exactly the "insert after" values `_act` allows.
   - The pure test (test_win_overlay_logic.py) checks the four placements: not topmost, beneath the cover, not topmost, drawing
     after controls.
   - The stand-in (`standin_window.py`) gains a topmost window of its own program (`top <x> <y> <w> <h>`, `untop`).
   - **The live test, and what it cannot do.** First tried: the stand-in raising itself with `HWND_TOP`, as a click raises the
     game. Windows accepted it and left the stand-in beneath ours, as above, and a test may not activate anything (activating
     would also change the foreground window, which every live test checks is unchanged). Also, other programs' windows (this
     terminal, the stand-in's own hidden IME window) lie above the stand-in. So the first window above it is never the topmost
     one, and the drawing takes the `Beneath` placement.

     So `test_beneath_a_topmost_window_they_lie_above_the_stand_in_and_return_there_from_beneath_it` does two things:
     - With the topmost window over part of the stand-in, ours lie directly above the stand-in, not topmost, and the topmost
       window lies above them.
     - Then, with `stacking.placement` fixed to `NotTopmost(top)` (the case the fix is for), ours are put at the bottom with
       `HWND_BOTTOM`, which changes only our own windows and leaves the order a click on the game leaves. At the next drawing
       they lie above the stand-in again, drawing beneath controls, not topmost, still beneath the topmost window. Hidden
       again, ours are topmost.
   - **Checked against broken versions.** With the old `HWND_NOTOPMOST` alone, and with the review's `HWND_TOP` in its place,
     ours stay at the bottom and the test fails. Without the last `HWND_NOTOPMOST`, ours stay topmost and it fails. With the
     fix it passes.
   - **On the real game**: its own hidden IME window most likely lies directly above it, as the stand-in's does. That window
     is `R` then, and is not topmost, so the `Beneath` placement is the usual one, and the topmost case arises only when the
     game has no such window. QA over the real game shows which.
2. **A gone reference, and a cut-short walk.**
   - `_stack` checks the result of placing controls beneath `R`. When Windows refuses it (`R` gone since the walk), nothing
     more is moved and it is logged at debug. The next drawing's walk finds ours out of place and places them again (pure test:
     refused, then placed at the next drawing).
   - `stacking.walk` now returns whether it reached the top. Its limit, or a window met twice, means it did not, and then
     `_stack` moves nothing: the placement before it is kept (pure tests for both).
3. **Hidden topmost windows.** `_read` reads `GWL_EXSTYLE` for every window above the game, so a hidden topmost window that is
   `R` is known to be topmost (pure test: it gives the `NotTopmost` placements, never a placement that would make ours topmost
   by accident).

## Window functions and the message loop

4. `UpdateLayeredWindow` is back in test_win_act_only's `CHANGING`, with `CreateWindowExW`. `_act` names each one it uses; the
   plain `UpdateLayeredWindow` is named nowhere.
5. `CreateWindowExW` goes through `_act` as "create", with no target, and is refused with a parent window. Design §2 lists the
   six functions `_act` covers, and `ReleaseCapture`, `PeekMessageW`, `TranslateMessage`, `DispatchMessageW` and
   `PostQuitMessage` as acting only on this thread's own capture and queue.
6. The game's handle is kept after each drawing (only `R` is forgotten), so `_act` refuses it at every later call (pure test).
7. **The message loop.**
   - `wait()` waits in Windows at most 50 ms at a time (`STEP`).
   - The loop that empties the queue stops at the deadline.
   - `_route` and the logging in `_procedure` let nothing escape into ctypes: the route catches everything; Ctrl+C is kept
     for `wait()`; a failing log call is swallowed (`_quietly`).
   - Pure tests: each wait ≤ 50 ms; endless messages do not hold `wait(0.1)`; a broken lookup, and a log that raises, both
     answer 0.
8. **Clean-up.**
   - `Surface` frees its drawing context and bitmap when selecting the bitmap fails (pure test with a refusing
     `SelectObject`).
   - At `close()`, a window Windows refuses to destroy is logged at warning.
   - A class Windows refuses to unregister is logged at warning. The class and its window procedure are then kept
     (`System.registered`), and the next canvas uses them instead of registering again (pure test).
9. **Painted rectangles.** `drawing.compare(old, kept, new, ...)` takes each old shape's rectangle as painted, kept per shape in
   the layer (`_Layer.rects`), and returns the new shapes' rectangles. Unchanged shapes keep theirs and are not measured.
   `changed()` remains for the tests that measure both. Test: a text that would measure wider now still gives its old painted
   area, and unchanged shapes are not measured.

## Stopping and starting

10. **A second request forces the stop.** `StopRequests.handle` goes through `base.handle_once`: the first signal puts back the
    system's default (`SIG_DFL`) for all of them, then calls the handler. A second Ctrl+C, `SIGTERM` or Ctrl+Break ends the
    program at once.
    - `tests/test_processes.py::test_a_second_stop_request_ends_the_program_at_once`, on the real system: a program that
      hangs after its first request is ended by the second, with a non-zero code.
    - Design 12.5 says it; the spec's decision 9 says what was built.
11. **A refused break-away.** Now logged at warning, saying the program ends with that job, if that job ends its programs.
    Design §5 and desktop.py's `_start` say the same. The fake-`Popen` test checks the warning.

## Tests

12. **An owned cover.** The stand-in takes `--owned`, which makes its cover owned by its main window. The message test is
    parametrized, and runs both ways. Both runs also show and hide the topmost window, so the new placement is in the message
    check too. Messages in both runs: own cover `0x007f`, `0xc0eb`; owned cover `0x007f`. Nothing received only with the
    canvas, and nothing failing.
13. **The OpenBLAS limit through `main()`.** `tests/test_cli_openblas.py::test_through_main_numpy_is_first_imported_after_the_setting`,
    in a fresh Python, notes the setting at the moment NumPy is first imported (a `sys.meta_path` watcher) and calls
    `leafpeek.cli.main([..., "--help"])`. For `run` and `record` it was `1`; for `info`, not set. NumPy was imported in each,
    so each case means something.
14. **The Mac test.** `Started`, the fake `Popen` in test_settings_window_tools.py, now gives what `processes().start` reads (pid,
    pipes, `wait`), and the expected call is the POSIX detached start: `cwd=None`, `env=None`, the three streams and
    `start_new_session=True`. It is Mac-only and could not run here.
15. **The detached control case.** The opener starts the "editor" detached, and a second program the ordinary way
    (`subprocess.Popen`, in its group or job). After `end_all()` the ordinary one ends and the editor runs on. The editor ends
    when the test writes a file it waits for, not after a 4-second sleep.

## Documents

16. **The wheel.** design 12.8 and the settings window's description say "on a Mac" for wheel turns, with the Windows
    exception.
17. **The tools/overlay gap.** It reads "On a Mac, no other LeafPeek program can take pictures at the same time."
18. **Design 5.3a's stacking.** Beneath the first window above the game; with a topmost one, beneath it and then not topmost;
    hidden windows' topmost read; a cut-short walk and a refused placement.
19. **Spec and plan.**
    - spec 260: a drag ends at the last position heard while held.
    - spec 305-310: the topmost placement as built.
    - spec 548: the list flag and the second request.
    - plan: `in_place` (planned as `order`), `UpdateLayeredWindowIndirect`, `CreateWindowExW` in `_act`, the `NotTopmost`
      order, and the list flag.
20. **recordings.md, "Using the results"**: the PowerShell form of `recording moments` for a task result.

## Checks

- **The whole suite**, in a hidden console of its own (TMPDIR unset, TEMP and TMP the user's own): 2045 passed, 246 skipped,
  in 4 minutes 16 seconds. OpenCV printed the same incomplete-PNG warning as in round 1.
- **The live tests** (test_win_overlay with part 1's test_win_own_window), guard clear: 24 passed, twice.
  - The message test's shared messages: own cover `0x007f`, `0xc0eb`; owned cover `0x007f` in one run, `0x007f`, `0xc0eb`
    in the other. As in round 1, `0xc0eb` is a registered message of the shell's, about newly shown windows.
- **test_processes** in its own console: 18 passed, 2 skipped (POSIX only).
- **The plan's subset**: 410 passed, 13 skipped.
- **check-rules**: exits 0.
- **For lp-mac to run on the Mac**: test_settings_window_tools (fix 14 could not run here), test_processes (the second stop
  request and the control case on POSIX), test_cli_openblas, and `tcw validate`.

**After the Mac's run of 5c47839**: two logic tests failed there with `AttributeError: module 'ctypes' has no attribute
'get_last_error'`, which exists only on Windows. The canvas now reads the last error through `System.last_error`
(`ctypes.get_last_error` in `windows_system()`, 0 in the fakes). test_win_overlay_logic.py has an autouse fixture that takes
ctypes' Windows-only names away, so the logic tests run on Windows as they would on a Mac. With one `ctypes.get_last_error`
put back, it failed here as on the Mac. Logic, stacking, act-only, drawing, platform-base and overlay tests: 107 passed; live
overlay tests: 14 passed; check-rules 0.

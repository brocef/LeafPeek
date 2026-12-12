---
verdict: rejected
judges: 1
---

# Review, round 1

Multi review of 66e7ea3 against main: an adversarial code reviewer (NOT DONE: one stacking defect, then test and document gaps)
and Codex, read-only (sandbox confirmed read-only, worktree unchanged; six areas with defects). Decided by the orchestrator, who
checked each finding against the code. Both found no way for the overlay to send the game anything, change its windows or open
its process. Mac suite at 66e7ea3 with the branch's own code: 2247 passed, 42 skipped, 1 failed (fix 14); check-rules 0; tcw
validate clean.

## Fixes (all belong to this change)

Stacking (needs a focused round 2 with a live run):
1. overlay.py:418-420, stacking.py, spec 306-308: with the game covered by a topmost window, SetWindowPos(HWND_NOTOPMOST) does
   nothing to a window that is already not topmost (Microsoft's documentation, quoted in implement/round-1.md). After the player
   clicks the game, the game rises above ours and stays there. Unless already in place, put controls at the top of the
   non-topmost windows with HWND_TOP (allow 0 in _act for exactly this, and say so in design §2), then drawing after controls.
   Add a stand-in command that shows a topmost cover, and a live test: topmost cover over the stand-in, the stand-in activates
   itself, a drawing, and ours lie directly above the stand-in. Correct the pure test at test_win_overlay_logic.py:277-281.
2. overlay.py:423-425 (Codex 4): the reference window can be gone by the time it is used, and the failure is ignored. Check
   the result, and leave in_place false so the next drawing places again. stacking.py:62-68, 93-95: a walk cut short by its limit
   or a repeat must not be read as "nothing covers the game"; keep the previous placement then.
3. Hidden topmost windows: _read reads "topmost" only for visible windows. Either read it for all, or make spec decision 3 say
   what the code does.

Window functions and the message loop:
4. test_win_act_only.py:11: put UpdateLayeredWindow back in CHANGING.
5. overlay.py:273 CreateWindowExW goes through _act as "create" (Codex 1). ReleaseCapture (467, 475, 523) acts only on our own
   thread: design §2 lists exactly the functions _act covers and names ReleaseCapture, PeekMessage, DispatchMessage and
   PostQuitMessage as our-thread-only (adversarial 7).
6. _act refuses the game's handle only during show(): keep the last game handle, so the guard holds at every call.
7. overlay.py:500-506 (Codex 3): the loop that empties the queue must stop at the deadline; the native wait goes in steps of at
   most 50 ms so the stop flag is seen soon. _route (225-229) and the logging in _procedure (441-442) must not let an error
   escape into ctypes.
8. overlay.py:129-130 (Codex 2): Surface cleans up its DC and bitmap if setting up fails. At shutdown keep the WNDPROC callback
   alive if the class could not be unregistered, and log failures.
9. drawing.py:222-225 (Codex 5): the old area of a shape comes from the rectangle it was actually painted in, kept per shape,
   not from measuring it again.

Stopping and starting:
10. A second Ctrl+C (or stop request) forces the stop: after the first, StopRequests puts back the system's default handling,
    so a hung leafpeek run can still be ended from its console, as before this change on the Mac. Test it; say it in design 12.5.
11. processes.py:129-135: when Windows refuses to break away, the "detached" program stays in the job LeafPeek itself was
    started in. Log it at warning, not info, and say in design §5 and desktop.py:56-57 that the program then ends with that
    job, if it ends. (The reader thread in desktop.py without a limit: not accepted, it is a daemon thread nothing waits on.)

Tests:
12. Owned cover (adversarial 3): run the message test a second time with the stand-in's cover owned by its main window.
13. test_cli_openblas.py: one case through leafpeek.cli.main([...]) showing NumPy is not imported before the variable is set.
14. test_settings_window_tools.py::test_report_issue_on_a_remote_overlay_writes_nothing_to_its_message_stream fails on the Mac
    every time: it expects Popen without start_new_session, which detached now adds. Update its expected call.
15. test_processes.py:251-268: add the control case (a second child started without detached, which end_all ends), and end the
    editor when the test makes a file it waits for, not after a 4-second sleep.

Documents:
16. The wheel: docs/capabilities/tools/settings-window/description.md and design.md:1512 say wheel turns never reach the game;
    add "on a Mac" and the Windows exception.
17. tools/overlay's gap "No other LeafPeek program can take pictures at the same time" is a Mac limit: say "On a Mac, ...".
18. design.md:422: ours lie beneath the first window above the game, and with a topmost cover at the top of the non-topmost
    windows (after fix 1).
19. spec.md:548 (stop.is_set), spec.md:260 (the drag ends at the last position), the plan's Event, UpdateLayeredWindow and
    order: make them say what was built.
20. docs/recordings.md "Using the results": add the Windows paths (.venv\Scripts\leafpeek).

## Not changed

- plugins/progression-tracker keeps "Mac only": it depends on reading the status bar, which part 4 checks on Windows (the level
  and job were not read there). Part 4 decides it.
- Adding the other window-changing and focus functions to check-rules belongs to the rules item.

## Next

Fixes 1-20 on the branch. Round 2 is a focused review of the stacking (1-3) with the live topmost-cover run, and a check that
the others landed.

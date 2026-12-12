# Implement round 1

Done on the Windows PC by the Windows session, on branch `windows-overlay-run` from main at d7f8d37, following the plan's steps.
Part 2 was already merged into main, so step 8 needs no merge of its own.

## The order of the steps, and the game

Step 1 starts with its guard. Asked at the start, part 1's own questions (`windows.top_level_windows()` with
`windows.window_class_of()` compared with `windows.GAME_CLASS`) found one window of the game's class: the game was open. So
step 1's script did not run, and nothing that makes windows ran.

Decided by the Mac session:
- **The order.** The stand-in program is written but not run. Steps 2, 3 and 4 are built while the game is open: they make no
  windows and do not depend on step 1's results. Step 1 runs once the game is closed, and its results are brought to the Mac
  session before step 5. If step 1 picks the fallback (one window per button), step 4's `controls.py` gains `windows_for`, as
  the plan allows; it is written so that this is easy to add.
- **Waiting for the game to close, (b).** A collection task cannot ask for it: a task's kind is only a recording or a capture;
  a Windows task is collected only through `leafpeek run` on Windows, which this part builds; and `tasks/events.jsonl` stays on
  each computer. So the Windows session checks every 2 minutes, in the background, whether a window of the game's class exists.
  It asks only the window list (part 1's first allowed way). While none is open, it runs whichever stand-in check is ready
  (step 1 first, then step 6's and step 7's stand-in tests), stopping if the game opens. The Mac session tells the owner that
  the overlay checks run by themselves whenever the game is closed.

## The stand-in program

`tests/platform_contract/standin_window.py`, as plan step 1 describes it, with ctypes only:
- a 1000 × 700 inside of one colour (`#996633`), class `LeafPeekStandIn`, with a title bar;
- a cover of class `LeafPeekStandInCover`, a second window of the same program;
- a window thread and a reader thread; commands handed over with `WM_APP` to its own main window;
- its own messages marked and left out of the log;
- placed away from the pointer at the start and at every `move` (`move` answers `pointer` and moves nothing when the pointer
  would be over it there);
- the commands of the plan, plus two:
  - `blink`, which changes a 20 × 20 square in its middle so that a picture of it changes. Windows sends a picture of a window
    only when it changes, and a timer would give it `WM_PAINT` messages that are not its own, a failing kind.
  - The first line it writes gives its main window's handle and its process number.
- It is per-monitor-v2 aware, so its sizes and places are physical pixels, like the overlay's.
- When its standard input closes without `quit`, it quits all the same.

## Step 2: opening a file or folder

- `leafpeek/platform/base.py`: `Started` and `Opener`.
- `leafpeek/platform/mac/desktop.py`: `MacOpener`.
- `leafpeek/platform/win/desktop.py`: `WinOpener`; `os.startfile` is looked up when called.
- `leafpeek/platform/__init__.py`: `opener(system=None)`.
- `leafpeek/desktop.py`:
  - asks `platform.opener(system)`; `system` is what `platform.system()` says, and None asks the platform layer itself, so
    desktop.py names no system;
  - `_start` turns its own OSError into `CouldNotStart`;
  - `sys`, `os`, `_startfile` and `_run` are gone.
  - It still starts programs with `subprocess.Popen` until step 8.
- `tests/test_desktop.py`:
  - the systems are named `"Darwin"`, `"Windows"` and `"Linux"`, and `os.startfile` is patched (with `raising=False`) where
    `desktop._startfile` was;
  - the test of a program that cannot be started now patches `subprocess.Popen`, so it goes through `_start` and
    `CouldNotStart`; its assertion is unchanged;
  - new: Notepad failing to start says that Notepad could not be started; Windows refusing a folder says it could not be
    opened; an opener returning None says nothing and starts no waiting thread.
- `tests/test_platform_base.py`: each system's opener, and None for Linux.
- `tests/test_os_boundary.py`: desktop.py's three entries are gone.

Windows: test_desktop, test_platform_base and test_os_boundary give 46 passed. test_settings_window_tools, test_settings_window
and test_rules give 41 passed, 1 skipped (the Mac's command for a web address). check-rules exits 0.

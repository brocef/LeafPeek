# Implement round 1

Branch `overlay-live`, in the worktree `.claude/worktrees/overlay-live`, on 2026-12-23. Nothing was run on Windows. No overlay, no LeafPeek and no share of a window was started on the Mac.

## What was done

| Step | Commit | |
|---|---|---|
| Spec and plan, after their review | `b703c079` | with those of the overlay beside the site |
| 1, the frame | `f5756198` | **under `leafpeek/platform/`, alone in its commit** |
| 2, what is shared, in the view | `69c0a9c0` | with the built worker and app |
| 3, where the overlay draws | `74e92738` | `leafpeek/host/placing.py` |
| 4, for Windows | `2072300c`, and `d870c062` | written, **not run** |
| 5, documents and records | `d870c062` | |
| 0, the measuring | the script is there | **waits until the owner says when** |

## Test results

On the Mac, just before this record was written:

- 1,168 Python tests near the change passed, 3 were skipped (they need Windows). Not the whole suite.
- The library's 763 tests and the local app's 14 passed. `check-rules` ended with 0, `tcw validate` found nothing.
- `tests/test_reader_page_in_browser.py` ran in a real browser with a canvas in the place of the game. It failed with the worker from before.

The new tests were seen failing first, but for those of the measuring script, which were run against four mistakes made on purpose afterwards. The tests of the placing were run against seven such mistakes. Each was found.
The new test for Windows was never run.

## What the plan or spec got wrong

- **The stand-in window has a title bar already.** The plan wanted to give it one. It got a form without a border instead, for the measuring alone.
- **A mark in the corner of its inside is not needed.** The inside's colour shows its edges by brightness.
- **Before the first picture** the rules would have complained of a share that had not begun. Nothing is said then.
- **The dock would have been twice as large on a Retina screen,** since the view's `scale` counts the picture's pixels. `bare` takes the screen's scale out of it.
- **A server of somebody's own** with `host-process --browser` and `leafpeek overlay` gets the dock alone, as no message carries the kind of share. It can write `share` into the view itself. `docs/displays.md` and the release note say so.
- **The share kit says `unknown`** where the browser said nothing, or something else. The log then has the same line as for nothing: "the browser did not say whether it shares a window".

## Records

Changed: `apps/overlay` (with a gap: in a window on Windows, seen with made windows only) and `apps/displays`. New: the term `frame/shared-surface`.

## For the Windows session

1. **At any time:** the whole suite on this branch.
2. **At any time when the game is closed.** It shows a window of 1000 × 700 for a moment:
   `$env:LEAFPEEK_LIVE="1"; .venv\Scripts\pytest -n 0 tests\platform_contract\test_win_overlay.py`. New in it is `test_a_browser_s_picture_of_the_window_puts_a_box_on_the_corner_of_its_inside_to_the_pixel` (criterion 11).
3. **Only when the owner says when, since it covers the whole screen for some minutes,** and with Node 24:
   `.venv\Scripts\python tests\platform_contract\measure_browser_picture.py --the-owner-said-now`, at a screen scaling of 100 %, 125 % and, where the monitor allows it, 150 %. The scaling is changed by hand in Windows' settings, and put
   back afterwards. Its rows go into the next round.
   - **All rows say "fits":** nothing more to do.
   - **A row in a window does not:** the numbers show which rectangle Chrome pictures. Then the spec's section 2 is corrected, and `win/windows.py` reads that one.

## Still open

- Until the measuring, it is an assumption that Chrome's picture of a window on Windows is the visible frame. If it is wrong, the overlay draws nothing on the game in a window, and says so. In full screen both are the whole screen.
- The kind of share is taken when the reading begins. If a browser lets the player change to another window during a share, only the size tells.
- The owner's test (`spec/qa-plan.md`) comes with the overlay beside the site.
- `2026-12-15-whole-screen-sharing-makes-a-card-move-…` can be closed with this item.

## Four mends after the review

- **The kind of share belongs to the picture that was read.** Each picture carries its own (`Observation.surface`), and the view takes the areas, the picture's size and the kind from one record. Before, the kind changed with the
  share, while the areas were still those of the share before. It holds for the reader in a page and for `browser-app`; `host-process --browser` still says `unknown`. Before the first picture the view now says `unknown`.
- **A wrong view does not end the overlay.** A mistake while the picture is placed is now shown as a text, as one in the drawing is. This also covers a wrong `picture`, which ended the overlay without `share` too.
- **At most 5 unknown kinds are logged and kept.** The value in the line was already cut at 40 characters.
- **`docs/displays.md`** says that a server which hands on a browser's pictures writes `share` itself. A view with `"unknown"` leaves the dock alone. One with no `share` at all is laid on the drawing area, as for an older host.

The new tests were seen failing first, but for the case of a wrong view without `share`, which was already told as a text. No built file had to be renewed.

**Still open:** a plugin that runs as a program answers a moment after each picture. For that moment after a change of share its old marks can still be in the view.

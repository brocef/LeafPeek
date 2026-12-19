# Implement round 1

Branch `name-noise`, worktree `.claude/worktrees/name-noise`. Merging into main is left to whoever moves the item on. **Not to be merged before** the
answer about Windows (below) and an independent review of commit 2c75891d.

## What was done

1. **f1cfa834, checks that can only refuse (names).** Each pixel beside a letter must have the brightness of the edge the game draws there, every other pixel
   the bar's, and the bar's tint must show. New: `tests/chrome_like.py`, which sends a picture as Chrome does, and `tests/test_browser_names.py`.
2. **b0f43651, column 0 by brightness, for the job.**
3. **2c75891d, the same for names, alone.** One condition in the code, and its tests.
4. **c76f4985, the documents.** They describe all three. If 2c75891d is left out, they have to say that the name stays unread on such a share.

All of it is in `_text_ink` and `_bar_shows` in `leafpeek/builtin/status_bar.py`, and only when the pictures come from a browser.

## Autonomous decisions

- **Choice A, steps 1 to 3** (the orchestrator, 2026-12-19). Codex advised B. Both positions, the reason, and a limit of that reason found afterwards are in
  the spec under "Decision".
- **The limit of 2.0 in brightness is kept** (the builder). Real pictures go up to 1.86, and the nearest cover that makes an "i" of an "l" is at 2.58 without
  added noise. A lower limit would refuse real pictures.

## Numbers

- **LeafPeek's own capture:** 7,028 recorded pictures, old code against new. Every status bar value and reason is the same. The name is read in 6,078.
- **The 51 pictures in `browser-check`:** 7 changed, all of share `20261205-210557`, only in job and name: refused before, read now.
- **Wrong names under 794,104 covers:** 19,091 before, 1,060 now. Refused before and wrong now: 311 (299 at normal size, 12 at double). By block start in the
  spec. The covers were chosen to leave a readable wrong name, so this is no rate for real play.
- **The first letter hidden from the left:** no wrong name or job.
- **Time to read one name:** 0.66 ms before, 0.67 ms now for the own capture, 0.69 to 0.70 ms from a browser. The job: 0.26 ms, and 0.27 ms now. Another agent
  was using the computer.

## Tests

- `test_status_bar`, `test_status_bar_recordings`, `test_browser_names`, `test_browser_like`, `test_browser_check`, `test_browser_cooldown`,
  `test_browser_gains`, `test_browser_recordings`, `test_browser_share`, `test_pointer_hand`, `test_one_pointer_finder`, `test_engine`, `test_state`: 711
  passed, 3 skipped (they need 240 pictures that are not in the data folder). The full suite was not run, as the orchestrator asked.
- `check-rules leafpeek/` exits 0.

**Seen failing before the code:** 8 cover tests and 8 greyer-cover tests (commit 1), 4 job tests (commit 2), 2 name tests and the real shares (commit 3).

**Broken on purpose in the final code or the commit's own:**

| What was broken | Tests that failed |
|---|---|
| the letters' edge not checked | 8: a cover from above or below ("nana") |
| the bar's tint not checked | 6: the last letters under a greyer cover ("han") |
| step 1 taken out | 7: names and jobs in plain view on odd starts, the job in a whole picture, the real shares |
| column 0 not judged at all | 4: something brighter or darker over the first column |

**Guards that passed before the change too,** so they were never seen failing: the pointer's hand, a name or job hidden from the left, a darker picture, names on
even starts, and the helper against the real shares.

## What the plan or spec got wrong

- **The spec said every wrong name left hides whole letters at the end.** Not so: one row hidden in an "l" can leave an "i". Found 4 times in 407,022 pictures
  aimed at such covers, all with half a step of added noise. The spec now says so.
- **The first measurement used `browser_like`,** which does not send what Chrome sends. The numbers in the spec are from the fitted model.
- **Two of the new tests proved nothing as first written:** the greyer cover was refused by an older check, and the fixture has no dark column beside the name,
  since its name is painted over. Both were corrected and then seen failing.
- The item had no request. It was written from the item's comments.

## Records changed

- `docs/capabilities/reading/status-bar/tcw-capability.yaml` (gaps), `docs/design.md` (6.2, 7.4, question 13, review history), `docs/compatibility.md`, and a
  release note.

## Open

- **Windows.** The edge beside a name was measured on the Mac only. Beside the job it is the same with Windows letters (180 of 180 pixels in two fixtures).
  The Windows session was asked and has not answered. If the edge differs there, names from Chrome on Windows that are read today would be refused, also at
  double size.
- **Few real pictures:** two shares at normal size, one character, one version of Chrome.
- **The QA plan is not posted,** since the builder may not comment. Its text is below.

## Text for a new item: the tests' browser pictures differ from Chrome's

Title: "The tests' browser pictures take a block's colour from both columns, but Chrome takes it from the left one"

> `tests/browser_like.py` gives each 2 x 2 block the average colour of its four pixels. Chrome on the Mac keeps the colour of the block's left column, its two
> rows averaged. Measured on the job's and name's areas of two real shares at normal size (`browser-check/20261205-210557` and `20261206-000030`): taking the
> left column is never more than 2 steps off, with about 90% of the pixels exact. Averaging both columns is up to 4 off, with 57% to 59% exact.
>
> It matters beside an edge between two colours: a share in which no job and no name was read looked like noise in the simulation, and was one column in
> Chrome's pictures. `tests/chrome_like.py` sends what Chrome sends. Find out whether the inventory, shop, cooldown and gain message tests, and the limits that
> were measured with `browser_like`, still hold with it, and whether one helper can replace the other. Only areas of the status bar were compared with
> real pictures so far.

## Text for the QA plan

> QA plan
>
> 1. Share the game from Chrome with a window 1366 wide and the interface at normal size. Expected: the job and the name are shown, and stay.
> 2. Move the mouse over the name, then open a window over part of it. Expected: the name is never another name.
> 3. Share again after moving the game window a little. Expected: the same as in 1.
>
> Needed: Chrome on the Mac and the game at 1366 x 768. Not tested: other browsers, and Chrome on Windows until the edge of the letters is checked there.

# Round 2

The findings of two code reviews (`review/round-1.md`) are mended, and 2560 × 1440 is added. The work is on the branch `before-play`, in the worktree `.claude/worktrees/agent-a94b32f90836e11b2`, with `main` merged in.

## What was done

1. **A page that went silent:** a new test goes silent without Show, and expects the whole dock.
2. **A level that does not read:** a new test shows that its badge alone means the game.
3. **A whole picture sent again** can now begin "before play". It is still no second picture of something else. The time between two new pictures counts as before, also when the same picture was sent again between them.
4. **The launcher's size and `MATCH`:** new tests with sizes that are not whole, and with marks 0.65 to 0.95 alike.
5. **Debug pictures:** until a window has shown its first status bar, nothing counts as a failure. No picture from that time may be saved, so a failure that counted would be noted as saved without one. What still does not read is saved 5 seconds after the first status bar. The old test that expected such a failure to be reported is replaced.
6. **Texts:** a recording that holds only times without a picture is made, which a test now shows. `docs/recordings.md` names the two other pictures that an automatic recording leaves out.
7. **Pictures not in colour, or not of whole bytes,** show no book, and the engine gives no values for them, as on `main`.
8. **From play to these screens:** measured on Windows. The spec says what was seen and what is assumed. No collection task is needed.

## 2560 × 1440

- The Windows session measured the places. They are a second row in the table, and the marks are enlarged once.
- Only the four pieces are compared and halved. The whole picture is halved only when the book is found in one of twice the size.
- `known_size` is now two questions: `book_known`, and `grid_known` for a reader whose places are those of 1366 × 768. The other item's plan and spec say so.
- `tasks/before-play-2560.yaml` is deleted.

| Picture | Looking for the book |
|---|---|
| 1366 × 768 | 0.04 ms |
| 2560 × 1440 | 0.08 ms |
| 1366 × 768 doubled | 0.05 ms, and 0.24 ms when the book is found |

In every fourth picture of the Mac's recordings at 2560 × 1440 (496, none with the book) the best single mark was 0.599.

## Tests

- **Each change of behaviour** had a test that failed first. For the tests that were only missing, the rule was broken in a copy, and each new test failed there.
- **The full suite once, on the Mac, at 069dc672:** 16,617 passed, 216 skipped; then the timing tests, 146 passed, 2 skipped. After it only records changed.
- **`npm test`:** 1,145 and 14 passed. It ran before 2560 × 1440 was added; nothing under `web/` changed after it.
- **`check-rules` and `tcw validate`:** no findings.

## Not verified

- This round was not run on Windows. There is no picture of the book at 2560 × 1440 on the Mac: the tests enlarge the one at 1366 × 768.
- Untested at 2560 × 1440: the login screen itself, and a browser's picture.
- Leaving play for the login itself was never recorded.

## What the plan or spec got wrong

- The table said that a picture sent again counts only for the game. It can be the first whole one.
- Only the missing status bar was left out before the first status bar, and any other failure was noted as saved without a picture.
- `known_size` would have told the channel's reader that it knows 2560 × 1440, where only the book is known.

## Records changed

The limits of the capability `apps/overlay`, and the design, compatibility, privacy, recordings, README and release note.

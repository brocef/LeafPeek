# Implement, round 1

Branch `browser-reader`, worktree `.claude/worktrees/browser-reader`, with the branch `reader-pack` (fc802acc) merged into it. No earlier rejection. The findings of a review of the code at 5408b686 are mended here too.

**For a person to look at before the merge:** commit 3b1c39e5 changes `tools/reader-packages.json`, the list of what the reader's files hold. It adds one file name, `worker.js`, under LeafPeek itself. No package or version changed. Nothing under `leafpeek/platform/` and
nothing in the share kit changed.

## What was done

1. **A shop visit's end** counts pictures as well as seconds (`visits.py`).
2. **Python's side,** `leafpeek/host/in_browser.py`. The host is made in one place there, and the log's lines go to the console in one place.
3. **The worker and the page's side,** `web/library/src/reader/`, with the entry `@leafpeek/web/reader`.
4. **`worker.js`,** built into one committed file, and packed by `tools/build_reader.py`.
5. **The small page,** `web/local-app/reader/`, and `tools/reader_page.py`, which gives it out.
6. **Documents and records:** `docs/displays.md`, `docs/design.md`, `docs/browser-reader.md`, `CONTRIBUTING.md`, the release note; the capabilities `apps/reader-in-browser` (new, partial), `apps/drive-host` and `tools/browser-reader-files`; the term `browser-reader`.

## The review's findings

All eight were right.

| | Finding | Mend |
|---|---|---|
| 1 | Old pictures after a slow reading, and at the start | After each look the reader rests for half that look's own time, and a quarter of a second after loading. The pictures that waited arrive meanwhile. |
| 2 | Looks at the last picture again counted in the usual time | Left out. The usual time now only tells whether the computer is slow. |
| 3 | A share that could not be handed over was not stopped | It is stopped, and another one can be read. |
| 4 | A click got no answer when Python broke over it | It gets the error as its answer. |
| 5 | An error in reading never reached the page | `in_browser.py` asks the engine for the error of the picture it just read. The engine itself did not change. |
| 6 | A click after a long reading reported the pictures as stopped | `DrivenHost.step(look=False)` handles messages without looking for a picture. |
| 7 | The build's configuration was not in the checksums | It is. `npm run build:app` now builds the worker first, so one command is enough. |
| 8 | Code that no test needed | Tests added. Two lines were needless and went: `most_waiting=1`, and the second copy of the chosen pace. |

## Test results

At 3310ea46, with the Mac's load between 90 and 185:

- 11 Python test files, among them both tests in headless Chromium and the comparison of browser and desktop: 164 passed, none skipped.
- `npm test`: 679 of 680 library tests and 14 local app tests passed. **One failed:** "asks again for what is still missing, at most once a minute" (`item-icons.test.tsx`) ran past its limit of 5 seconds, and again when run alone, at 5.1 seconds. The file did not change here, and it
  passed at 5408b686. It has to be run again on a quiet Mac.
- `npm run check:next`, `check-rules leafpeek/` and `tcw validate`: passed.
- For the shop visits, on 2d74032b and 85cf8be2: the tests of Market Analyzer, player shops and the pace, 2323 passed, 79 skipped; `test_same_drawings.py`, whose expectation at 1 picture a second changed with the rule, 6 passed.
- The full suite was not run, and nothing on Windows.

**New tests seen failing:** ten of the review's failed on the old code. Each other line that they guard was taken out or broken once, and a test failed each time. The rest were tried with deliberate breaks as they were written.

## Shop visits: the same end as before

- **My comparison** of the old and the new rule over 4,000 made-up plays at each pace, about 13,000 ended visits each: at 2, 3, 4 and 5 pictures a second every visit began and ended at the same moment, also with one picture in 20 lost. At 1 a second all were the same too,
  and with lost pictures 289 of 4,000 plays differed.
- **The reviewer's numbers,** from 3,000 plays: at 2, 4 and 5 a second a closed shop's visit ends after 2.0 s, as before. At 1 a second it ends after 2.1 s in place of 2.4, and at 0.5 after 4.2 in place of 2.1. There, one picture without the shop no longer splits it.

## Measurement: still to come

Criterion 7 is **open**. The run over 14,400 kept pictures was stopped after 3,600, since the Mac was overloaded, and the code changed since. It is made again when the Mac is quiet. What the stopped run showed, on the code before the mends:

- Ready after 1.7 seconds, the first look finished after 1.9.
- 60 to 83 ms in the median for a picture, 95 of 100 under 188, at a load of 27 to 67.
- Python's memory: 217 MB, then 261 MB from picture 2,700 to 3,600. That says nothing yet of its growth over two hours.

## What the plan or spec got wrong

- **The pace** by a median of the last 5 gave old pictures after one slow reading. The spec now has the rest after each look.
- **"One picture throws"** did not think of errors that the engine catches.
- **The map's name** stands on no page of the library, so the strip lists what an overlay would write on the game.
- `record-worker.mjs` was not needed: the build's configuration writes the checksums. `web/library/test/reader/pace.test.ts` was not written: the loop's tests cover the pace.
- `capabilities.yaml` had short names, which `tcw validate` refused.

## To decide

**Five errors in a row end the reader,** as the spec says, now also errors in LeafPeek's own reading. A fault that one screen of the game sets off would so end the reader within about 3 seconds, and what is not saved is lost. The desktop goes on in that case. Until saving is there, it
may be better to only show the problem.

## Not checked

- A real share with the game, in front and hidden: the QA plan, by the owner.
- A site's image that makes these files where there is no Git has to be handed `web/library/reader/worker.js` too (`docs/browser-reader.md`). Nothing does so yet.

---
verdict: accepted
judges: 1
---
# Review, round 1

The criteria were checked by an agent that did not build the change, on 4d4361793 on a Mac. It ran `cargo dev test picture reader market screen overlay web dev` (723 passed, 0 failed, 11 left out), the reader's 487 web tests, and `tests/browser/pixels.test.mjs` in a real browser (passed). The verdict is the orchestrating session's, from that report and from implement round 1.

| Criterion | Result | Evidence |
|---|---|---|
| 1. The same colours as the canvas | met | `tests/browser/pixels.test.mjs`; the tests in `rust/picture/src/video.rs`. For the graphics chip the raw results of 30 December: off by 1 at most, in 0.031 % of the pixels. Read again, not repeated |
| 2. Every row of the table of ways | met | `pixels.test.ts`, `reading.test.ts` |
| 3. Each frame is closed exactly once | met | `reading.test.ts`, "while the browser still copies a picture" and "errors and the end" |
| 4. The same readings, and a planted fault is told | met | Raw results: 13,876 pictures, none different; the fault showed in 329 of 671. Not repeated |
| 5. The answer books are unchanged | met | The whole runs on 230ad1469, on a Mac and on Windows |
| 6. A third less time | met | 13.2 ms before, 4.7 after, the middle of three rounds. Not repeated |
| 7. 400 MB less after five minutes | met | 488 and 478 MB less. Not repeated |

- **Criteria 6 and 7 were measured before the last changes.** That does not matter: the frames they speak of still go by `copy`, for which nothing changed.
- **Records:** none is declared, and none had to change, since a player sees the same values. `docs/design.md`, `docs/browser-reader.md` and the release note describe the change.
- **Windows** was measured by the owner on 30 December with the measuring page (comment 20261231T024138Z.md). The format that came is one that the program knows.

**What no test can show, and qa has to:** a real share of the game with this version, on a Mac and on Windows, with the way that the browser's console names. The colour test cannot run on the Windows PC, where clang is missing. The program compares its colours with the canvas by itself and falls back to it, so a misfit there would cost time and not give wrong values. This has to happen before a release.

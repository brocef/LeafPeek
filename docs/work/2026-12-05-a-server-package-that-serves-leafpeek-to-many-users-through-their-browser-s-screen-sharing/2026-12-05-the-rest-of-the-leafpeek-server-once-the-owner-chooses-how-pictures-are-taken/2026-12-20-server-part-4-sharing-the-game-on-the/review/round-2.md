---
verdict: accepted
judges: 2
---

# Review round 2

23 December 2026. The orchestrating session wrote this round. It answers the second round of building; the first was no whole and had no review of its own.

## Who reviewed

| What | By | Result |
|---|---|---|
| 4e9102d2, the first half | A code reviewer that did not write it | Three faults in `sharing.ts`, all mended by 2bc86fac |
| 4e9102d2, the first half | Codex (read-only) | No defect that holds, for the reasons below |
| 2d9a66bb, the reader's part (`checking`, `begin`, `lines`, `map`) | Codex, the local model, and the orchestrating session | No defect |
| 31646245, the pages, and every mend | The orchestrating session | Sound |

The local model was left out after that: the owner is repairing it, and said so on this day.

**The three faults, each with a test that was seen failing**
- Start stayed on while another window was being chosen, which was then read without a check.
- Stop in that same moment ended only the old share.
- A picture that could not be read counted as seen, with the values of the window before.

**Not taken from Codex**
- **"Share again" reads a window without a check.** The spec wants that: the plugins run already.
- **A reader that fails leaves the share going.** The reader stops its share itself.
- **No chooser opens when the reader cannot be made.** There would be nothing to read the window with.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, bbdfa477 | The 18 browser tests of sharing, with the real reader | all passed, none skipped |
| Mac, bbdfa477 | 12 faults built in on purpose, for criteria 2, 5, 8 and 9 | a test noticed each |
| Mac, 969fea6d, the joined branch | `npm test` at the root | 712 passed |
| Mac, 969fea6d | All Python tests | 12,496 passed, 157 skipped; 141 timing tests passed |
| Mac, 969fea6d | The web app: plain, build, database, browser | 468, 94, 257 and 60 passed |
| Mac, 969fea6d | The web app's containers | 59 passed, 1 failed: Docker's cache gave the image the made-up reader of an earlier test, as on `main`. Mended by 22e8bc8c: all 39 tests of that file and the 19 of the two others pass |
| Windows, c01fa250 | The web app: plain, build, database, browser | 460, 50, 254 and 59 passed; the command's tests are skipped there |
| Windows, c01fa250 | All Python tests | 12,157 passed, 480 skipped; 139 timing tests passed |

## Still to come

- **The real game,** by the owner. Until then only made pictures were shared.
- **Not tested in a browser:** Stop while one window takes the place of another (a plain test covers it), and leaving by Back or by closing the tab.
- **Before the site opens to players:** the built-in error page of Next.js shows without its styles.

# Implement, round 2: the card, the strip and leaving

Step 6 of the plan, and the end of step 5. Step 1 came with the branch `reader-check`, merged here (2d9afc26). Step 7, the browser tests with the real reader, and
step 8, the documents and capability records, came with the branch `reader-browser-tests` (bbdfa477) and were joined with this one on `official-site`. It answers no rejection.

Branch `share-the-game`, worktree `.claude/worktrees/share-the-game`.

## What was done

1. **Step 6** (31646245). `ShareCard.tsx`, `ShareStrip.tsx`, and `SaveLog.tsx`, which both use. `Shell.tsx` makes the one `Sharing` with the real reader and the real chooser. `Profile.tsx` says
   that signing out ends the reading. `not-shared.ts` is gone.
2. **Step 5's end** (the same commit). In the check a value counts only when it is of the newest picture. The view keeps each value with its age, so an old map's name would otherwise have stood there as seen.
3. **Mends from the review of `sharing.ts`** (6a7b18e1 and the commit "three mends from the review"), each with a plain test seen failing without it:
   - Start is off while the chooser for another window is open. Else a player could press it for the old window, and the new one would be read without a check.
   - Stop, or leaving the page, while another window takes the old one's place ends both. Before, the new window was read all the same.
   - A picture that could not be read does not count as one in which the game was seen, since the view beside it can be of the window before.
   - The check says that a picture could not be read, as the strip does. The spec names the strip alone for this.

**The documents** of step 8 were written on this branch (abeec3bc) and on `reader-browser-tests`. That branch joins the two, and its text counts.

## Results, 2026-12-23

| Command | Result |
|---|---|
| `npm test` at the root | 698 + 14 passed |
| the app's plain tests; the type check | 401 passed, with the mends; passed |
| four files of the app's browser tests: pages, policy, versions, without-server | 31 passed |
| two files of its database tests: pages, name-off | 16 passed |
| `test_official_web_app_apart.py` and the tests of documents | 18 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

- **`share.test.ts` of `reader-browser-tests`** (as of 6f68c0eb) was run against 31646245's files on a build, without committing it: 17 of 18 passed. The other one, about the saved log, saves the log before
  the third plugin has started. That was a fault of the test, and its author mended it. With all mends, and the test as of cff2f2ab,
  all 18 passed.
- **The rule about a value's age** was taken away once, and `sharing.test.ts` failed.
- **The card, the check, the strip and the profile were looked at** in pictures of the test browser, 1280 × 860.

**Not run:** the whole of `test:full`, `test:container`, and the Python suite. They are left for the one full run before the merge. **Not tried:** Windows, a narrow window, and a real share, which only the owner starts.

## What is left

- Merge `reader-browser-tests`.
- The Docker image holds no reader. The spec says that this needs an item of its own.

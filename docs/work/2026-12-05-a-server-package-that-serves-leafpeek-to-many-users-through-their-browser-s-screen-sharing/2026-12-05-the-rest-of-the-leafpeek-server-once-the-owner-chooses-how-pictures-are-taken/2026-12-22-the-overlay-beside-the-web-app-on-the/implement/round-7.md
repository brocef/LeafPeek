# Implement round 7: the site, after two reviews

Branch `overlay-site`, on 2026-12-25, with main `5c32847f` merged in. Not merged into main, and not online. `leafpeek/host/page_link.py`, `web/library/` and the list of packages are unchanged.

## The findings

Each was checked against the code first. All held.

| | Finding | What was done |
|---|---|---|
| 1 | A tab that does not read could take the overlay from the one that does | By the key the button stands there only while the page reads, and `connect()` does nothing otherwise. A new code works at any time. The strip's line, which leads to that page, also comes only while the page reads |
| 2 | A code hid a connection that works | The page goes on saying "Joined". **Not now** puts a code away, one that waits too |
| 3 | The code was dropped without a word while the sign-in is away | Both pages say to open the address once more later (`app/OverlayWaits.tsx`) |
| 4 | Wrong advice at the end of a first joining | "Joined. Another tab or browser has the overlay now, so you can close this one.", and second to share here. A page that reads says what it said before |
| 5 | The pressed button went away | It stays with `aria-disabled`. When a pressed button goes in the end, the keyboard's place is at the part's title |
| 6 | No way to give up the overlay alone | **Forget the overlay.** The privacy notice names it |
| 7 | A new window does not know `leafpeek` | See the decision below |
| 8 | "Start the overlay" while it runs already | "If the overlay runs already, close it first: press Ctrl+C where you started it." |
| 9 | The update lines left out stopping and starting | Said before the lines |
| 10 | Records did not agree | Untested everywhere, with a row for the Mac. Two records no longer say that there is no overlay |
| 11 | No test for the key's sentence | In `test/database/privacy.test.ts`, on a copy and on the official site, with each way to delete the key |
| 12 | "Every page" in `app/early.ts` | Each page that `app/layout.tsx` draws |

## Autonomous decisions

- **The page's line names the program by its place,** `.venv\Scripts\leafpeek` or `.venv/bin/leafpeek`, and says in which folder. So nothing has to be typed first. The other way, a line that activates the environment, fails where PowerShell refuses to
  run scripts, and the README already names this way out. A test compares the line with the README.
- **The words for an overlay that runs already have one rule, to close it.** The printed address would help only while its code is unused and younger than 10 minutes, and an overlay that was started with a key has printed none.
- **The line wraps.** With the program's place it was longer than its box, and `--join` was cut off. It breaks only between words, so that nobody types `-- join`.

## Seen failing

- 15 mends were taken out one at a time, and `test/plain/overlay.test.ts` failed each time.
- The new browser tests, and the notice's new sentence, failed on the build from before the mends. The checks of the line failed on the builds before them: its width, and `--join` in one piece.
- The key's sentence was taken out of a build, and both tests of the notice failed.

## Test results

On the Mac, on the last code of the site:

- `npm test`: 939 tests passed, and the type check.
- `npm run build`, and then `npm run test:full`: 102, 473 and 129 tests passed.
- `check-rules` ended with 0, `tcw validate` found nothing.
- 91 Python tests near the change passed, and 7 were skipped, since the package `websockets` is not in the main tree's `.venv`.

## Open

- As after round 6: the day at the top of the privacy notice, and all that only the owner can try. The site was still not tried with LeafPeek's own overlay program.
- The record `official-web-app/plugin-pages` still says that settings and what the plugins gathered are gone when the page is closed. The privacy notice says that they are kept. This was not touched here.

## Mends after a third review

It looked at this round alone. Each has a test that failed before.

- "Forget the overlay" while a code was connecting: the code brought a new key right after. It is put away first now. A code that waits for the press stays.
- The printed address opened again in a browser that knows the overlay: the page asked for `--join`. It says now that the code did not work, and that the two connect by themselves.
- The focus could go to the part's title long after the press. It stays now with whoever has clicked elsewhere meanwhile.

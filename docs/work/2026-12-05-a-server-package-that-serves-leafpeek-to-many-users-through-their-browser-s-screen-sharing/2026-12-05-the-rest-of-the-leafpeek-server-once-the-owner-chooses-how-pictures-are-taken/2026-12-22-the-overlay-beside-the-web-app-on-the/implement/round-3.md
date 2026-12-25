# Implement round 3: the page's end of the connection

Branch `overlay-page`, in the worktree `.claude/worktrees/overlay-page`, on 2026-12-24, on top of `8c1c5a16`. **Steps 3 and 4 of the plan.** Not merged. Nothing was run on Windows.
`leafpeek/host/page_link.py` is unchanged, and no fault was found in it.

## What was done

| Step | Commit | |
|---|---|---|
| 3, the page's end | `eb47e452` | `web/library/src/overlay/` with the export `@leafpeek/web/overlay`; `docs/displays.md` ("The page's end") and `docs/design.md` (12.5) |
| 4, both ends in a real browser | `1a77aa01` | `tests/test_overlay_page_in_browser.py`, `tests/overlay_link/page.html`, a line in `CONTRIBUTING.md` |
| The last two gaps in the tests, the plan, this record | the commit after them | |

## What the page sends, and when

- **Before the overlay has proved itself:** its greeting, which holds the connection's number, the word `code` or `key`, and random bytes.
- **After it:** its own proof. Then, for each new look at the game, the view if what the overlay draws has changed, else `same`. `nothing` once when no game is shared.
- **Not sent:** a view that the overlay would pass over, one over 1 MB, and any view while over 1 MB still waits to be sent.
- **The connection ends** with the page, at `end()`, and when another page has the overlay. At the end of a share the page says `nothing`, and the connection stays, as the spec's section 5 says.

## What a player is told

The sentences are `SAYS` in `link.ts`.

| | `why` | |
|---|---|---|
| Allow | none: joined | |
| Block | `blocked` | where in the browser it is changed, then press again |
| X | `unanswered` | check that the overlay runs, press again, choose Allow |
| Wrong code, or another program | `stranger` | close the overlay and start it with `--join` |
| Closed program | `unanswered`, or `none` once the browser has allowed it; `lost` when it closes while joined | |

## What the plan or spec got wrong

- **X and a closed program look the same to a page.** The browser asks only once something answers at the port (section 3.1.1 of the browsers' specification, https://wicg.github.io/local-network-access/). Tried in Chromium without a window, with a page that counted as
  public: with nobody at the port and with a program there, the page got 1006 and "prompt" both times. That program got a connection and not one byte.
- **"No timer of its own"** would have left the page at "connecting" for ever before a program that says nothing.
- **The permission and taking the code out of the address** were planned for the site. They are in the library now, so that every page gets them right. The plan is corrected.

## Autonomous decisions

- **Only the port can be chosen,** not the address, so no mistake of a page can send anything to another computer.
- **The page gives up what has not joined 5 seconds after the connection opened.** The time in which the player reads the browser's question does not count.
- **A look never brings up the browser's question.** Without a press the page tries only when the browser has allowed it, or has let it through before.
- **A code is tried only at a press,** never again by itself.
- **The last link that connects ends the one before it on the same page.** So a new code can end a connection that works, also when the code turns out to be wrong.
- **The text size is taken back at the end of every joined connection,** also when the overlay has done so itself. Saying it twice changes nothing.
- **A joined page sends no view until the next look,** since an old one is no sign that the game is still read.
- **No release note yet,** since no player sees anything of it before step 5.

## Tests

- 65 new tests of the library and 2 with a real browser. In the last run `npm test` passed with 1,055 and 14 tests, and 310 Python tests near the change passed. `check:next`, `build:app`, `check-rules` and `tcw validate` ended without an error. The whole Python suite was not run.
- **Seen failing:** the code was written beside its tests, so most passed at their first run. Then 105 rules were broken in a copy, one at a time. At first 19 of 108 were not noticed: redundant checks were taken out, and tests added. Now each of the 105 is noticed.
- The test with the browser passed 50 times in a row, after a fault of its own page was mended (its reports could arrive in another order).

## Open

- **Block was not tried here in a real browser,** only with a made-up answer of the browser. The measurements of 24 December show it, and step 5 can try it with Playwright.
- **The words for the browser's settings** ("Open the site's settings beside the address") were not checked against Chrome's and Edge's menus.
- **For step 5:** the button, the key's place, `lastLook()` in `sharing.ts`, the policy, the line with `--join`, and calling `connect()` when a page that was replaced shares anew.
- **On Windows:** the new browser test.

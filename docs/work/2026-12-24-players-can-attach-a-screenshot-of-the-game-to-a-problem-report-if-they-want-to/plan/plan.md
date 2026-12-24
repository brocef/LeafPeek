# Plan: a picture of the game with a problem report

Each step can be merged by itself, and the tests pass after it. Each new test is seen failing once without what it tests. "The app" is `official-web-app/`.

**Between step 4 and step 6 no version goes online.** From step 4 on the server would take a picture, and only step 6 brings the notice that says so.

**No step touches** `web/library/src/share/`, `leafpeek/platform/`, a merged migration file or a list of packages.

## Steps

**Step 1: which rectangles may be shown** (Python alone). This is the part that keeps names in, so it comes first.

- **New `leafpeek/host/showable.py`:** for each of the four panels of the spec's section 2 its shown and its hidden rectangles, in pixels of the interface; the names of those that are left to the player (`descriptions`, `gain_messages`, `minimap`); and one function
  that takes the choice, the areas of the picture, its scale and its size, and gives the size of the result with the rectangles to copy and to cover, in whole pixels, cut at the picture's edge.
- **The rectangles are measured first,** on the owner's captures in `~/LeafPeekData/browser-check/player-shops-20261219-*` (read only): where the shop's window ends on the right, how high the status bar's strip is, and how far the name's box reaches. The comment beside each says on what.
- **`leafpeek/host/in_browser.py`:** `showable(choice)` answers with JSON text for the last picture, or null when `_last` is None. Areas and picture are of the same look.
- **New `tests/test_showable.py`:** criteria 2 (the rectangles laid on made-up pictures, exact and through `tests/chrome_like.py`), 3 (the owner's captures through `tests/owner_pictures.py`, skipped where they are absent) and 4 (over `BUILT_IN_EXTENSIONS`).
  **`tests/test_in_browser.py`:** the answer after a picture, after the same again, after a refused one, and after the share.

**Step 2: a page can ask the reader for a picture** (the web library)

- **`web/library/src/reader/messages.ts`:** to the reader `picture` (number, choice, seconds) and `no_picture` (number); from it `picture` (number; the pixels, their width and height, and whether the panel was found; or why there is none: `cancelled`, `share over`, `none`).
- **`reading.ts`:** the countdown. It notes the due moment, sets one timer for it, and looks at the clock in `wake()` as well. When due: the newest waiting picture is read whatever the pace, then the core is asked. `over()`, `halt()` and `no_picture` end it. `Core` gets `cut(choice)`.
- **`worker.ts`:** `cut` asks Python for the rectangles, fills a canvas with one colour, copies the shown rectangles out of the canvas that holds the last picture, and covers the hidden ones last. The pixels are handed over, not copied. For "Something else" the whole picture is copied and the hidden ones are covered.
- **`reader.ts`:** `takePicture({ of, after, signal })`. It is settled with the pixels or with why there are none, also when the reader fails or ends, and 10 seconds after the due moment at the latest. **`index.ts`** exports it with its types.
- **Tests:** `web/library/test/reader/reading.test.ts` (criteria 5 and 6, with the clock of the test, and that no other message holds pixels), `reader.test.ts`; `tests/test_reader_in_browser.py` (criterion 2 with real pixels in Chromium, where a canvas stands for the game).
- **Then** `npm run build:app` at the root, and commit what it writes. `docs/displays.md`: the function, in the table and with a sentence that a page that sends the picture must say so.

**Step 3: the PNG, the table, and what is asked of it** (the app; no address yet)

- **New `shared/png.ts`:** `readPicture(bytes)` gives width, height and the bytes written anew, or undefined. It walks the parts with their check sums, and unpacks the data with Node's `zlib`, never further than the size allows. It imports nothing but Node. **New `test/plain/png.test.ts`:** the picture's part of criteria 12 and 13, with files made in the test.
- **`shared/feedback.ts`:** the limits of the spec's section 5 and the 28 days.
- **New `database/migrations/0005-feedback-pictures.sql`,** or the next free number; `NUMBER` in `shared/database.ts`. The column is stored without Postgres's own packing (`set storage external`), since a PNG is packed already.
- **New `shared/picture-store.ts`:** save, drop one, drop the old ones, read one, and how much is kept. Saving goes as `saveFeedback` does: one connection, "read committed", the same three limits of time, and behind the same lock each count is a statement of its own. If 2 seconds are too short for the largest picture through the pooler, this transaction alone gets more, and the reason is written down.
- **`shared/feedback-store.ts`:** `setState` drops the picture with `done` and `declined` in the same statement; `feedbackOf` also gives the id and whether there is a picture; `oneFeedback` gives the picture's size and day.
- **Tests:** new `test/database/picture-store.test.ts` (criteria 14 and 15, with times set in the rows); `supabase-postgres.test.ts` (16, and the account's deletion); `kept.test.ts` there gets the new table in its list, which names the notice.

**Step 4: the addresses**

- **New `app/feedback/picture/route.ts` and `app/feedback/picture/delete/route.ts`.** The first reads account and report from the headers `leafpeek-account` and `leafpeek-report`, and looks at origin, type, length and sign-in before the body. `app/feedback/answer.ts` keeps what both kinds share.
- **`app/only-ours.ts`:** the larger length for `POST /feedback/picture` alone. **`app/health/route.ts`:** drops the old pictures, and 503 as today when the database is away.
- **`vercel.json`:** a daily schedule for `/health` with `GET`. Look up its present form in Vercel's documentation: "Cron Jobs" are called old there.
- **`scripts/site/firewall.ts`:** the third case of `Bodies`. **`docs/official-site.md`:** the rule word for word, and the commands with which the operator changes it.
- **Tests:** new `test/database/feedback-picture.test.ts` with the built app (criteria 12, 13, 14, 18); `attack.test.ts` (`ROUTES`); `test/plain/only-ours.test.ts` and `firewall.test.ts` (the length at this address and at others). The project `database` runs whole after this step.

**Step 5: the operator's command**

- **`scripts/site/feedback.ts`:** `picture <id>`, the line in `show`, the file's deletion with `set`, and the look for old ones at each call. The folder is given as an argument, so a test uses its own. The file is made anew with rights for its owner alone, and one that is there already is replaced.
- **`test/database/feedback-command.test.ts`:** criterion 17.

**Step 6: the page and every sentence.** They are one step, so that none is untrue.

- **New `app/(player)/report-picture.ts`,** without React: the choice, the countdown as the page draws it, marking, covers, the pixels, and `drop()`. **New `app/(player)/picture-wishes.ts`:** delay and sound in `localStorage`. **New `app/(player)/picture-sound.ts`:** the two sounds, made with the browser's own oscillator; it is prepared in the press, since browsers allow sound only after one.
- **New `app/(player)/ReportPicture.tsx`:** the part of the page, with one canvas on which the mouse draws a frame. The canvas is made without transparency, and the PNG comes from it. **`Feedback.tsx`** shows it for a problem.
- **`send-feedback.ts`:** after the report the picture, the new outcomes, and "Send the picture again" with the same id. **`sharing.ts`:** `takePicture` of the running reader. **`Shell.tsx`:** `drop()` when the page is left, covered or signed out. **`Feedback.tsx`,** the profile's list: the words and the button.
- **All sentences of the spec's section 7,** in the app and in the documents, and the notice's day. **`app/site.css`:** with the look's names alone.
- **Tests:** new `test/plain/report-picture.test.ts` (criteria 7 to 10); new `test/plain/one-way-out.test.ts` (criterion 11's source part and criterion 19); `send-feedback.test.ts`, `kept.test.ts` (the new file with `localStorage`), `policy.test.ts` (unchanged and passing);
  `test/browser/feedback.test.ts` (criteria 1, 6, 7, 9, 11). `test/browser/front.ts` keeps a request's body as text: it must keep bytes too. The project `browser` runs whole after this step.

**Step 7: records, full run, review.** The block below, then the full suites under the lock, `check-rules`, `tcw validate`, and an independent review with most care for step 1, for what the page gets, and for step 4. All steps are reviewed once more together.

**Which step proves which criterion:** 1: 2, 3, 4 · 2: 2, 5, 6 · 3: 12, 13, 14, 15, 16 · 4: 12, 13, 14, 15, 18 · 5: 17 · 6: 1, 6 to 11, 19 · 7: 20.

## Documentation Sync

| Document | Change |
|---|---|
| `README.md` [Public-API] | Lines 16 and 17, in step 6 |
| `docs/privacy.md` [Privacy] | In step 6: the table, "How your browser reads the game", "What the site keeps" |
| `docs/displays.md` [Public-Display-API] | In step 2 |
| `docs/design.md` [Design-Decision] | Section 12.5: a page can ask for a picture, why the countdown is in the worker, and the list of what may be shown. 14.5 in step 6 |
| The app's `README.md`, `docs/design.md`, `docs/official-site.md` | Steps 4 to 6: the promise, "Feedback", the firewall's rule, the command, the schedule |
| `docs/release-notes/upcoming/2026-12-24-players-can-attach-a-screenshot-of-the-game-to-a-problem-report-if-they-want-to.md` [User-Visible] | For players of the site |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` declares |

**Not fired:** `docs/compatibility.md` (no reader changes), `docs/plugins.md`, `docs/for-developers.md`, the examples, `AGENTS.md`, `CONTRIBUTING.md` (nothing new for contributors), `docs/recordings.md`, the screenshots.

## What waits for the owner

- **The two answers** of the spec's first table. Steps 1 to 5 do not depend on them, except for one number and one choice in a list.
- **Before the version goes up:** the firewall's rule at Vercel, as `docs/official-site.md` says.
- **Going online** itself, as for each version.

## Verification: what tests cannot check

- **The countdown while the page is really hidden,** in Chrome and Edge, on a Mac and on Windows: QA 2. If the picture comes more than about 2 seconds late, the worker's timer is slowed too, and the spec's section 3 is looked at again.
- **Whether the schedule runs at Vercel:** the day after the version went up, `vercel` lists it, and Vercel's log shows its request to `/health`.
- **The real firewall:** the operator sends one marked part of the largest size, more than 1,000,000 bytes, and it is saved.
- **Whether one panel is enough to find a fault:** the owner sends one of their own, and we look for the cause with it alone.

## QA plan

The orchestrator posts this part as the item's comment, since a planning agent may not.

QA plan

For somebody who plays the game in Chrome or Edge on a computer and signs in to the site with Discord. The operator is whoever has the site's settings file.

1. **A report without a picture.** Report a problem as before. Expected: nothing is asked about a picture, and nothing takes longer.
2. **Take a picture.** Share the game and press Start. In a report choose "Add a picture", then "A player's shop", 10 seconds, and start. Go to the game so that it hides the page, and open a player's shop. Expected: a sound after about 10 seconds. Back on the page stand the shop's rows, and neither its title, nor the seller, nor visitors, nor chat.
3. **Send it.** Expected: thanks. In the profile the report has the words "with a picture".
4. **The status bar.** Take it. Expected: level, job, HP, MP and EXP can be read, and your name is covered.
5. **Something else.** Hold the mouse on an item so that its description is open when the time is up. Expected: the page asks you to draw a frame. Only what is inside stands there afterwards.
6. **Cover something.** Draw over a part of the picture. Expected: a full block. "Take away the last cover" brings the part back.
7. **Change your mind.** Leave the picture out, and send. Expected: the report goes without one. Take another, go to a different page of the site, and come back. Expected: the picture is gone, your words are there.
8. **Cancel, and stop.** Cancel a countdown. Start another and stop sharing during it. Expected: no picture, and in the second case a sentence that says why.
9. **Delete it.** In the profile press "Delete the picture". Expected: the report stays, without the words "with a picture".
10. **The privacy page.** Expected: it says what happens with a picture, in words you understand.
11. **The operator** saves a picture with `npm run site -- feedback picture <id>`, looks at it, and sets the report to `done`. Expected: the file and the picture are gone, and the profile says "Done".

**Not tested here:** that a picture is deleted after 30 days, and what happens when there is no more room. Tests cover both.

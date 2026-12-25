# Plan: a picture of the game with a problem report

Each step can be merged by itself, and the tests pass after it. Each new test is seen failing once without what it tests. "The app" is `official-web-app/`.

**Between step 4 and step 6 no version goes online.** From step 4 on the server would take a picture, and only step 6 brings the notice that says so.

**No step touches** `web/library/src/share/`, `leafpeek/platform/`, a merged migration file or a list of packages.

## Steps

**Step 1: what may be shown** (Python alone). This is the part that keeps names in, so it comes first.

- **New `leafpeek/host/showable.py`:** for each of the four panels its shown parts and those known to hold names, with the numbers of the spec's section 2; the names of the panels left to the frame (`descriptions`, `gain_messages`, `minimap`); and one function that takes a picture and gives the rectangles to copy and those to cover, in whole pixels, cut at the picture's edge.
  It looks for the panels itself, with `analyse` and `BUILT_IN_EXTENSIONS`, and gives None when a panel's search failed: its values have the reason `failed` and it has no area.
- **Measured first,** on the owner's captures (read only): how far the window of a player's shop reaches on each side, at least 20 shops, among them `~/LeafPeekData/browser-check/player-shops-20261219-*`. The spec's 524 and 406 come from one. The comment beside each number says on what it was measured.
- **`leafpeek/host/in_browser.py`:** `showable()` answers with JSON text for the last picture. It is null when there is none, when the step that read it ended with an error, or when the function gives None. `_read` remembers whether the step ended well.
- **New `tests/test_showable.py`:** criteria 1, 2 and 3 on the made-up pictures of `tests/parts_pictures.py` (`scene`), sent through `tests/chrome_like.py` for both systems, at normal and double size, and at normal size at the bottom of a picture 1,440 high. At double size every value must have been read, so that nothing is compared with nothing. Criterion 1 on the owner's captures through `tests/owner_pictures.py`, skipped where they are absent. Criterion 4 over `BUILT_IN_EXTENSIONS`.
  **`tests/test_in_browser.py`:** criterion 5, and after a refused picture and after the share there is none.

**Step 2: a page can ask the reader for a picture** (the web library)

- **`web/library/src/reader/messages.ts`:** to the reader `picture` (number, seconds) and `no_picture` (number); from it `picture` (number; the covered pixels, those for the frame, width, height, and whether a part was found; or why there is none: `cancelled`, `share over`, `not a window`, `none`).
- **`pace.ts`:** how long the rest after the last look still takes, without the turn.
- **`reading.ts`:** the countdown. It refuses at once unless the share's kind is `window`. It notes the due moment, sets one timer for it, and looks at the clock in `wake()` as well. When due it waits for the rest alone, reads the newest waiting picture, and asks the core. The view and the look go to the page before the answer, in the same turn. `over()`, `halt()` and `no_picture` end it. `Core` gets `covered()`.
- **`worker.ts`:** `covered` asks Python for the rectangles and makes both pictures out of the canvas that holds the last one: one of flat colour with the shown parts, the other whole; what holds names is covered last in both. The pixels are handed over, not copied.
- **`reader.ts`:** `takePicture({ after, signal })`. It is settled with the pictures and with the newest view and look, or with why there is none; also when the reader fails or ends. 10 seconds after the due moment it is settled with `late`, and the reader is told `no_picture`. An answer that arrives later by the clock is dropped, whether or not the page's timer has fired. **`index.ts`** exports it with its types.
- **Tests:** `web/library/test/reader/reading.test.ts` (criteria 6, 7 and 8, and that no other message holds pixels), `reader.test.ts` (criteria 9 and 10); `tests/test_reader_in_browser.py` (criterion 2 with real pixels in Chromium, where a canvas that says it is a window stands for the game).
- **Then** `npm run build:app` at the root, and commit what it writes. `docs/displays.md`: the function, and that a page that sends the picture must say so.

**Step 3: the PNG, the table, and what is asked of it** (the app; no address yet)

- **New `shared/png.ts`:** `readPicture(bytes)` gives width, height and the bytes written anew, or undefined. It walks the parts with their check sums, and unpacks the data with Node's `zlib`, never further than the size allows. It imports nothing but Node. **New `test/plain/png.test.ts`:** the picture's part of criterion 17, with files made in the test.
- **`shared/feedback.ts`:** the limits of the spec's section 5 and the 28 days.
- **New `database/migrations/0005-feedback-pictures.sql`,** or the next free number; `NUMBER` in `shared/database.ts`. The column is stored without Postgres's own packing (`set storage external`), since a PNG is packed already.
- **New `shared/picture-store.ts`:** save, drop one, drop the old ones, read one, which of some ids are there, and how much is kept. Saving goes as `saveFeedback` does: one connection, "read committed", the same three limits of time, and behind the same lock each count is a statement of its own. If 2 seconds are too short for the largest picture through the pooler, this transaction alone gets more, and the reason is written down.
- **`shared/feedback-store.ts`:** `setState` drops the picture with `done` and `declined` in the same statement; `feedbackOf` also gives the id and whether there is a picture; `oneFeedback` gives the picture's size and day.
- **Tests:** new `test/database/picture-store.test.ts` (criteria 18 and 19, with times set in the rows); `supabase-postgres.test.ts` (20, and the account's deletion); `kept.test.ts` there gets the new table in its list, which names the notice.

**Step 4: the addresses**

- **New `app/feedback/picture/route.ts` and `app/feedback/picture/delete/route.ts`.** The first reads account and report from the headers `leafpeek-account` and `leafpeek-report`, and looks at origin, type, length and sign-in before the picture. `app/feedback/answer.ts` keeps what both kinds share.
- **`app/only-ours.ts`:** the larger length for `POST /feedback/picture` alone. **`app/health/route.ts`:** drops the old pictures, and 503 as today when the database is away.
- **`vercel.json`:** a daily schedule for `/health` with `GET`. Look up its present form in Vercel's documentation: "Cron Jobs" are called old there.
- **`scripts/site/firewall.ts`:** the third case of `Bodies`. **`docs/official-site.md`:** the rule word for word, how the operator changes it, and to call `feedback` after a pause or a backup.
- **Tests:** new `test/database/feedback-picture.test.ts` with the built app (criteria 17, 18, 22); `attack.test.ts` (`ROUTES`); `test/plain/only-ours.test.ts` and `firewall.test.ts` (the length at this address and at others). The project `database` runs whole after this step.

**Step 5: the operator's command**

- **`scripts/site/feedback.ts`:** `picture <id>`, and the line in `show`. At each call, before anything else: files past their last day go, then old pictures in the database, then files whose row is gone. The first does not need the database. `set` looks once more at its end, so that its own file goes too.
- **The folder** is given as an argument, so a test uses its own. Only files whose names have this command's form are ever deleted. A file is made anew with rights for its owner alone, and one that is there already is replaced.
- **`test/database/feedback-command.test.ts`:** criterion 21.

**Step 6: the page and every sentence.** They are one step, so that none is untrue.

- **New `app/(player)/report-picture.ts`,** without React: the countdown as the page draws it, the two pictures, the frame, the covers, and `drop()`. What is sent is made in this order: the covered picture, the frame's part of the other one, the covers. **New `app/(player)/picture-wishes.ts`:** delay and sound in `localStorage`. **New `app/(player)/picture-sound.ts`:** the two sounds, made with the browser's own oscillator; it is prepared in the press, since browsers allow sound only after one.
- **New `app/(player)/ReportPicture.tsx`:** the part of the page, with one canvas on which the mouse draws, also when it is shown smaller than it is. The canvas is made without transparency, and the PNG comes from it. **`Feedback.tsx`** shows it for a problem.
- **`send-feedback.ts`:** the details taken again from the picture's view and look; after the report the picture, the new outcomes, and "Send the picture again" with the same id. **`sharing.ts`:** the kind of the running share, and `takePicture` of its reader. **`Shell.tsx`:** `drop()` when the page is left, covered or signed out. **`Feedback.tsx`,** the profile's list: the words and the button.
- **All sentences of the spec's section 7,** in the app, the documents and the records, and the notice's day. **`app/site.css`:** with the look's names alone.
- **Tests:** new `test/plain/report-picture.test.ts` (criteria 11 to 14); new `test/plain/one-way-out.test.ts` (criterion 16's part in the source); new `test/plain/promises.test.ts` (criterion 23); `send-feedback.test.ts` (10), `kept.test.ts` (the new file with `localStorage`), `policy.test.ts` (unchanged and passing);
  `test/browser/feedback.test.ts` (criteria 6, 12, 14, 15, 16). `test/browser/canvas.ts` says which kind of share its canvas is: `window` unless a test asks for another. `test/browser/front.ts` keeps a request's body as text: it must keep bytes too. The project `browser` runs whole after this step.

**The search in `promises.test.ts`** goes line by line, without regard to capitals, and also over the bars of a table. In `README.md`, `docs/privacy.md`, the app's `README.md`, `docs/design.md` and `app/`, and in the records of `official-web-app`, it looks at every line. In `docs/design.md`, `docs/displays.md` and `docs/for-developers.md` it looks at those that name the site, a web page, the player's browser or a reported problem.

- `\bno picture`
- `\bpictures?\b[^.]{0,60}\b(stays?|nowhere|goes?|gets?|sent|sends?|leaves?)\b`
- `\b(nowhere|gets?|sent|sends?|receives?|add)\b[^.]{0,40}\bpictures?\b`
- `\bone exception\b`
- `\bstays? until (your|the) account`

Today these find 36 lines, among them all 18 that have to change. The others go into the test's list, each with why it stays true.

**Step 7: records, full run, review.** The block below, then the full suites under the lock, `check-rules`, `tcw validate`, and an independent review with most care for step 1, for what the page gets, and for step 4. All steps are reviewed once more together.

**Which step proves which criterion:** 1: 1 to 5 · 2: 2, 6 to 10 · 3: 17 to 20 · 4: 17, 18, 19, 22 · 5: 19, 21 · 6: 6, 10 to 16, 23 · 7: 24.

## Documentation Sync

| Document | Change |
|---|---|
| `README.md` [Public-API] | Lines 16, 142 and 145, in step 6 |
| `docs/privacy.md` [Privacy] | In step 6: "In short", the table, "How your browser reads the game", "What the site keeps" |
| `docs/displays.md` [Public-Display-API] | In step 2 |
| `docs/for-developers.md` [Building-On-LeafPeek] | In step 2: a sentence in "In a web page of your own" that a page can ask for a picture |
| `docs/design.md` [Design-Decision] | Section 12.5: a page can ask for a picture, why the countdown is in the worker, why the places are looked for anew, and the list of what may be shown; line 2773. 14.5 in step 6 |
| The app's `README.md`, `docs/design.md`, `docs/official-site.md` | Steps 4 to 6: the promise, "Feedback", the firewall's rule, the command, the schedule, a pause |
| `docs/release-notes/upcoming/2026-12-24-players-can-attach-a-screenshot-of-the-game-to-a-problem-report-if-they-want-to.md` [User-Visible] | For players of the site |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` declares |

**Not fired:** `docs/compatibility.md` (no reader changes), `docs/plugins.md`, the examples, `AGENTS.md`, `CONTRIBUTING.md` (nothing new for contributors), `docs/recordings.md`, the screenshots.

## What waits for the owner

- **"We give it to nobody else"** in the notice: the owner is deciding it for all reports. Steps 1 to 7 do not touch the sentence. **The version does not go online before the decision.**
- **For how long a picture is kept:** decided 2026-12-24: 28 days at the most. Another answer is one number and its sentences.
- **Before the version goes up:** the firewall's rule at Vercel, as the app's `docs/official-site.md` says.
- **Going online** itself, as for each version.

## Verification: what tests cannot check

- **The countdown while the page is really hidden,** in Chrome and Edge, on a Mac and on Windows: QA 2. If the picture comes more than about 2 seconds late, the worker's timer is slowed too, and the spec's section 3 is looked at again.
- **Whether the schedule runs at Vercel:** the day after the version went up, `vercel` lists it, and Vercel's log shows its request to `/health`.
- **The real firewall:** the operator sends one picture with a large frame, more than 1,000,000 bytes, and it is saved.
- **Whether the covered picture is enough to find a fault:** the owner sends one of their own, and we look for the cause with it alone.

## QA plan

The orchestrator posts this part as the item's comment, since a planning agent may not. No earlier one was posted.

QA plan

For somebody who plays the game in Chrome or Edge on a computer and signs in to the site with Discord. The operator is whoever has the site's settings file.

1. **A report without a picture.** Report a problem as before. Expected: nothing is asked about a picture, and nothing takes longer.
2. **Take a picture.** Share the game's window and press Start. In a report choose "Add a picture", 10 seconds, and start. Go to the game so that it hides the page, and open a player's shop and your inventory. Expected: a sound after about 10 seconds. Back on the page stand the shop's rows, the inventory and the status bar, and all else is one colour: no title, seller, visitors, chat or character's name.
3. **Send it.** Expected: thanks. In the profile the report has the words "with a picture".
4. **Show one more part.** Hold the mouse on an item in your inventory so that its description is open when the time is up. Then choose "Show one more part" and draw a frame around the description. Expected: only what is inside is added.
5. **Cover something.** Draw over a part of the picture. Expected: a full block. "Take away the last cover" brings the part back.
6. **Change your mind.** Leave the picture out, and send. Expected: the report goes without one. Take another, go to a different page of the site, and come back. Expected: the picture is gone, your words are there.
7. **Cancel, and stop.** Cancel a countdown. Start another and stop sharing during it. Expected: no picture, and in the second case a sentence that says why.
8. **Share the whole screen** in place of the window. Expected: the page says that a picture can be added only when you share the game's window alone.
9. **Another window.** Share a window that is not the game's, and take a picture. Expected: the page says that LeafPeek has covered no names here, and asks for a frame.
10. **Delete it.** In the profile press "Delete the picture". Expected: the report stays, without the words "with a picture".
11. **The privacy page.** Expected: it says what happens with a picture, in words you understand.
12. **The operator** saves a picture with `npm run site -- feedback picture <id>`, looks at it, and sets the report to `done`. Expected: the file and the picture are gone, and the profile says "Done".

**Not tested here:** that a picture is deleted after 28 days, and what happens when there is no more room. Tests cover both.

## What building steps 1 to 3 changed (2026-12-24)

- **Step 1:** `showable.py` asks each panel for its place and does not run the whole `analyse`: quicker, and the same places.
- **Step 3's table and store came after the first round,** when the owner had decided. `setState` deletes the picture in the same transaction, but not in the same statement as the plan says: one statement would not see a picture that is saved at that moment.
- **From step 6, the part of the page is there already, and no page takes it in:** `report-picture.ts`, `ReportPicture.tsx` and, new, `report-picture-words.ts`. A test fails when a page does; step 6 takes that test away. Still to do there: the sound, delay and sound remembered, the tab's title, the details taken again from the picture, sending, dropping it when the page is left, and every sentence about what becomes of a picture.
- **`readPicture` also refuses** a colour palette and anything behind the packed data. It joins the many data parts that Chromium writes into one.
- **A release note** waits for step 6: until then players see nothing new.

## What building steps 3 to 6 changed (2026-12-24)

- **The order:** step 3's table, the parts of step 4 that open nothing, step 5, and then both addresses together with step 6, in one commit.
- **A picture is deleted 26 days after it came,** not 28. The owner said 28 at the most, and the daily look can fail twice.
- **`picture <id>` of the operator's command** gives no path for a report without the mark `ai_may_read`, unless `by-a-person` stands behind the id.
- **The file is made on a canvas of its own** without transparency, from the pixels that the page shows, and not from the canvas on the page.
- **A new version of the site** does not take the details anew while a picture is on the page.
- **A second picture for the same report** is answered as the first was, and the first is kept: the site cannot tell it from a second try.

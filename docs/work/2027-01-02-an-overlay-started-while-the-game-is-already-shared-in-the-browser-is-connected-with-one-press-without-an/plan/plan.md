# Plan: joining the overlay with a short number, in the tab that shares the game

Mended on 2027-01-02 after a review. The numbers in brackets are those of the spec's criteria. In each step the tests come first and are seen to fail. All tests pass at its end, **and the site and the overlay of that step join each other**. One commit or more for each step, on the branch `overlay-joins-sharing-tab`,
one merge for steps 1 to 6. Step 7 is a commit of its own later.

**The owner answered the spec's questions 1 to 3** on 2 January 2027, all as recommended, and the plan follows them. Question 4 is assumed "yes", and the work does not wait for it.

- **Question 1 or 2 answered otherwise:** the item goes back to spec. So it does when the owner says no to question 4, at any time before the merge; only step 4 hangs on that.
- **Question 3 answered otherwise:** step 5 is made smaller. The overlay then opens the browser only with `--join`, and keeps its code. The number is shown and taken beside a code that waits, as in steps 2 to 4.

**A person reviews steps 1 and 5** (`rust/link/`), before the merge. Nothing under `web/library/src/share/` changes. If something there has to change after all, the owner reviews that too.

**Another item touches the same files:** `2026-12-30-the-page-tells-a-player-when-their-overlay-is-out-of-date` also changes `overlay-words.ts` and `OverlayPage.tsx`. Neither needs the other. Whoever merges second brings the two together.

## Steps

### 1. The overlay's end: the number and the exchange (1 to 7, 10, 17, 20, 22, 26 to 30). A person reviews it

Nothing shows a number yet, and none is taken. The two join as before.

- **New: `tests/overlay_link/numbers.json`.** At least four examples with address, port, number, `a`, `b`, both seals and the key. One has a number that begins with 0, and one the address `http://localhost:3000`. They are made once with Python's `hmac`, apart from both ends; the file says so, as
  `examples.json` does.
- **New: `rust/link/src/page_link/number.rs`.**
  - `seal_of_page`, `seal_of_overlay` and `key_by_number`, by the spec's Design 4, with `sha256::hmac`. Their lines and the 43 letters are as the spec says.
  - `Number`: the digits, their running count, the wrong tries, and whether a number is taken now. It has no `Debug`, as `Code` has none.
  - `Number::greets()` gives a `Begun`: the running count and the digits, or that none was taken. `Number::opens(&Begun, seal, a)` does the three parts of Design 3 in one call: it refuses a `Begun` that is old or had no number, compares, counts, and makes the new number. There is no other way to compare.
  - Six digits from `random()`: the first 8 bytes as a whole number, its rest after dividing by 1,000,000. What that prefers is less than 1 in 10^12.
- **`rust/link/src/page_link.rs`:**
  - `By::Number`, for which `Hello` holds the seal, checked with `is_written` as `n` is today. `open` is read by a function of its own, as `proof_in` reads a proof.
  - `State` holds the `Number`. `Link::proved` goes a way of its own for it. `opens` and the joining after it happen in one hold of `State`'s lock: a right number saves the key and joins, or is answered with `refused`.
  - `PageLink::takes_number(bool)` sets whether a number is taken. `PageLink::number() -> Shown` gives `Shown::Digits(String)`, `Shown::Spent` or `Shown::None`.
  - `counted`: when four have proved nothing, the oldest of them is cut and the new one let in.
  - The comment at the top of the file: who may try to get in, by the spec's Design 2, with the sentence on who stays put right.
- **`rust/link/src/page_link/secrets.rs`:** nothing but what `number.rs` shares with it.
- **`rust/dev/src/server.rs`:** names the third `By`, so that the comparison with the answer books is built. No line of a book changes.
- **Tests first:**
  - `rust/link/src/page_link/tests.rs`: the examples, and each wrong form (27).
  - `rust/link/tests/link.rs`: one test for each of 1, 3, 4, 5, 6, 7, 17, 28, 29 and 30. Their page gets `seals` and `opens`. For 4 the four threads wait at a `Barrier` before `open`, each of the 200 times with a new overlay. For 6 the page is greeted, `takes_number(true)` is called, and then it opens. For 29 the folder's files refuse to be
    written, as in the tests of the key today. `only_four_at_once_may_have_proved_nothing` becomes the test of 30.
  - `rust/windows/tests/here.rs`: a plain bind of Rust's library beside `listen_alone` is refused. `rust/link/src/port.rs`, not on Windows: a second `TcpListener::bind` is refused. `rust/dev/tests/repository/overlay_alone/source.rs`: the names of 26.
- **Proof:** `cargo dev test leafpeek-link`, `cargo dev test leafpeek-windows` on Windows, `cargo dev test leafpeek-dev`. Planted faults that a test must notice: the port left out of a seal; the number not made anew after a wrong try; comparing before the lock is taken; an old number counted; an early end counted; a `Begun` without a
  number let in; the word `overlay` in both seals.

### 2. The overlay shows the number too (5, 17, 23, 25)

The overlay still makes its code and opens the browser as before. The number stands beside that, and no page asks for it yet.

- **`rust/overlay-program/src/page.rs`:**
  - `FromPage::tidy`, which runs in every turn with and without the game's window (`Drawing::ends`), calls `takes_number`: true unless the state is `Views` or `Deaf`. In the same turn it prints the number in the overlay's own window when it is a new one. Never through `logs`.
  - `says`: the number behind every sentence but that for `Deaf`, written as `482 913`, or the sentence that it is spent.
- **`rust/overlay-program/tests/made/page.rs`:** the tests' page joins by a number; `number_in` finds it in a line, as `code_in` finds a code.
- **`rust/overlay-program/tests/made/mod.rs`:** the finder `Later` comes here from `promises.rs`, and can also lose the game's window again.
- **Tests first:** `tests/overlay.rs`: the number on the game and in the window, gone while a view is drawn, back when the page stops, not in `overlay.log`. Without the game: the number of the first line joins a page; then the game comes, is drawn on and goes, the page says `nothing`, and the number of the window's last line joins another page.
- **Proof:** `cargo dev test leafpeek-overlay-program`, and `npm run test:browser` unchanged. Planted fault: `takes_number` called in `newest` in place of `tidy`.

### 3. The page's end, and both real ends together (1, 2, 8 to 10, 12 in part, 19, 20, 28, 29, 32)

Other ways of joining stay as they are.

- **`web/library/src/overlay/proof.ts`:** both seals and the key by a number, with WebCrypto.
- **`web/library/src/overlay/link.ts`:**
  - `OverlayOptions` takes `{ by: "number", secret: <six digits>, keep }`. Anything else than six digits throws, without repeating it.
  - The phases: greeted, then opened, then joined. O is checked before `keep` is called, before a `refused` is believed, and before any view.
  - `Why` gets `number not taken`, `takes no number` and `not saved`. `SAYS` gets their sentences, and names `--join` nowhere.
  - The second try: `closed` keeps listening with `onceGranted` where the spec says so, in place of `leave`'s `unwatch`.
- **`official-web-app/app/(player)/overlay-words.ts`:** the sentences of today that came from `SAYS` and name `--join` become the site's own, so that the site says what it said before.
- **Tests first:** `web/library/test/overlay/proof.test.ts`, `link.test.ts`, and `stand-ins.ts` with an overlay that takes a number, one that guesses, one that says `joined` or `refused` at once, and one of today. For 19 the test of today "is waited for no more once the try is over, whatever the player allows then" is changed: after
  `end()` it stays true, and after a connection that ended before it opened there is one more try. The change stands in the implement round.
- **`tests/overlay_link/page.html`, `tests/browser/overlay.test.mjs`:** the page takes a number from the test's server and joins the real program by it. The number is read from what that has drawn. In a folder with another key for the same address; once the page is there first, and once the overlay.
- **Then:** `npm run build:app` at the root, `npm run library` in `official-web-app/`, and commit what the first writes, if it writes something.
- **Proof:** `npm test`, `npm run check:next` and `npm run test:browser` at the root, with nothing skipped, and `npm test` in `official-web-app/`. Planted faults: `keep` called before O is checked; a second try without an end; a second try only where "granted" came first.

### 4. The site: the field in the strip and on the page (2, 11, 13 to 16, 18, 20, 31, 33, 34)

The state and the field are one step: sentences that ask for a number come with the field that takes it. Older overlays join by the address, as before.

- **`overlay.ts`:** `connectWith(typed)` takes six digits or an older overlay's address. The number lies in the page's memory, and goes as soon as something was opened. `#byCode` becomes the way for both.
- **`overlay-words.ts`:** the spec's sentences and the help. `stripSays(now, reading)` gives what stands in the strip: the field, a sentence, both, or nothing, and whether it can be put away. `now` says whether it is. For a page at `localhost` or `127.0.0.1` the sentence of Design 5. `startLine` stays as it is, with `--join`.
- **New: `NumberField.tsx`,** used by the strip and by the page. The browser alone holds what stands in it, and React's state never does. `inputMode="numeric"`, `autoComplete="off"`, no name. It connects at the sixth digit and at Enter.
- **New: `overlay-line.ts`,** beside `overlay-key.ts` and made like it: whether the line is put away, `putAway`, `showAgain`, and a listener for other tabs, which also hears when everything was deleted. `overlay.ts` alone calls `showAgain` for a typed number or address and after a joining, and looks at the mark only without a key.
- **Deleting it:** `delete-part.ts` and `DataHere.tsx` take it away beside `forgetKey()`. `DataHere.tsx` counts it in `isNothing` and says it with a sentence of its own in `deleting-words.ts`. `DELETE_ALL_ASKS` names it.
- **`app/privacy/shared.tsx` and `official.tsx`:** what is kept in the browser, and what the buttons delete, name it. `DAY` is set to the day on which the site goes online. The text stays number 0 (`shared/agreement.ts`), which may change freely.
- **`ShareStrip.tsx`, `Shell.tsx`, `OverlayPage.tsx`:** where the line, its button and "Show it again" stand. "No digits?" is a link within the page, so the sharing goes on.
- **`official-web-app/app/site.css`:** the strip's line, with colours and spacing from the look.
- **`official-web-app/test/overlay-program.ts`:** the made-up overlay takes numbers, and can be one of today.
- **Tests first:** `official-web-app/test/plain/overlay.test.ts`, with `numbers.json`, each row of the strip's table and each cause of Design 6. The table of 26 December's Design 3 stays as a test, with the new reasons in it. `official-web-app/test/browser/overlay.test.ts`: both orders of starting, Block and then Allow, where the number may
  not stand, no tab opened, no second loading, and an older overlay that has a key, by the help's words. For 34 both files, and `official-web-app/test/plain/kept.test.ts`, whose list of files that keep something gets `overlay-line.ts`, and `official-web-app/test/browser/delete.test.ts`. Planted faults: the mark hides the line of a refused key; `DataHere.tsx` says "nothing" beside a mark.
- **Proof:** `npm test` and `npm run test:full` in `official-web-app/`, and `npm run test:browser` at the root. The strip is looked at in pictures of the browser without a window, at narrow and normal width.

### 5. The overlay opens no browser, and its long code goes (12, 17, 21). A person reviews it

Only now, since the site takes numbers.

- **`rust/link/src/page_link.rs`, `page_link/secrets.rs`:** `Code`, `CODE_LASTS` and `By::Code` go. A greeting with `"by": "code"` is no greeting any more, and its connection ends.
- **`rust/overlay-program/src/join.rs`:** goes. **`opens.rs`:** opens the issues page alone. **`page.rs`:** `State::Code` and `open_browser` go. At the start it deletes an `overlay-join.html` that an older overlay left, as `JoinFile::drop` does today.
- **`rust/overlay-program/src/words.rs`:** `--join` is taken and changes nothing; the help says so.
- **`rust/dev/src/server.rs`:** what the book says of the code is named there as a wanted change, with its reason. No line of the book changes.
- **Tests:** those of the code go or become tests of the number in `rust/link/tests/link.rs`, `rust/link/src/page_link/tests.rs`, `rust/overlay-program/tests/overlay.rs`, `tests/promises.rs`, `tests/made/page.rs` and `tests/browser/overlay.test.mjs`. `is_promised` in `promises.rs` lets `overlay-join.html`
  be deleted and not written.
- **The library and the site keep their end of the code,** with their tests.
- **Proof:** `cargo dev test`, and `npm run test:browser`.

### 6. Documentation Sync

| Document | What |
|---|---|
| `README.md` [Public-API], [Public-CLI-API] | "Connecting it with the site": the steps with the number. "Starting it with a line that you type": `--join` is not needed. The table of files: `overlay-join.html` goes |
| `docs/displays.md` [Public-Display-API] | "Joining", "Who gets in" with the messages by a number, the options, the files, what it opens. The example for a page, with a field of its own for the number. That an older library cannot join a new overlay anew |
| `docs/for-developers.md` [Building-On-LeafPeek] | Beside the line that starts the overlay for `http://localhost:3000`: "The key for a local address belongs to that address in that browser profile, whatever is served there; Forget the overlay, on the site's page about it, deletes it." |
| `docs/design.md` [Design-Decision] | Section 2, "The overlay joined to a page in the browser": one address is opened, not two; the decision for the number, with its date and the owner's answers. Section 12.8 where it names the code |
| `official-web-app/docs/design.md` | "The overlay on the game": the number, the field, the strip, putting its line away, and where that is kept and what deletes it. The line "A short code was decided against" gets what has changed: the page opens first, and one guess is compared for each number |
| `docs/privacy.md` [Privacy] | "The overlay on your computer": `overlay-join.html` goes. "What your browser keeps": that the line about the overlay is put away. What is sent stays as it is. The site's own Privacy Policy is in step 4 |
| `docs/compatibility.md` [Compatibility] | "The overlay beside a page": the browsers' versions in which the joining was tried, and by what |
| `docs/release-notes/upcoming/2027-01-02-an-overlay-started-while-the-game-is-already-shared-in-the-browser-is-connected-with-one-press-without-an.md` [User-Visible] | Under "Changed": how the overlay is connected |
| `docs/capabilities/official-web-app/overlay/`, `docs/capabilities/tools/overlay-program/` | By the skill `capabilities-create` |
| Not touched | `docs/plugins.md`, `docs/screenshots/` (their pictures show a joined overlay), `AGENTS.md` (the rules for reviews stay) |

### 7. Once the overlay with numbers can be downloaded (33 ends here)

On the day of the release: the site goes online with steps 1 to 6, then the release is made. Then this step, and the site goes online once more.

- **`overlay-words.ts`:** `startLine` without `--join`, and the help's sentence on an older overlay names the download.
- **Tests:** `test/plain/overlay.test.ts`, `test/browser/overlay.test.ts`, `official.test.ts` and `delete.test.ts` no longer look for `--join`. The library's and the site's tests of the long code stay.
- **`official-web-app/docs/design.md`:** the line on `--join` goes.
- **Proof:** `npm test` and `npm run test:full` in `official-web-app/`.

## Every criterion

| Criterion | Step |
|---|---|
| 1 | 1, 3 |
| 2 | 1, 3, 4 |
| 3, 4, 6, 7, 26, 27, 30 | 1 |
| 5 | 1, 2 |
| 8, 9, 19, 32 | 3 |
| 10 | 1, 3 |
| 11, 13, 14, 15, 16, 18, 31 | 4 |
| 12 | 3; that nothing was opened, 5 |
| 17 | 1, 2, 5 |
| 20 | 1, 3, 4 |
| 21 | 5 |
| 22 | 1, and before the merge |
| 23, 25 | 2 |
| 24 | before the merge |
| 28, 29 | 1, 3 |
| 33 | 4, until 7 |
| 34 | 4 |

## Verification

- **Before each commit:** `cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, and `cargo run -q -p leafpeek -- check-rules .`, in `rust/`.
- **At the end, on Windows and on a Mac:** `cargo dev test`; `npm test`, `npm run test:browser` and `npm run test:program` at the root; `npm test` and `npm run test:full` in `official-web-app/`; `tcw validate`.
- **Before the merge:** `git diff --stat main -- web/library/src/share rust/approved.toml rust/Cargo.lock` is empty.
- **By hand, before the site goes online:** the overlay of the release that is out then is joined with the new site by the help's words, as it is described for an overlay that has a key. The automatic tests have a made-up one.
- **No test shows** the browser's real question, which order the browser tells its end in, the number on the running game, and a Mac with the game. These are in the QA plan, a comment on this item. Until then `docs/compatibility.md` says "Untested" for them.

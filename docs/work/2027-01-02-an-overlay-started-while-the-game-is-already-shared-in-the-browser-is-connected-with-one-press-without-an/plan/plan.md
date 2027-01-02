# Plan: joining the overlay with a short number, in the tab that shares the game

The numbers in brackets are those of the spec's criteria. In each step the tests come first and are seen to fail, and all tests pass at its end. One commit or more for each step, on the branch `overlay-joins-sharing-tab`, one merge.

**Before step 1** the owner has answered the spec's three questions. The plan follows the recommended answers. If question 1 or 2 is answered otherwise, the item goes back to spec. If question 3 is, step 7 is left out, and `--join` keeps its meaning.

**A person reviews steps 1 and 7** (`rust/link/`), before the merge. Nothing under `web/library/src/share/` changes. If something there has to change after all, the owner reviews that too.

**Another item touches the same files:** `2026-12-30-the-page-tells-a-player-when-their-overlay-is-out-of-date` also changes `overlay-words.ts` and `OverlayPage.tsx`. Neither needs the other. Whoever merges second brings the two together.

## Steps

### 1. The overlay's end: the number and the exchange (2 to 7, 10, 17, 22). A person reviews it

- **New: `tests/overlay_link/numbers.json`.** At least four examples with address, port, number, `a`, `b`, both seals and the key. One has a number that begins with 0, and one the address `http://localhost:3000`. They are made once with Python's `hmac`, apart from both ends; the file says so, as
  `examples.json` does.
- **New: `rust/link/src/page_link/number.rs`.**
  - `seal_of_page`, `seal_of_overlay` and `key_by_number`, by the spec's Design 4, with `sha256::hmac`.
  - `Number`: the digits, their running count (so that a connection knows whether the number is still the one that it began with), the wrong tries, and whether it is shown. It has no `Debug`, as `Code` has none.
  - Six digits from `random()`: the first 8 bytes as a whole number, its rest after dividing by 1,000,000. What that prefers is less than 1 in 10^12.
- **`rust/link/src/page_link.rs`:**
  - `By::Number`, for which `Hello` holds the seal. `link` is read as today.
  - `Link::proved` goes a way of its own for it: the overlay's seal, then `open`, then `join`. `join` checks under the lock of `State` that the number is still the same and shown, as it does for a code, saves the key, and sends `m` in `joined`.
  - `PageLink::number(shown: bool) -> Shown`, with `Shown::Digits(String)`, `Shown::Spent` and `Shown::None`. The program calls it before each drawing.
  - The comment at the top of the file: who may try to get in, by the spec's Design 2.
- **`rust/link/src/page_link/secrets.rs`:** nothing but what `number.rs` shares with it.
- **`rust/dev/src/server.rs`:** names the third `By`, so that the comparison with the answer books is built. No line of a book changes.
- **Tests first:** `rust/link/src/page_link/tests.rs` for the examples, and `rust/link/tests/link.rs` with one test for each of 1, 3, 4, 5, 6, 7 and 17. Their page gets `seals` and `opens`.
- **Proof:** `cargo dev test leafpeek-link`. Planted faults that a test must notice: the port left out of a seal; the number not made anew after a wrong try; a joining not checked against the running count; an early end counted as a try; the word `overlay` in both seals.

### 2. The overlay shows the number, and opens nothing by itself (5, 6, 17, 21, 23)

- **`rust/overlay-program/src/page.rs`:**
  - A code is made with `--join` alone, until step 7. So an overlay without a key no longer opens the browser.
  - `newest` calls `PageLink::number`: shown in each state but `Views`, `Deaf`, `OverlayTooOld` and `PageTooOld`.
  - `says`: the number behind the sentences for `Waiting`, `Nothing`, `Gone` and `NotSaved`, written as `482 913`, or the sentence that it is spent.
  - `begin`, and whenever the number is a new one: the line in the overlay's own window. Never through `logs`.
- **`rust/overlay-program/tests/made/page.rs`:** the tests' page joins by a number; `number_in` finds it in a line, as `code_in` finds a code.
- **Tests first:** `rust/overlay-program/tests/overlay.rs` and `tests/promises.rs`: the number on the game and in the window, gone while a view is drawn, back when the page stops, not in `overlay.log`, nothing opened. The tests that need a code start with `--join`.
- **`tests/browser/overlay.test.mjs`:** starts the overlay with `--join` where it joins by the address.
- **Proof:** `cargo dev test leafpeek-overlay-program`, and `npm run test:browser`.

### 3. The page's end (2, 8, 9, 19, 20)

- **`web/library/src/overlay/proof.ts`:** both seals and the key by a number, with WebCrypto.
- **`web/library/src/overlay/link.ts`:**
  - `OverlayOptions` takes `{ by: "number", secret: <six digits>, keep }`. Anything else than six digits throws, without repeating it.
  - The phases: greeted, then opened, then joined. The seal is checked before `keep` is called, and before any view.
  - `Why` gets `wrong number` and `takes no number`, and `SAYS` the spec's sentences. The sentences for `stranger` and `not taken` no longer name `--join`.
  - `closed`: one more try if nothing was opened, the permission was "prompt" as the try began, and it is "granted" now.
- **`web/library/src/overlay/index.ts`:** nothing new, since the types are given out already.
- **Tests first:** `web/library/test/overlay/proof.test.ts`, `link.test.ts`, and `stand-ins.ts` with an overlay that takes a number, one that guesses, one that says `joined` at once, and one of today.
- **Then:** `npm run build:app` at the root, and commit what it writes, if it writes something.
- **Proof:** `npm test` and `npm run check:next` at the root. Planted faults: `keep` called before the seal is checked; the second try without an end.

### 4. Both real ends together (1, 10, 12)

- **`tests/overlay_link/page.html`:** takes a number from the test's server and joins by it.
- **`tests/browser/overlay.test.mjs`:** the real program in a folder with another key for the same address, started without `--join`; the number is read from what it has drawn. Once the page is there first, and once the overlay. The program has asked to open nothing, and the page was loaded once.
- **Proof:** `npm run test:browser`, with nothing skipped, on Windows and on a Mac.

### 5. The site: from the digits to the connection (13, 15, 16, 20)

- **`official-web-app/app/(player)/overlay.ts`:** `connectWith(typed)` takes six digits or an older overlay's address. The number lies in the page's memory, and goes as soon as the overlay has heard it. `#byCode` becomes the way for both.
- **`official-web-app/app/(player)/overlay-words.ts`:** the spec's sentences, `startLine` without `--join`, and `stripOffers(now, reading)`: whether the strip has the button.
- **`official-web-app/test/overlay-program.ts`:** the made-up overlay takes numbers, and can be one of today.
- **Tests first:** `official-web-app/test/plain/overlay.test.ts`. The table of 26 December's Design 3 stays as a test, with the new reasons in it. `numbers.json` is checked here too.
- **Proof:** `npm run library` and `npm test` in `official-web-app/`.

### 6. The site: the field and the strip (11, 13 to 16, 18)

- **`OverlayPage.tsx`:** the field. The browser alone holds what stands in it. `inputMode="numeric"`, `autoComplete="off"`, no name. It connects at the sixth digit and at Enter. It has the keyboard when the player came by the strip's button. React's state never holds the digits.
- **`ShareStrip.tsx`, `Shell.tsx`:** the button "Connect the overlay". It is a link within the page, so the sharing goes on.
- **`official-web-app/app/site.css`,** if the field needs a style. Colours and spacing come from the look.
- **Tests first:** `official-web-app/test/browser/overlay.test.ts`: both orders of starting, Block and then Allow, where the number may not stand, no tab opened, no second loading. `official.test.ts` and `delete.test.ts` in the same folder no longer look for `--join`.
- **Proof:** `npm test` and `npm run test:full` in `official-web-app/`. The page is looked at in pictures of the browser without a window, at narrow and normal width.

### 7. The long code goes from the overlay (17, 21). A person reviews it

- **`rust/link/src/page_link.rs`, `page_link/secrets.rs`:** `Code`, `CODE_LASTS` and `By::Code` go. A greeting with `"by": "code"` is no greeting any more, and its connection ends.
- **`rust/overlay-program/src/join.rs`:** goes. **`opens.rs`:** opens the issues page alone. **`page.rs`:** `State::Code` and `open_browser` go. At the start it deletes an `overlay-join.html` that an older overlay left, as `JoinFile::drop` does today.
- **`rust/overlay-program/src/words.rs`:** `--join` is taken and prints its one line.
- **`rust/dev/src/server.rs`:** what the book says of the code is named there as a wanted change, with its reason. No line of the book changes.
- **Tests:** those of the code go or become tests of the number in `rust/link/tests/link.rs`, `rust/link/src/page_link/tests.rs`, `rust/overlay-program/tests/overlay.rs`, `tests/promises.rs`, `tests/made/page.rs` and `tests/browser/overlay.test.mjs`. `is_promised` in `promises.rs` lets `overlay-join.html`
  be deleted and not written.
- **The library and the site keep their end of the code,** with their tests.
- **Proof:** `cargo dev test`, and `npm run test:browser`.

### 8. Documentation Sync

| Document | What |
|---|---|
| `README.md` [Public-API], [Public-CLI-API] | "Connecting it with the site": the three steps with the number. "Starting it with a line that you type": without `--join`. The table of files: `overlay-join.html` goes |
| `docs/displays.md` [Public-Display-API] | "Joining", "Who gets in" with the messages by a number, the options, the files, what it opens, the example for a page, and that an older library cannot join a new overlay anew |
| `docs/design.md` [Design-Decision] | Section 2, "The overlay joined to a page in the browser": one address is opened, not two; the decision for the number, with its date and the owner's answers. Section 12.8 where it names the code |
| `official-web-app/docs/design.md` | "The overlay on the game": the number, the field, the strip's button. The line "A short code was decided against" gets what has changed: the page opens first, and one number is good for one try |
| `docs/privacy.md` [Privacy] | "The overlay on your computer": `overlay-join.html` goes. What is sent and kept stays as it is |
| `docs/compatibility.md` [Compatibility] | "The overlay beside a page": the browsers' versions in which the joining was tried, and by what |
| `docs/release-notes/upcoming/2027-01-02-an-overlay-started-while-the-game-is-already-shared-in-the-browser-is-connected-with-one-press-without-an.md` [User-Visible] | Under "Changed": how the overlay is connected |
| `docs/capabilities/official-web-app/overlay/`, `docs/capabilities/tools/overlay-program/` | By the skill `capabilities-create` |
| Not touched | `docs/plugins.md`, `docs/for-developers.md`, `docs/screenshots/` (their pictures show a joined overlay), `AGENTS.md` (the rules for reviews stay) |

## Every criterion

| Criterion | Step |
|---|---|
| 1 | 1, 4 |
| 2 | 1, 3, 5 |
| 3, 4, 7 | 1 |
| 5, 6 | 1, 2 |
| 8, 9, 19 | 3 |
| 10 | 1, 4 |
| 11, 14, 18 | 6 |
| 12 | 4 |
| 13, 15, 16 | 5, 6 |
| 17 | 1, 2, 7 |
| 20 | 3, 5 |
| 21 | 2, 7 |
| 22 | 1, and before the merge |
| 23 | 2 |
| 24 | before the merge |

## Verification

- **Before each commit:** `cargo fmt --all --check`, `cargo clippy --workspace --all-targets`, and `cargo run -q -p leafpeek -- check-rules .`, in `rust/`.
- **At the end, on Windows and on a Mac:** `cargo dev test`; `npm test`, `npm run test:browser` and `npm run test:program` at the root; `npm test` and `npm run test:full` in `official-web-app/`; `tcw validate`.
- **Before the merge:** `git diff --stat main -- web/library/src/share rust/approved.toml rust/Cargo.lock` is empty.
- **The order of the release:** the site goes online first. It takes numbers and the older overlays' codes. The overlay is released after it.
- **No test shows** the browser's real question, how long a player may think about it, the number on the running game, and a Mac with the game. These are in the QA plan, a comment on this item. Until then `docs/compatibility.md` says "Untested" for them.

# Implement, round 1

Built on 31 December 2026 on the Windows computer, one step after the other, each on a branch of its own. The session on the Mac reviewed each step and merged it.

## What was done

| Plan's step | In main with | What |
|---|---|---|
| 0 | no code | Three trials: a large body through Next.js, the lock on both systems, and the time that a report takes. Their numbers are in the item's comments |
| 1 | 915a58f64 | The Development plugin in a package of its own, `rust/development/` |
| 2 | 15d738bb9 | The plugin reads no disk: the host tells it of the tasks. Each request has a number, and one program alone collects into a data folder |
| 3 | cf779cf6e | Tasks and results say which pictures they need or hold: the game's own, or a browser's |
| 4 | 8c12cc586 | What is given out is searched for LeafPeek for development, by both build tools and before a deployment |
| 5 | bc7349a3c | `leafpeek-keeper` (`rust/keeper/`), which saves with the collector of `leafpeek run` |
| 6 | e9ff301d4 | The page's program for development, and a worker that sends what it collects to the local site |
| 7 | 75cebca5a | `npm run dev` is development mode: the site's door, the keeper behind it, and the documents |
| 8 | this round's branch, `next-development-whole` | The whole way in one test, the numbers, and the two terms |

What each step changed from its plan stands in the plan, under "As it was built".

## The criteria

| | Shown by |
|---|---|
| 1, 2, 14 | `official-web-app/test/browser/development.test.ts`: the real `npm run dev`, reader and keeper, and a made-up overlay. With `--plain` the panel is not there |
| 2 byte for byte, 3, 4, 8, 10, 12 | `rust/keeper/tests/keeper.rs`, and the collector's tests in `rust/host/src/collecting/` |
| 5, 17 | The tests of `rust/development/` and `rust/host/src/collecting/tasks.rs` |
| 6 | `rust/web/src/development.rs` |
| 7, 15, 16 | `official-web-app/test/plain/results.test.ts`, `only-results.test.ts` and `test/browser/results.test.ts`. Ctrl+C was run on the Mac, and a site ended by force on Windows |
| 9 | The tests of both build tools, and `test/two-builds/` |
| 11 | `development.test.ts` with the real keeper; `test/plain/results.test.ts` with one that hangs, ends or is not there; `tests/browser/development.test.mjs`; the panel's own tests |
| 13 | `tests/browser/measure/report.mjs`, by hand; the numbers are in the plan, step 8 |
| 18 | The documents, in steps 3, 5 and 7 |

## Tests

At the last commit of step 8, on Windows, 0 failed in each:

| | Passed | Left out |
|---|---|---|
| `npm test` at the top | 2,113, and 117 of Node's | 4 |
| The site's `npm test` | 1,184 | 11 |
| The site's group `dev`, which starts `npm run dev` | 9 | 2 |
| `cargo test -p leafpeek-dev --test repository` | 71 | 0 |

- This computer has no Chromium of Playwright's, so the group `dev` ran in Edge without a window, through a change that is not committed.
- Step 8 changes no Rust. The whole Rust run and `npm run test:full` were last made for step 7, on the Mac at a29f75170: 1,922 passed and 28 left out; 139, 622 and 172 passed with 5 left out, and the group `dev` 8 with 1 left out.

**Seen to fail:** the whole-way test was written after the code, so three faults were planted in the worker, one at a time: it kept a copy of the request in the browser, it wrote the request into the log, and it dropped an answer that came after the panel had given up. Each was caught by the check that is meant for it.

## What the plan or spec got wrong

- **The late answer as the plan had it would have shown nothing:** a late answer that is dropped is made good by the next one, whose count holds both. The test now looks between the two.
- **LeafPeek's log is not in the browser's kept data,** as criterion 14 supposes. It goes to the console, which is searched.
- **Criterion 2 asks for equal bytes.** Between a made-up game and the saved file that holds only within 6 of 255, since the browser changes colours on the way. Equal bytes are tested from the keeper's input to the file.
- **The step that takes the picture is not all that a report costs:** the picture goes to the browser in a later step. Both are measured, and their sum is held against the limit.

## Records

- Terms: `frame/recording/collection-task` and `frame/recording/report` say which pictures they ask for or hold. The three capabilities were changed with step 7.
- `docs/browser-reader.md` has the measurement. The other documents came with steps 3, 5 and 7. No release note: no player and no author of a plugin notices.

## Left out

- Longer recordings from the browser: they are the item `2026-12-23-web-app-recordings-of-the-shared`, which waits for this one.
- No try with the real game. That is what the QA plan in the comments is for.

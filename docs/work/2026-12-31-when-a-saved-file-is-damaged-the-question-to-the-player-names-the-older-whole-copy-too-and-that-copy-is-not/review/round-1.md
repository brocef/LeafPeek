---
verdict: accepted
judges: 1
---

# Review, round 1

The code was reviewed by Codex (twice, the second time on the last change) and by an agent that had not written it. Both ended with DONE and without a MUST. The lead read the changes to `pair.ts`, `store.ts`, `keeping.ts` and `messages.ts` too.

## Checks, 1 January 2027, on 2a9be556b with the new Debugger from `main`

Mac: Rust 1,988 passed, 28 left out; npm 1,939 + 51 + 328 + 580 and 126 in Node; browser suite 203, 2 left out; the site 1,203, and `test:full` 139 + 622 + 172 + 10 with 6 left out; formatting, clippy, the wasm build and `check-rules` clean. Windows, on bbc74c69f before `main` was taken in: npm, the site's near tests, `repository` and 181 browser tests, none failed.

## Criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| 1, the repair | met | `pair.test.ts:561`; the runs by chance |
| 2 to 11, what is told, taken, refused and deleted | met | `pair.test.ts`, `keeping.test.ts`; 103,150 runs by chance after the last change, none broke a rule |
| 12, the words | met | tests of `other-copy.ts`, `sharing.test.ts` |
| 13 to 15, real presses in Chromium | met | the browser suite and the site's `share.test.ts` |
| 16, a reading that fails once | met | six tests that failed before the change |
| 17, a file that fails only at the second reading | met | `pair.test.ts:950` |

## Findings and what became of them

- **No word of a whole older copy when a file fails only at its second reading** (agent): mended.
- **412 files lost without a word in runs with failing readings** (agent, unsorted): sorted case by case. One cause needed a single fault, and it was older than this item: one failed reading counted as damage. Mended by a second try. What is left needs the same file to fail twice in a row, or two faults.
- **Two sentences that were not exact** (agent): mended.
- **The made-up store saves on a closed connection, and one test's name says too much** (Codex): about tests alone, left for the next change there.

## Records

`apps/reader-in-browser` and `official-web-app/kept-between-visits` say what the code does.

## For QA

Hard to bring about by hand, since a browser's files have to be damaged. The words on the card are what a person can judge; the wide picture was made by the browser test.

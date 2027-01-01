---
verdict: accepted
judges: 1
---

# Review, round 1

The code was reviewed by Codex in two halves (steps 1 to 4, and 5 to 7), and by an agent that had not written it. All ended with DONE and without a MUST. After the last of these reviews only tests changed, and the lead read those changes.

## Checks, 1 January 2027

- **Mac:** on 420ab994b Rust 2,000 passed, 28 left out; the site 1,280; formatting, clippy, the wasm build and `check-rules` clean. On 034347aa3, after which only tests changed: npm 1,961 + 51 + 328 + 581 and 126 in Node; browser suite 213, 2 left out; the site's `test:full` 139 + 622 + 177 + 10 with 6 left out.
- **Windows,** on 420ab994b: Rust 1,969 passed, 26 left out; npm 1,961 + 51 + 327 + 579 and 122 in Node; the site 1,269; the browser suite in Edge 194, 21 left out (Firefox and WebKit). `test:full` needs Docker and ran on the Mac alone.

## Criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| 1 to 3, 5, 7, the program | met | the tests of `rust/web/src/page.rs`, with the Tracker in TypeScript; the answer books are unchanged |
| 4, plugins from files | met | `rust/web/src/shut_in/tests/loaded.rs` |
| 6, after a fault | met | `reading.ts` looks again; seen by the agent |
| 8 to 12, the library | met | its tests, and `tests/browser/looking.test.mjs` |
| 13 to 16, 19, 20, real presses | met | `official-web-app/test/browser/share.test.ts` |
| 17, 18, 21, 22, all ways in and out | met | `sharing.test.ts`; 4,997 evenings by chance by the agent, and 300 that stay as a test of the site |
| 23, documents and records | met | both reviews; `tcw validate` clean |

## Findings and what became of them

- **A false "cannot see the game" when the last save takes longer than 5 seconds** (agent): mended, with a test.
- **Another tab that asks during the question "Go on" was not heard** (agent): mended, with a test.
- **"Press a button to start it again" in the check, where nothing has to be started** (agent): mended.
- **One branch without a test** (agent): has one.
- **A browser test that claimed more than it checked** (Codex): it compares all files of the other plugins and every row of the records now, and sees the new visit after Start.
- **Three Rust tests that leaned on the old Tracker** (the whole run): mended. The one on the kept files plays the plugins that the page shuts in, and its control shows that the same clicks reach them in a LeafPeek that begins.

Not checked: whether players understand the new button. That is for the owner's QA.

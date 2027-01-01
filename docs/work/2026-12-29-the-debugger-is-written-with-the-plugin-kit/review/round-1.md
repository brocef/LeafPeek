---
verdict: accepted
judges: 1
---

# Review, round 1

Steps 3 and 4 were reviewed by Codex and an agent, step 6 by both, and the deletion by both, each time by an agent that had not written the code. The last two reviews, of the deletion, ended with DONE and without a MUST.

## Checks, 1 January 2027

- **Mac,** on 7bb29695d: Rust 2,000 passed, 28 left out; npm 1,961 + 51 + 328 + 591 and 135 in Node; browser suite 213, 2 left out; the site 1,281 and `test:full` 139 + 622 + 177 + 10 with 6 left out. On 809bb6ff7, with the mends, all near tests once more.
- **Windows,** on 809bb6ff7: Rust 1,972 passed, 26 left out; npm 1,961 + 51 + 327 + 614 and 131 in Node; the site 1,270; the browser suite in Edge 194, 21 left out (Firefox and WebKit).

## Criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| 1, 2, 4, the books | met | `plugins/test/debugger-book.test.ts`, by sources and built file |
| 3, the old book | met | `git diff f3eac636b` on it is empty |
| 5, planted faults | met | those of steps 3 and 4, and 26 more by the last reviewer, of which 24 were noticed; for one of the other two there is a test now, the other changes nothing wrong |
| 6 to 8, apart from the core, and on and off | met | the browser suite; `only_what_it_reads.rs` |
| 9, `leafpeek run` | met | `rust/leafpeek/tests/with_node.rs` |
| 10, copies of the helpers | met | the kit's tests |
| 11, measured | met but for one number that cannot be told | the comment of 1 January 2027, 12:19 UTC; the owner's 12.1 for the memory |
| 12, the folders are gone | met | `git grep` gives `TURNED_OFF_ONCE` and tests alone |
| 13, no test without a successor | met | the table in the comment, checked row by row by Codex |
| 14, no package from outside | met | no line in `approved.toml` or the lock file is new |
| 15, the full runs | met | above |

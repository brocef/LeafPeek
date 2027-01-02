# Implement, round 2

1 January 2027, on the branch `kit-database-4` in the worktree `.claude/worktrees/kit-database-4`. It answers `review/round-1.md`, which rejected round 1 for criterion 2 and the guide on `"journal"`. **The product's code did not change:** only tests, the guide and this item's documents.

## What was done for each finding

**Criterion 2: one file of cases, all of it in every place.** `tests/plugin-database.json` has 23 cases now, and none is left out in Chromium, Firefox, WebKit or Node.

- **`"not usable"`** is a case: a file of a newer format, and one with a function that SQLite does not have here.
- **`"damaged"` and `"journal"`** are two cases with files that lie there beforehand. Together they have every reason that the table of section 1 names, and each file is compared before and after.
- **`"over"`** is three cases: it was closed, somebody else changed the file, SQLite's program broke.
- **`"full"`** is two: a change without room, and a hand-over without room. Both run in all three browsers in a test of their own, where a file of nearly 180 MB leaves 200,000 bytes.
- **Added besides:** `"not saved"` from `close()`, `size` and `most`, a `whole` with an `async` function, and a row of more than 1 MB.
- **What a plugin cannot bring about by itself in a browser** the test does for it. Criterion 2 names the four things, with the date. One clause is not in the file, `"refused"` for want of `database: true`; another plugin shows it, now in WebKit too.

**The guide on `"journal"`.** It has a line of its own in the table and a paragraph: open the file once with the program that left the journal; `move` is no way out; remove both only when the file is given up. A test in `database.test.ts` shows that `open` fails again after the move, and works once the journal is removed.

**"A text 1 MB"** is now "A row has at most 1 MB", with the error that comes. The table's line on `"too much"` names it too.

**`npm run build:store`** needs Rust and a Clang that can make WebAssembly: said, with a link to CONTRIBUTING.md.

**`auto_vacuum = full`:** the sentence is there.

## Seen failing

| What was wrong on purpose | What noticed it, in Node and in all three browsers |
|---|---|
| A closed database says `"refused"` | `"over"` after it was closed; `"not saved"` from `close` |
| Another version of the file is not looked at | `"over"`, somebody else |
| A broken program says `"refused"` | `"over"`, the program broke |
| A file that ends within a page is let through to the next check | `"damaged"` |
| A `-wal` beside the file is not looked at | `"journal"`, and the test of moving the file aside (Node alone) |
| `"not usable"` is called `"damaged"` | `"not usable"` |
| Changes are taken after a hand-over without room | `"full"`, the hand-over |
| `most` is 0; an `async` function is taken | the cases on numbers and on `whole` |

- **The older case on `"full"`** failed in all three browsers while the test left too little room.
- **The row of more than 1 MB** failed in Node with sizes just below the limit. In the browsers it was only seen passing.
- **The missing line in WebKit** failed with a wrong expectation.
- **The comparison of a file before and after** failed with made-up answers, one that changed and one that was missing.

## Test results

On the Mac, run after the last change of tests and guide. Nothing failed, and nothing was skipped.

| | |
|---|---|
| The kit's tests | 584 passed; type checks clean |
| `tests/browser/plugin-database.test.mjs`, three browsers | 19 passed |
| `tests/node` | 154 passed |
| `cargo test -p leafpeek-dev --test repository` | 72 passed |
| `tcw validate`, `leafpeek check-rules` on this folder | clean |

Not run: the whole suites, and anything on Windows. Rust, the library and the built files are as they were.

## What the spec or the plan got wrong

- **Criterion 2** said "every line" and not how a browser gets there. It says so now.
- **The plan** said that the browsers run the cases without four. It has a dated correction.
- **The first tries of the new tests were wrong, not the product:** LeafPeek takes no lower number of a hand-over for the same file name, so the case on somebody else's change has a name of its own. And the Market Analyzer makes its store at the start, which took 92 kB of the room that the test had left.

## Left for a decision

**The kit's sentence for a row that is too large** does not help: "string or blob too big. Nothing of it was kept. Change fewer rows at once". Better: "a text or a row would have more than 1,000,000 bytes. Nothing of it was kept. Divide it into several rows". The kit would have to tell this error from the others of `"too much"`, so it is more than another text, and was not changed.

## Records

No capability and no word of the taxonomy changed.

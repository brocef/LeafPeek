---
verdict: rejected
judges: 1
---

# Review, round 1

1 January 2027, by a reviewer who wrote none of it and could only read and run tests. Whole report below. What implement must do: criterion 2, and the guide on `"journal"`; the three points under "May follow" are mended in the same round.


**Recommended verdict: `rejected`, `judges: 1`.** The only reason is criterion 2, which is not met as it is written. I found no fault in the product's code. The mend is some test cases, and I suggest two sentences in the guide with it. The stage allows `accepted` only when every criterion is met, or is not checkable with a reason why that does not matter.

I looked at the worktree at 16b865f10. `main` differs from it only in the item's own two files.

## What I ran
All on the Mac, heavy runs through the lock. Nothing failed, and the worktree is still clean.

| | Result |
|---|---|
| `plugin-database`, `plugin-ways-out`, `plugin-goes-wrong`, `plugin-apart` (browser) | 46 passed, 2 left out: WebKit over https takes no test certificate |
| `room.test.mjs`, the 199 MB store only | passed |
| five files of `tests/node` | 47 passed |
| `database.test.ts`, `database-orders.test.ts` | 228 passed |
| three test files of the library (room, plugins, loading a plugin) | 163 passed |
| Rust: `kit-store`, `files`, `web`, `host` | 52, 58, 203, 247 passed |
| fmt, clippy, `check-rules` (worktree), `tcw validate` | clean |

I did not run the whole suites, anything on Windows, or the measurements.

## Criteria

| C | | Evidence |
|---|---|---|
| 1 | met | `plugin-database.test.mjs` compares each table with `node:sqlite` in three browsers; `database.test.ts` and `plugin-in-node.test.mjs` for Node |
| **2** | **not met** | See finding 1 |
| 3 | met | "ends after the first piece …": old file by its sum, and the new one with 4,000 rows. Node: ended by force five times |
| 4 | met | 200 changes in three browsers, in both storage copies. There the comparison is with the kit in Node; `kit-store/tests/parts.rs` compares with SQLite's own `serialize`. Storage is compared after each visit, not after each change |
| 5 | met | 24,576 bytes written with 123 MB |
| 6 | met | All six files refused with their kind, and unchanged in both storage copies, in three browsers |
| 7 | met | `shut_in/tests/databases.rs`: 19 wrong second pieces, and refusals with the first piece before anything gathers |
| 8 | met | "a full database says so …". **Settings are tried in a browser after all:** `room.test.mjs` keeps settings and sessions beside a full 199 MB store, though by the Rust Market Analyzer. `tests/room.json` has the rule |
| 9 | met | Three endless statements took 15.0 s in each browser, so 5 s each; no new start. Sort and answer give `"too much"` |
| 10 | met | Rows over a reload in Chromium and Firefox; the error names the line in browser, Node and tests; `host/tests/loaded.rs` and `load-plugin.test.tsx` for the player's word |
| 11 | met | `plugin-ways-out` passes; only "WebAssembly from bytes" changed |
| 12 | met | `database.test.ts`, "the clock of SQL is the kit's" |
| 13 | met | Compared with the commit before step 1: no new package. `approved.toml` changed one reason only |
| 14 | met | 1,334,495 bytes, 387,596 with brotli; not loaded without a plugin that asks |
| 15 | met | `example-plugins.test.mjs` runs the example and the guide's copy |
| 16 | met | The spec has the numbers and names the one miss (Node, 179 MB, Mac: 464 of 400 MB). Mac browser rows that I compared agree with the raw output. Windows was measured in Edge, not Chrome |
| 17 | met | The browser test compares bytes at three moments; also at the reader and on the disk |
| 18 | met | Lost answer, taken and not taken, and somebody else's change, at all three ends |
| 19 | met | "after LeafPeek's program broke …" |
| 20 | met | Turned off during the check in Chromium; the 60 seconds and staying off in `slow_start.rs` |
| 21 | met | `slow_start.rs`: 30 seconds, the third second, and 10 without the line |
| 22 | met | Two plugins in `databases.rs`; the kit's side in `database.test.ts`; the page's words in Chromium |
| 23 | met | `plugins.test.ts`, `plugin-apart.test.mjs` |
| 24 | met | Shared case, in three browsers too; `statements.rs` |
| 25 | **not checkable as written** | The measurement stops at 60 seconds, and the worst calls in WebAssembly and in JavaScript both pass that. So "no longer than" cannot be shown. It does not matter: JavaScript, which every plugin has, already goes on past the limit in both browsers. The numbers stood in the item before the policy changed |
| 26 | met | `parts.rs` (elsewhere, shorter, twice) and `database.test.ts` |
| 27 | met | `parts.rs`, "no look within a transaction" |
| 28 | met | The spec has 34.2 ms at most, limit 100. Not measured again by me |
| 29 | met | Started anew once in Chromium after a large sort; `started_anew.rs` has the late row, the log line, no count, not before ready, not twice |

## Records
All six say what the code does: `plugins/write-one`, `plugins/load-from-file`, `host/isolation`, `plugin-database`, `app/manifest`, `plugin-kit`.

## To mend before acceptance
1. **Criterion 2.** It asks for one file of cases with every line of both tables, run in three browsers and Node.
   - `"not usable"` is in no case of `tests/plugin-database.json`. Only `database.test.ts` has it, so no browser tries it.
   - Four cases are left out in browsers. `"damaged"` and `"journal"` are covered there by criterion 6. `"full"` is tried in Chromium alone, and `"over"` in no browser.
   - **Suggested:** make the closed half of the `"over"` case its own, lay a "not usable" file among the spoilt ones of the browser test, and try `"full"` in all three. What no plugin can do in a browser needs a dated sentence in the criterion, as criterion 25 got.

2. **The guide's advice for `"journal"`** (`docs/plugins.md:515`). I would mend it in the same round.
   - It says that `files.move` can put the file aside. I tried it: the journal stays under the old name, and the next `open` of that name fails with `"journal"` again, until the plugin removes the journal.
   - It also parts the file from the journal by which SQLite could repair it. The kit's own error rightly does not advise this.

## May follow
- **"A text 1 MB" in the guide is really the limit of a whole row.** Two texts of 600,000 bytes in one row are refused, and so is one of exactly 1,000,000. The error is `"too much"` with "Change fewer rows at once", which does not help.
- **`docs/plugins.md:759`** says that `npm ci` and `npm run build:store` are enough. It also needs Rust and a Clang that can make WebAssembly.
- **The guide leaves out** that a file with `auto_vacuum = full` does become smaller, which section 8 of the spec lists.

Otherwise "A database" agrees with the code. I tried `returning`, `?/2`, `last`, the `like` limit, the allowed pragmas, `whole` with a promise, and the open file.

## Beyond the spec
Nothing that the plan does not name. `leafpeek-dev kit-reader` is a new command for the tests, and `built.rs` now looks at more built files.

## Claims of the implement round that I could not confirm
- The whole runs and their counts on both computers, the containers, and the reviews.
- All numbers from Windows; I did not look for their raw output.

What the round says of the time after 3946590384 is right: only the kit in Node, tests and texts changed.

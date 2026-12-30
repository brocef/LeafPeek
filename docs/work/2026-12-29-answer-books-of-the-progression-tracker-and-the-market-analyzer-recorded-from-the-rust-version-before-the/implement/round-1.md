# Implement, round 1

Branch `next-plugin-books`, worktree `.claude/worktrees/plugin-books`. Not merged.

## What was done

| Book in `rust/books/` | Runs | Messages | Bytes, packed | Bytes, unpacked |
|---|---|---|---|---|
| `tracker-played.jsonl.gz` | 488 | 21,645 | 521,192 | 12,178,416 |
| `market-played.jsonl.gz` | 37 | 5,392 | 454,034 | 6,851,466 |

1. **Form, player, comparison** (plan steps 1 to 3): `rust/dev/src/played/`, and `rust/market/src/proof/watched.rs` for the database's rows.
2. **Tracker** (steps 4 and 5): the 91 runs as messages; 375 runs of the counting rule shown to the whole plugin; evenings by hand with all 12 kinds of events, in and outside a web page; 12 evenings by chance.
3. **Market** (step 6): "To sell", drags, "Character Info", shops without a seller's name, labels that follow a row, a verdict that follows a description; 11 evenings by chance.
4. **Commands** (step 7): `leafpeek-dev write-played [tracker | market]` and `leafpeek-dev played <book>`. `cargo dev test` compares both books. A test writes each anew and compares the bytes.
5. **Faults** (step 8): `rust/books/faults-played.md`. The tracker's book notices 594 of 707, the market's 164 of 211 in the newer files. Each of the others has its reason there. No planted fault is left in the code.

No fault was found in either plugin, and no plugin's behaviour was changed.

## Test result

`cargo dev test`, whole: 1,326 tests passed, 0 failed, 20 left out, 126 test programs and 41 books. Clippy and the formatting are clean, the build for the browser works, `check-rules` and `tcw validate` pass.

**Not run:** anything on Windows, and Python's tests (no Python was changed).

## What the plan and the spec got wrong

- **Tests:** the plan had them in `dev/tests/`. A program's modules cannot be reached from there, so they are in `dev/src/played/tests.rs`. The plan is corrected.
- **Faults needed far more runs than planned.** The 91 runs alone noticed 330 of the tracker's faults. The counting rule had to be shown to the whole plugin, and evenings by chance had to be searched for.
- **The host keeps values that are no longer read,** with `visible` false. The first evenings left them out, as the plan did not say.
- **The market's descriptions lacked their part `equipment`,** so no verdict was ever drawn beside one, which criterion 4 asks for. A fault planted by hand showed it. The test now asks for it.
- **`laid`** is a field that the kit's spec does not have in its section 13 (this item's spec says why). That spec has to take it over.

## What the books do not hold

- **A verdict with a price for making the piece.** Those here say that no price was seen yet. The older books of the market have the others.
- **All ways to place labels beside a row.** `analyzer/labels.rs` is guarded by the older books, which the new one does not replace: alone it notices 65 of 137 faults there.

## Records

`capabilities.yaml` is empty: no player notices anything. Documents changed: `CONTRIBUTING.md` ("Answer books"), `rust/books/tests-tracker.md`, `rust/books/faults-played.md`. No other documentation entry fires.

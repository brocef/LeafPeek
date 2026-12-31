# Implement, round 1

Built on the branch `next-browser-windows`, in the worktree `.claude/worktrees/browser-windows`, with main at e931e971c joined. It is not merged. It answers no rejection: the findings of the code review, by an agent and Codex at 2c6bf7e25, came before this round.

## What was done

| Plan's step | Commit | What |
|---|---|---|
| 1 | 46d699eee | `rust/picture/src/sent.rs`: pictures as Chrome sends them. `Finder::near_places` gives every near place |
| 2 | c72505047 | The window "To sell" is read from a browser |
| 3 | in main before, 7da0a22fe | The item's place in a description, on the branch `next-item-place` |
| 4 | c72505047 | The dragged item, with the fields `near` and `at_description` |
| 5 | b5a195b6d | The rule follows a drag from a browser; an item no longer outlives its window |
| 6 | 3a958ad0a, 1e3b1bc60 | Time in a web page (`resources/measures.md`) |
| 7 | 3a958ad0a | Documents, records and the release note |
| 8 | below | The checks |
| after the review | afc99e067, e156430b5, ee3046db9 | The findings, below |

## The findings of the review

All were checked against the code, and all were right.

- **A wrong item.** Off the blocks of colour, a dragged item's own slot could be ruled out for a few pixels. An Orihalcon Ingot was then taken for a Silver Ingot. With 1 to 4 such pixels the slot is unknown now. `rust/reader/tests/dragged_item.rs` drags all shipped items, in all eight ways when asked for. `rust/market/tests/to_sell_drags.rs` goes from the picture to the name.
- **A hand still on the slot that it picked from** ends the last item too.
- **A click on the window ends nothing.** The first mend of the point above ended the lines where the window lies over a slot. In the recordings, as Chrome on Windows sends them, that cost one opening its lines: a pointing hand on the window was taken for a closed one. Both are mended in the reader, and `resources/measures.md` has the numbers.
- **The release note and the guide** say where the counts come from, and that no drag was followed in play.
- **The spec's risks** name two more: the limits were set and proved on the same pictures, and a picture without a shop pays for the search too.
- **The comparison with Python** (`rust/dev/src/engine.rs`) leaves out repeated areas only once the dragged item was read.
- **The played book** has the added drags in runs of their own. The 268 old runs differ by the two new fields at most (`resources/played-book.py`).
- **A picture that is read late** stands in the design. The limit of 0.6 seconds stays.
- **The count of 49 pictures** is compared only where all 400 pictures of that evening are. LeafPeek's own captures, whose names end in `-own`, are passed over. This test and its neighbours fail where they looked at nothing: on Windows it had known none of the names, and passed.

## Test result

On 31 December 2026, on a Mac, at b088bc59a. Only records came after it.

| Command | Result |
|---|---|
| `cargo dev test` | 1,716 passed, 0 failed, 25 left out |
| `npm test` | 1,831 passed, 0 failed |
| `npm run test:browser` | 102 passed, 0 failed, 2 left out: WebKit takes no certificate of the tests' own |
| `cargo fmt`, `cargo clippy`, `check-rules`, the build for the web, `tcw validate` | no complaint |

**Asked-for tests,** over the owner's recordings and pictures, at b088bc59a: 6 of 6 openings at 4 pictures a second and 7 of 12 at 2 in each of the eight ways, 7 of 22 in the real pictures from Chrome, none wrong. The window is in 49 of 546 pictures. These are the numbers from before the review.

**Planted faults** after the review: without the limit of 4 pixels, three tests fail. Without the hand on a slot, and without the condition in the comparison, one each. All were taken out again.

**Two planted faults were noticed by no test:** leaving out the pixel round the hand, and not blurring the picture in the description. Neither changed a result over the shipped items. Both steps stay, as the spec has them.

## What the plan or the spec got wrong

The spec is corrected in each place.

- **Pixels near the empty colour:** 14 was too narrow and ruled out own slots in 17 of 808 made drags. It is 20.
- **Where the closed hand is looked for:** the shop and the inventory alone lost a real drag. It is the whole picture.
- **"One ruled out wrongly could give a wrong one"** stood in the spec, and a test called it harmless. The review proved the spec right.
- **A closed hand without a slot that fits or a description** was said to be a click. It can be a hand on its slot, and that ends the lines now. A hand on the window itself is on no slot, so a click there ends nothing.
- **`market-played.jsonl.gz`** was counted among Python's books. It is not one, and was written anew.

## Records and documents

- **Capabilities** changed: `plugins/market-analyzer`, `reading/player-shops`, `reading/inventory`. No term.
- **Documents** changed: `docs/design.md`, `docs/plugins.md`, `docs/bundled-plugins.md`, `docs/compatibility.md` and the release note.

## Left open

- **Windows** ran at c767a5fe7 without a failure, but not since main was joined again.
- **A real drag from a browser,** and any real picture of the window from Chrome on a Mac.
- **With `--less`** only parts of every second picture are sent, so a drag can get lost. By the code that gives no wrong item; it was not tried.

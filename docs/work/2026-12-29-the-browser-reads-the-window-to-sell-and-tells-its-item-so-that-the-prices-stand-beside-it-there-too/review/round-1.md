---
verdict: accepted
judges: 1
---
# Review, round 1

**Who reviewed.** An agent that did not build the change, and Codex, both read 2c6bf7e25. The orchestrating session read what was mended after them, and gave the verdict. This round was written by the builder, from both reports and from the runs below.

## The criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1. The window, drawn | met | `rust/reader/tests/to_sell.rs`: at its place, with the box on and off, with a covered title, and two are none, in all eight ways |
| 2. The window, real | met | Asked for: 49 of 546 pictures, its box told in all; one of the 546 is LeafPeek's own capture. In 9,561 pictures of other recordings it is nowhere. On Windows 14 pictures with the window, all rightly found |
| 3. The dragged item, drawn | met | `rust/reader/tests/dragged_item.rs`. A slot with 1 to 4 impossible pixels is unknown since the review |
| 4. Never ruled out wrongly | met | Asked for: 42 pictures of a drag in each of the eight ways, and 808 made drags in each way. No own slot is ruled out |
| 5. The picture test | met | `rust/market/tests/to_sell.rs` over the 101 shipped pictures, and asked for over the owner's learned ones: 81 |
| 6. The rule on made recordings | met | Asked for: 6 of 6 openings at every picture and 7 of 12 at every second, in each way. 98 of 100 at 4 a second with pictures up to 0.05 seconds off; 58 at 2. None wrong, also with pictures missed |
| 7. The rule on the real pictures | met | Asked for: 7 of 22 openings, by the names that the measures list |
| 8. Two boxes, one with a maker's line | met | `rust/reader/tests/dragged_item.rs`, in the game's own pictures and in a browser's |
| 9. Nothing else moves | met | The answer books agree in `cargo dev test`. The three recordings read in LeafPeek's own capture as before: 6 of 6 and 11 of 12 |
| 10. The lines | met | `rust/market/tests/to_sell_lines.rs` |
| 11. Time in a web page | met | 24.4 and 22.6 ms in half of the pictures, 29.9 and 28.8 in 95 of 100; other shops no slower. Measured at 3a958ad0a, and not repeated |
| 12. An item does not outlive its window | met | `rust/market/src/to_sell.rs` and `rust/market/tests/to_sell_drags.rs`, in both kinds of pictures |

- **Criterion 11 was measured before the last mends.** They look for the window "To sell" once more only while a hand without a description is over a slot, which takes under 1 ms in half of the pictures. So the limits hold by the numbers, but that was not timed.
- **Criterion 7 rests on pictures that came every 2 seconds** and were played as if they came 4 a second. That the item is named in play from a browser is shown by nothing yet.

## What the reviews found

Taken over, all in the implement round:

- **A wrong item,** proved by the agent: an own slot was ruled out for a few pixels, and a look-alike that had been described was named.
- **An item that outlives its window** under a hand that is still on its slot (the agent).
- **The release note and the guide** promised more than was shown (the agent). The capability `plugins/market-analyzer` had the same words, and was corrected with this round.
- **Three small ones** of the agent: two risks in the spec, and the comparison with Python.

Not taken:

- **Codex: an item stays known when the next window comes before any picture without one.** The rule ends everything already where two pictures are more than 0.6 seconds apart. What is left is a cancel, a new drag and its drop within that time, or within about 1.2 seconds after a picture that was read late. A lower limit would leave no room at 2 pictures a second. It stands in the design.

Codex found no defect in its other four questions: LeafPeek's own capture, the search that gives every place, missing fields, and the picture's edge.

Found after the reviews, and mended:

- **The first mend of the second finding** ended the lines where the window lies over a slot. The orchestrating session did not accept that. The recordings then showed that a pointing hand on the window was taken for a closed one from a browser: in 204 of 1,640 made pictures and in 5 of 49 real ones. Now in none.
- **A test that looked at nothing:** on Windows the asked-for test over pictures from a browser knew none of their names, and passed. It fails now with under 100 pictures or with no window among them, and so do its neighbours.

## The records

- `plugins/market-analyzer`, `reading/player-shops` and `reading/inventory` say what the code does: from a browser only with the interface at double size, and for the dragged item only in the player's own shop.
- No term changed.

## The runs

On 31 December 2026, on a Mac, at b088bc59a with main at e931e971c joined. Only records came after it.

| Command | Result |
|---|---|
| `cargo dev test` | 1,716 passed, 0 failed, 25 left out |
| `npm test` | 1,831 passed, 0 failed |
| `npm run test:browser` | 102 passed, 0 failed, 2 left out: WebKit takes no certificate of the tests' own |
| The asked-for tests of "To sell" and of the dragged item | 12 passed, 0 failed |
| `cargo fmt`, `cargo clippy`, `check-rules`, `tcw validate` | no complaint |

**On Windows,** at c767a5fe7, by the Windows session: Rust 1,634, `npm test` 1,770 and Edge 65 passed, none failed. In its own recordings no open window lost its item, and none was named wrongly.

## What no test can show, and qa has to

- **A real drag from a browser,** by the QA plan of 31 December.
- **Chrome on a Mac:** no real picture of the window was seen yet.
- **From Windows:** that the window is found in real pictures from Chrome is shown there. That its item is named from a browser rests on recordings of LeafPeek's own capture, sent as a browser would.

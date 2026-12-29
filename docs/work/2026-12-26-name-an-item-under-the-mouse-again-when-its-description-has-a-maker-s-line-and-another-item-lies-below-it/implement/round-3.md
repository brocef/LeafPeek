# Implement round 3: in Rust, with the box as a second witness

**Corrected by round 4:** this round said that it closed the last way to a wrong name. It did not. Round 4 has what the reviews found, the mends and the new numbers; those below are of this round's code and its narrower trial.

Branch `next-port-hand`, from `next-040`. Not merged. No Python changed.

## What was done

**The rule of round 2 is ported:** `rust/engine/src/learning.rs`, the new `rust/engine/src/resting.rs`, and `again` from the engine. Only looks reach it. A picture between two looks teaches nothing, as before.

**The box itself is a second witness.** Round 2 said that nothing in the pictures tells a late description from one with a maker's line. That was wrong. With the line the box reaches 24 rows higher, and the maker's name stands there in orange. `has_makers_line` (`rust/reader/src/descriptions/edge.rs`) looks for both. The hand counts only where the box agrees with it. Where that is not certain, the hand names nothing.

**One condition of round 2 went:** the special case for a hand that moves by the 24 rows while the description stays. The box contradicts the hand there.

## What the recordings show

All 8,200 recorded pictures were looked at; 1,199 boxes were found in them.

| | Share of the box's colours above the name | Orange pixels |
|---|---|---|
| 10 boxes with a line | 0.89 to 0.96 | 49 to 112 |
| the others | 0.29 at most | 19 at most |

The rule asks for 0.8 and 20 pixels to say "with a line", and for at most 0.5 to say "without". Between the two it says nothing.

## Random looks, made in Rust

12,000 looks over two slots that look the same: changed lists and tabs, repeated pictures, descriptions up to three pictures late. Each picture goes to two learners, one of which is not told where the hand is and so does what LeafPeek did before.

| | Right | Wrong |
|---|---|---|
| without the hand | 1,749 | 103 |
| the hand alone, without the box's word | 2,045 | 106 |
| **the hand and the box** | **2,013** | **103** |

**The hand adds 264 right names and no wrong one.** The numbers differ from round 2's, since the looks are drawn anew.

## The sweep: 231 places of the hand, in each of its four forms

| The mouse is on an item | Without the hand | Now |
|---|---|---|
| with the line, another item below | 374 of 924 | 853 |
| with the line, a look-alike below | 308 | 826 |
| without the line, another item above | 891 | 903 |
| without the line, a look-alike above | 264 | 721 |

The other slot was never named. The missing places have a closed hand, which can carry an item, but for 7 with the open one.

## Other checks

- **The 1,853 recorded pictures with an open inventory** read the same with the hand's place and without it.
- **Cost of `Learner::complete`,** one run each: median 0.46 ms with a description (0.35 with the new part switched off) and 0.49 without one (0.44). 95% are below 1.6 ms (0.9) and 1.0 ms (0.9).
- **The answer books of the engine** are equal to Python's, so no book holds this difference. It stands in the epic's list of wanted differences.
- **23 conditions broken on purpose:** a test failed each time. That found one ported test that did not reach its condition, now mended, and one check that could never matter, now gone.

## Tests, on the Mac

- `leafpeek-engine` and `leafpeek-reader` whole, the engine's books, and the repository's checks: all passed. clippy with `-D warnings` for reader, engine, web and dev; the build for the browser; `check-rules`; `tcw validate`.
- The Python tests stand in `rust/engine/tests/named_by_the_hand.rs`. The three long ones run with `--ignored`.
- **Not run:** the whole suite, anything on Windows, and the running game.

## Open

- **The 103 wrong names that are there with and without this** come from the older rule, where no slot is in doubt: a list changes under a resting mouse while the old description still shows. It needs a rule of its own (round 2, "Open").
- **The maker's line was recorded 10 times,** all with an orange name. A line in another colour would lose the name, not give a wrong one.
- **Over a very dark part of the game** the hand names nothing.
- **The name comes with the third look** in which the mouse rests, one later than elsewhere.

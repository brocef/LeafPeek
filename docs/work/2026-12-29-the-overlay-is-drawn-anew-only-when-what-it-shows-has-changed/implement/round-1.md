# Round 1

Branch `next-overlay-unchanged`, worktree `.claude/worktrees/overlay-unchanged`. Merged into nothing. It holds main as of 18cabc706.

## What was done

1. **Spec and plan** corrected by the review, in a commit of their own (694cbe899).
2. **The question to the canvas** (`Canvas::keep`). `Overlay::step` asks it every 0.1 seconds while nothing changed, and hands over the shapes only when it says no.
3. **The Mac's answer.** `rust/mac/src/keeping.rs` decides, without a call of the system. `canvas.rs` asks macOS, puts the windows in their order, and hides them through `hide`. `draw.rs` notes what macOS did not give or did not draw. A view knows whether it still has to draw.
4. **Windows**, one commit of its own (4cff883a4): `moved` puts both windows on top only when they do not lie right. If it is taken back, the second line of the release note goes too.
5. **The view for the overlay** (`Host::view_to_draw`) leaves out 6 names of the view and 7 of each plugin's entry.
6. Numbers, the design (sections 5, 5.3a, 12.8 and the review history), the release note, and two changed QA steps in a comment.

## Tests

- `cargo dev test`: 1310 tests passed, 0 failed, 20 left out, all answer books equal, Clippy clean. `check-rules .` and `tcw validate` are clean.
- With real windows on this Mac, started by their names: 10 tests passed, 6 of them new.
- `moved`: Rust differs from Python in exactly 417 of the 4,000 cases, each by the second form of the rule.

### Planted faults

48 faults, each alone; 47 were caught.

- **The loop:** 8. One, a clock that goes back, was missed at first, and a case for it was added.
- **The Mac:** 19. One has no effect: when closing forgets nothing, `keep` still says no, since the closed windows are not in sight.
- **Windows' rule:** 15, all by its table, 12 of them by the answer book too.
- **The view:** 6. Three of them only one of its two tests caught, so both are needed.

## Measured

The program of 28 December, with a stand-in for the game and the drawing in memory. Three runs of 30 seconds for each row, no limit on the pictures a second, medians; other work ran on the Mac. "Before" is main at 18cabc706.

| Scene | Screen | Same shapes drawn, before | after | New shapes, before | after | Drawing, ms a picture, before | after | View, ms a picture, before | after | All of LeafPeek's program, ms a picture, before | after |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Play | not Retina | 259 to 273 | 14 | 1 | 1 | 0.19 | 0.01 | 0.09 | 0.03 | 2.03 | 1.77 |
| Play | Retina | 257 to 258 | 14 | 1 to 3 | 1 | 0.38 | 0.02 | 0.09 | 0.03 | 2.87 | 2.45 |
| Player's shop | not Retina | 220 to 236 | 1 to 2 | 53 to 63 | 53 to 58 | 0.37 | 0.08 | 0.14 | 0.05 | 4.71 | 4.27 |
| Player's shop | Retina | 221 to 230 | 0 to 3 | 48 to 57 | 49 to 71 | 0.72 | 0.16 | 0.15 | 0.05 | 5.73 | 5.01 |

- **Criterion 9** holds in play: 14 drawings, where 18 are allowed, and the view takes a third of its time.
- **One run in the shop** drew new shapes 71 times, more than any run before. Nothing in this change makes shapes, but why that run had more was not looked into.
- **The numbers before are smaller than those of the spec's table** (0.4 to 2.0 ms a picture). The number of drawings is the same; each took less time.

One look alone, at the processor's full clock, two rounds: the whole view 0.039 and the smaller one 0.010 ms in a shop, 0.029 to 0.031 and 0.005 while hunting. The shapes were equal.

With 8 real windows a `keep` takes 0.13 ms. A `show` takes 0.29 to 0.31, and macOS draws after it: about 2 ms in all, with a wait of 1 ms in it.

## What the plan or spec got wrong

- **Closing** need not forget what was drawn (see the planted faults). It does so all the same.
- **The test of the view** needs one host in which every plugin is on and one in which only the made-up plugin is. With LeafPeek's own plugins on, `not_needed` stayed empty.
- **`rust/host/tests/drawings.rs`** has no new test. A host with the real plugins stands in `rust/dev/tests/pace.rs`, so the test is there.
- **"As often as today"** (criterion 3) is 41 times in 5 seconds at 20 looks a second, not 50: a tenth of a second is sometimes a hair more than two looks.

## Not proved

- **Windows:** nothing was run there, and `rust/windows/tests/own_overlay.rs` with its new live test was not even compiled, since this Mac has no Rust library for Windows. The rule itself was tested here.
- **The real game on either system.** `by_hand` was changed to count `keep` and `show` with the reasons, and compiles; a person has to start it.
- **Sleep, another screen, another colour profile:** the reasons are tested as a decision, not by such an event.
- **A font that macOS does not give, and a picture that it says it did not draw:** noted in the code, but only the missing place to draw is tested.
- **macOS' own time** for putting the windows together.

No record of the taxonomy or the capabilities changed. No package is new, and `unsafe` is new only in the live test for Windows.

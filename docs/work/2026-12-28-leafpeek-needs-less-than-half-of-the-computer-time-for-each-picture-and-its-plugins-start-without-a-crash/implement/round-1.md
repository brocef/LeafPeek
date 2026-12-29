# Round 1

Branch `next-faster`, worktree `.claude/worktrees/faster`. Merged into nothing.

## What was done

1. The search for exact places tests three values of each place, 32 places together (`rust/picture/src/find.rs`).
2. `View::copied` copies whole rows into room made once.
3. On a Mac a picture is taken over in one pass, from macOS' own bytes (`Taken` in `rust/mac/src/grab.rs`). One new `unsafe`, the borrow of those bytes in `capture.rs`.
4. A program is started without a copy of LeafPeek's process (`rust/mac/src/posix.rs`). One `unsafe` less.
5. Nothing was changed for Windows: `without_fourth` already reads only the game's area, in one pass, into a picture of the right room.

## Measured

Median of three rounds of the whole loop, with recordings in place of the game, on the owner's Mac. Milliseconds of processor time a picture, from cycles at 3.0 GHz; pictures a second with no limit. "Before" is the program of 0.4.0. Other work ran on the Mac at the same time.

| Scene | Screen | ms before | ms after | Pictures a second before | after |
| --- | --- | --- | --- | --- | --- |
| Ordinary play | not Retina | 10.3 | 3.4 | 9.7 to 12.6 | 14.3 to 14.7 |
| Ordinary play | Retina | 14.8 | 4.9 | 9.7 to 9.9 | 14.4 to 14.5 |
| A player's shop | not Retina | 13.9 | 8.6 | 9.7 to 11.4 | 10.4 to 12.4 |
| A player's shop | Retina | 18.2 | 10.6 | 9.6 | 10.2 to 10.4 |

The stand-in for macOS answers after 45 ms, so the pictures a second say little of a real game.

Memory of the main program after about 40 seconds, less the stand-in's own pictures, one run each: 234 MB before and 172 after; on Retina 201 and 180.

WebAssembly in Node, exact pictures: 6.1 to 1.7 ms in play, 8.2 to 4.9 in a shop. A browser's pictures, which keep their way: 6.7 to 6.5 and 11.5 to 11.0.

## That the answers are the same

- Old and new side by side in one program: 96 recordings and 2,276 single pictures, 12,273 pictures in all. 131,323 searches with 31,905 places found, none different. 21,650 pictures taken over, at both scales and all four places where blocks can start, none different.
- All that is read of 2,233 pictures of seven recordings gives the same checksum with the old and the new program. WebAssembly's answers for 80 pictures too, each read as exact and as a browser's.
- 24 planted faults: 23 were caught. The other one tests a value of the first pixel in place of the second's, which gives the same answers, only slower.
- `cargo dev test`: 1107 tests passed, 0 failed, 16 left out, with the answer books unchanged. Clippy, `check-rules rust/` and `tcw validate` are clean, and `leafpeek-web` builds for WebAssembly.

## The lost plugins

macOS' three crash reports name the copy of LeafPeek's process, before the plugin's program begins (see the spec). A small program that does the same lost 261 of 400 starts, and none of 400 when started the new way. The measuring did not cause it: it ran LeafPeek's own code for starting programs.

## What the plan or spec got wrong

- The form of the search that the trial had was slower than the old search in WebAssembly, so another one was built. With three values it is quicker than the trial on the Mac too.
- The first form of the pass over macOS' bytes took twice as long as it needed at one pixel to a point: the compiler makes a quick loop only when the bytes are taken apart in the loop itself.

## Left open

- Windows: the tests of `picture` and one measuring there. The search is shared.
- A run in the game on both kinds of screen: macOS' own time is in no number here.
- A plugin is no longer in a session of its own, only in a group. A program of a plugin that asks at the terminal itself is now halted, where it was refused before. This follows from what the systems say and was not tried.
- The tests in a real browser (`npm run test:browser`) were not run.
- If a shot lacks whole pixels in its last row, the place where blocks start could be told otherwise than before. macOS gives no such picture as far as is known.

No record of the taxonomy or the capabilities changed.

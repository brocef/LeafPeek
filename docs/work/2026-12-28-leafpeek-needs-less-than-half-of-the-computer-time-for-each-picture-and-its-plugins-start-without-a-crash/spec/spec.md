# Spec

## Capability changes

None: no record says how long a picture takes or how a program is started. What is read stays the same. `capabilities.yaml` is empty.

## Problem

1. **The search.** `Finder::at_most` (`rust/picture/src/find.rs`) tests one pixel of each place, 32 places together. Where that pixel's colour is common, as in the inventory's title, most pieces of a row are then looked at place by place.
2. **Taking a picture over.** On a Mac the bytes were copied out of macOS' copy, turned into colours, thinned to one pixel of four on a Retina screen, and cut below the title bar, each step through a picture of its own (`rust/mac/src/capture.rs`, `grab.rs`). The last copy grew as it was filled, and kept a third more room than it needs (`View::copied` in `rust/picture/src/pixels.rs`).
3. **Lost plugins.** macOS' three crash reports, of the very seconds of the three losses, all say the same: "crashed on child side of fork pre-exec", in `_notify_fork_child`, "os_once_t is corrupt". LeafPeek started a program with `pre_exec`, to give it a session of its own. Rust then copies LeafPeek's process (`fork`) and starts the program in the copy. The copy has one thread. If another thread of LeafPeek was just using macOS' notifications for the first time, the copy finds that half done, and macOS ends it before the plugin's program has begun. A small program that does the same two things at once lost 261 of 400 starts; without the copy, none of 400. So it is LeafPeek's fault, and not of code signing, memory or the measuring.

## Goals

- Less than half of the time for a picture in ordinary play on both kinds of screen, with the same answers.
- A kept picture takes the room of its pixels.
- No program is started by a copy of LeafPeek's process.

## Non-goals

- The search for near pictures (`near`), other than what it shares.
- Remembering where a window was found for the dragged item's search. After the faster search it would save about 0.25 ms at full clock in a shop, and 0.08 in ordinary play, and needs a new value in every place that makes a `Context` (17). Left out.
- Windows' `without_fourth`: it already reads only the area where the game draws, in one pass, into a picture of the right room. Nothing to mend.

## Design

**The search.** Of each place three values are tested: two of the first pixel and one of the second. A row of values is compared with each, 96 values (32 places) together, without sorting blue, green and red apart. So values that begin at a green or red are compared too, which can only make a piece look possible without need. Each place of a possible piece is then tested exactly, pixel by pixel, as before. The answer never rests on the first test alone. The way that sorts the colours first is as quick on a Mac, but slower than the old search in WebAssembly, which has no instruction for that (nor have Intel's processors).

**Taking over.** `Shot` holds macOS' own bytes. `Taken` notes which of them are wanted: the order of a pixel's bytes, the first pixel, every one or every other, height and width. `pixels` writes them once. One `unsafe` borrow of the bytes takes the place of a copy. A shot whose bytes end before its last pixel is refused with an error. Before, what was missing was read as black; macOS is not known to give such a shot.

**Starting a program.** `process_group(0)` in place of `pre_exec` with `setsid`. Rust then asks the system for the program directly (`posix_spawn`), if the program's file is given by its path. So LeafPeek looks for the file itself, as the system's own search (`execvp`) does: from the new program's folder, and in the `PATH` that it is given. It has the system try each file of that name in turn, so the system says what this player may run. When nothing can be started, LeafPeek gives the search's own error, and makes no copy then either.

A real program still sees the name that it was called by. A script does not: the system hands the script's path to the program that runs it, and that path is now always the whole one. So a script started by a path from its folder, or found through a `PATH` with such a path in it, sees its whole path as `$0` or `sys.argv[0]`, and a plugin that prints it writes the home folder's path into its log.

A program is then in a group of its own, and no longer in a session of its own. Ctrl+C in the terminal still reaches LeafPeek alone, and a program still ends with all that it started. One thing differs: a program that asks at the terminal itself, as `ssh` does for a password, was told that there is none, and is now halted by the system, since it is in the background (tried in a made-up terminal). `docs/plugins.md` says so.

macOS could start a program in a session of its own without a copy (`POSIX_SPAWN_SETSID`), but Rust's `Command` does not offer that. Calling `posix_spawn` directly would mean writing again what `Command` does with the streams, the environment, the folder, the signals and the waiting, nearly all of it `unsafe`. So the group stays.

## Acceptance criteria

1. For every stored recording and picture, the old and the new search give equal lists, and the old and the new takeover equal pixels, at both scales and each of the four places where blocks can start.
2. The answer books pass unchanged.
3. Tests with made pictures compare both with a plain search and a plain copy: sizes around 32, 64 and 96 places, one colour and many, corners, one value off by one, and rows with more bytes than pixels. Planted faults fail them.
4. The build for WebAssembly gives the same answers, and is not slower.
5. A test counts the copies of its own process while programs are started as plugins are, and finds none.
6. Cycles for a picture in ordinary play fall by more than half on both kinds of screen.

## Risks

- macOS' memory is read in place. It belongs to the shot and cannot be changed, so it lives as long as it is read.
- A plugin of a player's own that asks at the terminal: see above. None that comes with LeafPeek does.
- macOS' own time for a picture is in no number here. Only a run in the game shows it.

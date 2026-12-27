# Write LeafPeek's core in Rust in place of Python

LeafPeek's core, which finds and reads the panels in the game's pictures, is written again in Rust: compiled for the desktop, and compiled to WebAssembly for the player's browser. Reading gets faster, above all in the browser, and the first visit downloads less.

This is an epic: it is built in parts, each with its own item. **It begins when the work under way on 2026-12-27 is finished** (the owner).

## Decided by the owner on 2026-12-27

- **Everything that is Python today is written in Rust:** the core, the host, the bundled plugins, the overlay, the parts for macOS and Windows, and the tools. Only the web part stays as it is: the Next.js server and the pages in TypeScript.
- **As fast as possible:** the Mac and the Windows PC work on it at the same time, with as many agents as they can carry. The owner runs no other programs on them meanwhile.

This answers questions 1 and 2 under "Decisions the spec needs" and makes part 6 certain. Questions 3 and 4 are open.

## Is the reason true?

**Yes, with one correction.** In the browser, Python itself is compiled to WebAssembly, but LeafPeek's Python lines are still interpreted there, as on the desktop. The heavy steps on pixels are not: OpenCV and NumPy are compiled code in both places.

Measured on 2026-12-27 on the owner's Mac, 60 stored pictures of each kind in runs that follow each other, one OpenCV thread, unpacking the picture left out:

| Milliseconds a picture | Desktop | Browser |
|---|---|---|
| Pictures shared by Chrome | 19 | 48 |
| Recorded pictures | 7 | 19 |

**Where the 48 ms in the browser go:** about 31 in compiled code (OpenCV, NumPy, Python's own built-in functions), and about 17 in interpreting our lines. On the desktop it is about 10 and 9. This is a rough split: a profiler slows Python's lines, and an operation on whole arrays written as an operator counts as a line.

**So Rust can save time in two places:** the interpreted lines, and in the browser also the compiled part, since Pyodide's OpenCV uses no vector instructions (steps that handle several numbers at once). By how much is not known until a part is built.

**The download** is about 20 MB for a first visit: OpenCV 9, Python 5.5, NumPy 3, LeafPeek 0.6.

## What speaks against it

- **The size of the work.** The core (`engine`, `builtin`, `helpers`, `frames`) is about 14,000 lines, the host 12,000, the bundled plugins 11,000, the parts for macOS and Windows 5,000. The findings of 2026-12-22 expected months for the reader alone.
- **Two readers for a while.** Until the Python one is gone, each change to a reader has to be made twice.
- **On the desktop it is fast enough today:** 7 to 19 ms a picture on this Mac. The gain is in the browser and on slow computers.

## Decisions the spec needs from the owner

1. **Do plugins stay in Python?** This decides most of the gain in download and start. While the bundled plugins are Python, the browser still loads Python beside the Rust core. Other people's plugins speak the plugin protocol, which any language can.
2. **How far does "core" go?** Proposed: the reader first (engine, panels, helpers), the host and the parts for each system later or not at all.
3. **What becomes of Python programs that embed the engine** (design section 12.2) and of extensions in Python? Proposed: the `leafpeek` package stays and calls the Rust core.
4. **New dependencies:** the Rust compiler, and each Rust package, also those that stand in for OpenCV and NumPy.

## Proposed parts

1. **A trial, before anything else is decided.** One costly reader (the NPC shop or the inventory) in Rust, called from today's Python and in the browser. It must give the same answers on all stored pictures. Measured: time on the desktop, in the browser and on the Windows PC, and the download. The spec sets beforehand which gain makes the rest worth it.
2. The base: pictures, colours, search for forms and letters, the tables, and the build for macOS, Windows and WebAssembly.
3. The readers one after the other, each compared with Python's answers and then put in its place.
4. The engine around them: state, events, remembering.
5. The browser reader without Pyodide, if the plugins allow it.
6. The host and the parts for each system, if the owner wants them.

## What must hold

- Every value, area, reason and event is the same as Python's on all stored pictures, or a difference is explained and wanted.
- LeafPeek works after every part, and each part can be merged by itself.
- **One reader** for local use, for other people's servers and for the browser (owner, 2026-12-23): the Python one is removed when the Rust one takes its place.
- The rules of the design's section 2 hold for the Rust code too. The rules check (`leafpeek check-rules`) reads Python only and must learn to read Rust and its packages.
- Players need no Rust compiler: ready-made builds for macOS and Windows.

## Origin

Asked for by the owner in chat on 2026-12-27, after advice from another developer: Python performs less well, and its WebAssembly version is still interpreted.

## References

- `docs/work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-22-could-the-player-s-browser-read-the/spec/findings.md` — sections 2, 3 and 7: speed and download measured, and what was thought of Rust then: worth it only if the cheaper steps are not enough.
- `docs/work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-22-our-own-opencv-build-for-the-browser` — one of those cheaper steps. This epic would make it needless; do not build it before the trial.
- `docs/browser-reader.md` — the parts that the browser loads today, and the comparison of two readers on stored pictures, which can compare Rust with Python too.
- `docs/design.md`, sections 2, 6 and 12 — the rules, the readers, and the ways to build on LeafPeek.

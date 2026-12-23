# Our own OpenCV build for the browser

## What and why
OpenCV is half of the first download (9.1 of 18.3 MB), most of it is never used, and it holds FFmpeg, whose licence asks more of whoever gives it out. The build of today also
uses no vector instructions, steps that handle several numbers at once, so one search takes 2.7 times and another 6 times as long as on the desktop.

A build of our own leaves out FFmpeg and what LeafPeek does not use, and has vector instructions.

## Product changes
A smaller first download, and more pictures a second on slow computers, if the assumption holds.

## Out of scope
OpenCV on the desktop; Pyodide itself; changes to the readers.

## What must hold
The parent's spec gives this part no criterion of its own. Criterion 1 is met again with the new build, on the test pictures and on the 1,305 kept ones, and criterion 25 with its
new list of parts. Its own spec sets the numbers for size and speed below which the work is not worth keeping.

## Its own spec settles
- **First a measurement, before anything else is built:** is it smaller and faster, and by how much? This is an assumption of the parent's spec.
- Which modules stay, how the build is made again by anybody, and who builds it for a new version of Pyodide.
- Whether every browser that can share the game knows the vector instructions, and what the others get.

## Constraints
- **The owner reviews it before it is merged:** it is a dependency, and one that we would have to look after.
- The answers stay the same as with Pyodide's build. The kept pictures stay in the data folder; no player's name and no picture of the game goes into the repository.
- It is built only when asked for, never as a part of a test run.
- Documents: `docs/design.md`, `CONTRIBUTING.md`, the page `/licences`, a release note if players notice it.

## References
- The parent's spec, `../spec/spec.md`, section 4 ("OpenCV later").
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, sections 2 and 3.
- Child 3: the build step that takes the result in.

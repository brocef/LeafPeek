# The reader's files for the browser, with exact versions

## What and why
A page can run LeafPeek's reader only if it can load Python, NumPy, OpenCV, PyYAML and LeafPeek itself. This part adds the build step that puts these files together, from
exact versions, for any web server to give out. It also proves that the browser reads the same as the desktop.

## Product changes
None that a player sees. A developer can make the files with one command.

## In
- Pyodide's files, taken by exact version and checksum; LeafPeek packed without capture code, tools, web pages and `meowdb.json`.
- The address `/reader/<version>/`: LeafPeek's version with a checksum of the files.
- The standing test of criterion 1, in Chromium, on the repository's test pictures; and the comparison by hand of the 1,305 kept pictures.

## Out of scope
The reader's worker (child 4); giving the files out on the site (child 5); the page `/licences` (child 16); our own OpenCV build (child 17).

## What must hold
The parent's criterion 1. It also gives child 16 what criterion 25 needs: a list of every package in the files, with its licence and source.

## Its own spec settles
- Where the build step lies, what it is called, and where its result goes, since the files are too large for Git.
- What happens without the internet: the tests may not reach it, so how the files get to the computer that runs them, and what a test does where they are missing.
- Whether the version is the same on every computer that builds the same source.
- How the comparison by hand is started, and where its result is written down.

## Constraints
- **The owner reviews this part before it is merged,** and each new version of Pyodide or OpenCV later: they are dependencies (design section 2).
- OpenCV is Pyodide's build at first. It holds FFmpeg (LGPL), so the exact source and the recipe are noted now, for child 16.
- The kept pictures show other players' names. They stay in the data folder; only the numbers of a comparison may be written down.
- Documents: `docs/design.md` (section 15, and the dependencies), `CONTRIBUTING.md` and `AGENTS.md` (the new command).

## References
- The parent's spec, `../spec/spec.md`, section 4.
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, sections 1 to 3. The trial's code is on the branch `browser-reader-kit`: to look at, never to merge.

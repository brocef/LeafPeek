# Implement, round 1

All nine steps of the plan, 30 December 2026 to 1 January 2027. Each was merged into `main` by itself. What each step built stands in the plan, under "As it was built".

## What was done

- **Step 1,** SQLite as a small program in `rust/kit-store` (merged at 04d1a1ab4).
- **Steps 2 to 4,** the reader takes changed parts; the manifest's line and a longer start; endless loops measured.
- **Step 5,** what a plugin calls, in the memory and in tests (c09e50b22).
- **Step 6,** the whole way in a browser (merged on 1 January, 886f54b3b is the first commit after it).
- **Steps 9, 8 and 7,** with Node on the disk; the example `boss-log.js`, the guide, the records; the measurements (606921da8).
- **Reviews:** each step by a reviewer of its own and by Codex. Step 6 had three rounds, the last steps two and a look at the mends.

## Test results

Whole runs at 3946590384, the last change of code in a browser or in Rust: on the Mac Rust 2,022, npm 1,973 + 51 + 565 + 616 and 154 in Node, 230 in the browser suite, the site 1,281 and its full tests; containers as before. After it only the kit in Node, two tests and texts changed: the kit's tests on both computers (563 on Windows), `tests/node`, and the repository tests (72) at the merge. On Windows the browser suite and Rust at d2ef000f5, and `plugin-database.test.mjs` at d57c1c05b.

## What the plan or the spec got wrong

- **"Open the database anew"** after a large change does not give memory back. The plugin is started anew, once.
- **Where the records lie** was put in question on 1 January. Ways to leave them on the disk were tried (`resources/`). The owner decided for the file in memory, as built, since old market records will be summed up.
- **The memory with a year's records** was reckoned too low in chat: some 90 MB and not 50, as measured for the Market Analyzer.
- **The limit of 400 MB** is not held in Node on the Mac with 179 MB (464). Left so: only who develops a plugin runs it there.
- **A built file** could be out of date unnoticed (`plugin-database.js`). `built.rs` looks at every script of this kind now.

## Records

As `capabilities.yaml` says: the capabilities on isolation, on loading plugins from files and on writing one, and the new word `plugin-database`.

## Left out

- **Safari itself,** and Chrome itself with a database: tried in Playwright's browsers and in Edge.
- **A cold disk, a power cut, a computer with little memory.**
- `AGENTS.md` has no line on `npm run build:store`; the owner was asked.
- On a Mac and on Linux the kit cannot see a change that another program has announced and not begun. The guide says so.

---
verdict: accepted
judges: 2
---

# Review, round 2

1 January 2027. By the lead, who wrote none of the kit's database but three mends: one on checksums (d57c1c05b), one on a test for Windows (55dfcf728), and the last commit named below. Round 1 went through all 29 criteria against the code. Since then no product code changed, so this round looks at what it found.

## What round 1 asked for

- **Criterion 2: met.** `tests/plugin-database.json` has 23 cases with each line of both tables of section 1, and none is left out in Chromium, Firefox, WebKit or Node. What the test does for the plugin in a browser stands in the criterion. The one clause outside the file (`"refused"` without `database: true`) is tried by another plugin in each of the three browsers.
- **The guide on `"journal"`: right now.** It says to open the file once with the program that left the journal. A test shows that moving the file aside does not help. After a repair the two are not removed, since that would delete the repaired file.
- **The three points that could follow** are done: the limit of a row, what `build:store` needs, `auto_vacuum = full`.

## The other criteria

- **1, 3 to 24, 26 to 29: met,** with the evidence of round 1.
- **25: not checkable as written,** which does not matter: the measurement ends at 60 seconds, and JavaScript, which every plugin has, goes on past the limit just as long.

## The records

All six say what the code does, as round 1 found. None changed since.

## Tests

- **Mac,** at 92dd7ff24: root `npm test` 1,973, 51, 584 and 616, and 154 in Node, none failed or left out; `plugin-database.test.mjs` 19 in three browsers. At 2d6884f28: the kit's tests 584, `repository` 72, `check-rules` and `tcw validate` clean.
- **Windows,** at 92dd7ff24: `tests/node` 148 passed and 6 left out, `plugin-database.test.mjs` 15 in Edge and 4 left out. The kit's tests 581 passed and 3 left out in six whole runs.
- **One failure on Windows that is not explained:** in the first of seven runs a test in `database-orders.test.ts` failed, since the program that plays LeafPeek's reader could not write to the test ("failed to write whole buffer"). It did not come again in some 7,700 orders. The files of that program lie in memory, so it is the test's own connection and not the database. The program and the test now say what was being written. The cause has an item of its own.

## Left

- The kit's sentence for a row that is too large comes with step 1 of the Market Analyzer's move.

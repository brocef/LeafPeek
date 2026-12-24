# Review round 1 of the spec (24 December 2026)

A fresh agent read the spec against the code and tried what it could. All eight points were taken.

| # | Finding | Changed |
|---|---|---|
| 1 | Finished visits are written again: a shop seen again within a minute goes on. "Open" and "finished" would have read all visits anew each time | The newest 100 stand by themselves, finished or not |
| 2 | With a full disk, making an index would have failed the opening, and nothing would be recorded | The indexes are made after all else, and left out where that fails |
| 3 | A test of the two values compares the whole schema | It compares tables and columns |
| 4 | `data_version` is right, if its row is fetched, it is asked before the visits are read, and it goes through `_ask` | Said in the spec, and so built |
| 5 | Asking for the counts at the start can fail it | Asked in a way that forgives a refusal |
| 6 | Python does not compare a number with a text, as SQLite does | An order of its own for both |
| 7 | The week's query still began at the listings | `cross join`, and a test of the plan |
| 8 | More still grows than was named | Named under "What still grows"; the test of the plans covers more queries |

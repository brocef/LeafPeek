---
verdict: accepted
judges: 1
---

# Review, round 1

The plugin, the change-over and the deletion were each reviewed by Codex and by an agent that had not written the code. The last two reviews, of the deletion, ended with DONE and without a MUST.

## Checks, 1 January 2027

The same runs as in the Debugger's review round of today: whole runs on the Mac (7bb29695d) and on Windows (809bb6ff7), clean, and all near tests on the Mac on 809bb6ff7.

## Criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| 1, 2, the books | met | `plugins/test/books.test.ts`, by sources and built file; `progression-tracker-bag.test.ts`, all 375 cases |
| 3, by chance | met | 3,000 bags and 400 whole evenings on 1 January 2027, in the plan's notes; 3 clicks as section 2 allows |
| 4, no book changed | met | `git diff main` on them is empty |
| 5, each test has a successor | met | the table in the comment, checked by Codex; 82 of 88 planted faults noticed in both plugins, and a test for each of the others that matters |
| 6, 7, 13, apart from the core, a shop, the list | met | the browser suite; `progression-tracker.test.ts` |
| 8, the data of 0.4.0 | met | `progression-tracker-in-a-page.test.mjs`, `old_folder.rs` |
| 9 to 11, saving | met | `progression-tracker-files.test.ts`, and the evenings by chance for the files |
| 12, nothing names it | met | the two searches give nothing |
| 14, the limits | met but for two numbers that cannot be told | measured on Windows in place of the Mac, with five and with nine rounds; on the Mac the memory alone |
| 15, the full runs | met | above |
| 16, no package from outside | met | no line in `approved.toml` or the lock file is new |

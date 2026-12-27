---
verdict: accepted
judges: 3
---

# Review round 1

- **Reviews:** four by fresh reviewers in place of Codex. Two on the first round, of the shared reading code and of the plugin; one on the second round; one on the third. Each fault that had to be mended was reproduced first and has a test. The last one found only a sentence of the card, which was changed after it, with a test.
- **Mac, full suite at `dc4fac28`:** 19,493 passed, 12 failed, 259 skipped; timing 152 passed, 2 skipped. The 12 were tests that did not know of the change. They are mended in `79f4baf2` and pass.
- **Windows, full suite at `dc4fac28`:** 19,086 passed, 17 failed, 646 skipped; timing 150 passed, 5 skipped. 12 were the same. The other 5 come from main: a test of the README's pictures left its time zone set. That is mended in `2ec96cb5`. At `79f4baf2` the files near the change: 477 passed.
- **The website's tests at `dc4fac28`:** 981, 127, 548 and 150 passed, none failed.
- **5,499 stored pictures on Windows,** against main: only `could_be` and the number beside it are new, in 268 slots. The numbers of the 8 different pairs were looked at and are right.
- **Not done:** no full run after the last commits, which change tests and one sentence of the card. Nothing was tried in the running game.
- **What stays possible** is in the spec's risks: five rare ways to a wrong number, each with a look-alike and items moved about.

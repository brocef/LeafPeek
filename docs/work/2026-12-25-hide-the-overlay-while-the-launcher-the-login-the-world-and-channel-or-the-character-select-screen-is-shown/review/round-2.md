---
verdict: accepted
judges: 2
---

# Review round 2

The orchestrator read the code of implement round 2 in full (31ffa21d, ad26e3a5) and accepts it. They wrote none of it. No other reviewer read these two commits, so 2560 × 1440 has this one review alone.

- The marks of 2560 × 1440 stand only at the places measured on Windows, and the same limits hold there. They were measured on 69 pictures of the book and 4,743 others.
- No failure counts before the window's first status bar, so none is lost as "saved".
- **Mac:** the full suite at 069dc672 passed: 16,617 passed, 216 skipped; timing 146 passed, 2 skipped. Only records followed.
- **Windows** still runs the full suite and replays its four recordings at the last commit, before the merge.

## The run on Windows, at 6a84de6f

- **Full suite:** 16,300 passed, 1 failed, 516 skipped; timing 144 passed, 5 skipped.
- **The failure is not of this change.** `tests/test_host_settings.py`, `test_the_debugger_turned_on_out_of_an_editor_with_the_old_file_stays_on`, reads a settings file at the moment in which it is replaced, and Windows refuses that. It failed on main too, 1 time in 12, and 0 times in 12 here. Its cure is a change of its own.
- **Replays:** on in exactly the expected pictures of the four recordings, and never on in the other 77. The book was found in the same 69 stored pictures, and in none other of 6,420.

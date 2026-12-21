---
verdict: accepted
judges: 1
---
# QA round 1

This is a bug fix, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

On 2026-12-21 the Windows session checked the branch at c08f4a77 on the owner's PC, in a throwaway worktree. A wrapper confirmed that `leafpeek` was imported from that worktree. It used the Engine with Replay and `font_set` windows.

1. **Passed: Cromi (+5).** The kept report `recordings/report-item-20261221-155446` now gives the description "Cromi", improved 5, ID 1372007, `at_edge` False, with nothing read wrong. On main (db58dd19) it gives no description.
2. **Not met here: Zard (+5).** It still reads no name, on the branch and on main alike. The cause is not the "5": the windows bold14 letters have never learned a capital "Z". `description-font` learns a letter only from two different names, and "Zard" is the only committed name with a "Z". So Zard moved to its own item, `2026-12-21-windows-descriptions-learn-the-bold-letters-z-y-q-j-and-q-which-no-two-committed-names-show-yet`, with the collection task `tasks/win-bold-letters-zyq.yaml`. Zard's name line, box crop and an `UNREAD` entry are committed on this branch (8aba3a3e).

What this item asked, a (+N) of 5 read, is met.

**Not tested:**
- play on Windows, since the owner was not playing;
- (+8), (+9) and (+10).

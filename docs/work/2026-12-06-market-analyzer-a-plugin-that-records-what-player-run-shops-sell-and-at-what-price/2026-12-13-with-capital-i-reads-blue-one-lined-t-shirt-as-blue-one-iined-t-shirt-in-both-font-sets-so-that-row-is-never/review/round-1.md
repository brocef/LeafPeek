---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) on origin/b-capitali (026a748) against
origin/main, after main's table refresh (5,386 IDs).

**Codex: ACCEPT**, no defect on any point:
1. Several I/l spellings, including beginnings of different items, are refused (gain_messages.py:105-109); the tier-icon path
   and the last-dot fallback are kept. A name missing from the table could still let another spelling through, a limit the
   spec states.
2. No reading lost in text sweeps against either table; price lines hold no I or l and are unchanged.
3. Gain messages that pass a category behave as before.
4. Spellings are capped at 256 (more than eight lowercase l's use the old rule).
5. Reverting `_decided` fails the three corrected names in both letter sets and the sweep's must-read check.
Against the refreshed table: 0 wrong and 0 lost over 49,989 whole and shortened texts and 9,140 tier combinations.

After rebasing on the refreshed table, the item's and neighbouring tests passed (400).

## Autonomous decisions

- Accepted on Codex's review alone (Mac session): the builder's spec review and all-names sweeps, and Codex's re-check on the
  refreshed table, cover the risk; a second reviewer was skipped to keep to two workers at once, as the owner asked.

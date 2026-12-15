---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the adversarial code reviewer, on origin/b-npcnames-rebased (5e1d074: the item rebased on main's refreshed
table of 5,386 IDs and the capital-I change). Codex was past its usage limit. The Mac session re-ran the measurement on the
refreshed table: of 7,017 NPC rows in 744 recorded frames, exactly the same 150 change, all from shortened to full (Return
Scroll - Nearest Town ×110 with no ID, Return Scroll to Forgotten Hollow 2030007 ×26, Dagger Attack Scroll: Greater 2043302
×14), and nothing else.

**Adversarial code reviewer: ACCEPT.** No way found for a row to get a wrong full name or ID: the tab's category is exactly the
table's first-digit category; names in two categories after the refresh (Maplemas Wreath and ten others) give the tab's item or,
on the stock side, no ID; TIER_CUT is used only when every candidate is one kind's tiered scroll, and the match is exact; Lesser
and Chaos at this position fail safe. No user of `ShopItem.name` needs the shortened text. The crops show only a row and a
slot.

## Notes, fixed after the review (ccd5885)

1. A count of 20 or more overlaps TIER_CUT's area, so such a stack of a shortened tiered scroll stays shortened (fails safe).
   Recorded in the shops capability's Gaps and docs/items.md; a test pins "stays shortened, no wrong tier" with counts 1 and 20.
   The real fix is its own item.
2. No test covered the `items.identify` step: "Dexterit..." on the Use tab now does (it is the only test that fails with the
   step removed).
3. docs/items.md and docs/design.md say the shift is measured from the fingerprint part of the inventory-style cut.

## Autonomous decisions

- Accepted on the adversarial reviewer's review and the re-measurement (Mac session); Codex was unavailable, and a second
  reviewer was skipped to keep to two workers at once, as the owner asked.

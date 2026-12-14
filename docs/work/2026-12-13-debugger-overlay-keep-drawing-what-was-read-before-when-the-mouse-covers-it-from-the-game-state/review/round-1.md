---
verdict: accepted
judges: 2
---

# Review, round 1

Three separate read-only reviews of implement round 1 (d9fdd55), and a check of round 2 (17ed8f5) against their findings by the
Mac session.

## Codex (read-only sandbox)

ACCEPT. No defect in covered.py's conditions, the Market Analyzer's sales and visits (rows_of uses only rows read; the two
turned-round tests are right), the Debugger's forgetting, age and status-bar labels. It looked at all 34 committed crops: shop
and inventory panels only, no other players' names or chat. Not every new test fails on the old code: the reader-baseline,
negative-retention and sales-invariance tests guard claims, as round 1 says.

## Adversarial code reviewer

No code defect in the Debugger; NOT DONE on three points, all fixed in round 2:

1. design 8.4, docs/plugins.md and covered.py said the Market Analyzer shows kept rows as remembered; it draws them unmarked.
   Reworded.
2. The weak case was described too narrowly: within one shop only the scroll bar shows a scroll, so a scroll goes uncaught
   whenever the bar is unread in either picture (7 of 14 Windows shop pictures). Reproduced: S,S,S,S,S,T scrolled by one keeps
   row 5 as S. Decided (spec decision 15): the Market Analyzer, whose labels carry no mark or age, passes
   `unknown_differs=True` and so refuses when the bar is unread on one side only; the Debugger, which draws kept parts violet
   with their age, keeps the relaxed rule. The reviewer's case is test_a_list_scrolled_by_one_with_the_bar_unread_keeps_no_label,
   which fails with the setting off. The real fix stays with the scroll-bar thumb item.
3. The every-path test did not catch an outline drawn green at a remembered place. It now asserts every shape at a remembered
   outline's positions is REMEMBERED, and fails with that break.

Its separate notes (unmarked Market Analyzer labels; a row sold under the pointer shown old, in violet) are accepted risks in the
spec.

## Windows session's reviewer (tcw:reviewer)

Approve. Windows whole suite 2469 passed, 249 skipped, 1 failed (the filed detached-program test only); check-rules and tcw
validate clean. The real-picture tests' kept and refused sets match its re-simulation; breaking the rule fails 20 to 22 tests.
Notes taken in round 2: criterion 16's cases kept only against a made-up clear picture are now asserted
(`kept_against_a_made_up_clear_before`, 9 of 14 fail with the old shift rule), and `remembered()` counts every row drawn in the
remembered colour. Note 2 (the real pictures alone don't pin condition (e) or the whole-row shift) is covered by the unit tests.

## Round 2

Checked: covered.py's `unknown_differs` (exact key equality, None against a value a change) and the Market Analyzer's single
call passing it; the Debugger's calls unchanged. Mac whole suite on round 2: 2708 passed, 45 skipped; check-rules 0; tcw validate
clean. Rebased on main and re-run before merging (below).

Criteria 1 to 16 are met by the named tests; the owner's use of the overlay is QA. This is a new feature, so it waits at qa for
the owner.

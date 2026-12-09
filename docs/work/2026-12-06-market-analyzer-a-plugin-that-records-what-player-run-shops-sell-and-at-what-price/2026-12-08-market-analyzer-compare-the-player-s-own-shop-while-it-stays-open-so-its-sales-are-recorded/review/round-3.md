---
verdict: accepted
judges: 3
---

# Review, round 3

Separate read-only reviewer (tcw:reviewer), run on HEAD f4bed14 with this item's uncommitted change. Checks run then:
`tests/test_market_analyzer.py` 63 passed; full suite 1307 passed, 4 skipped (they need the running game), exit 0;
`leafpeek check-rules leafpeek/` exit 0; `tcw validate` 0 errors.

Round 2's finding C is fixed. The reviewer wrote its own probes (scratchpad r3/probe_r3.py, through the tests' Game
helper and the Analyzer). The cases were: a place covered when the shop opens then read once wrong; the same with a
cover between the wrong reading and the right one; a place covered in both pictures of a cut; a wrong reading then
covered until the shop closes; a wrong reading in the confirming picture; a replaced row; a new covered row; a reopening
within JOIN; a wrong reading just before a scroll; a scrolled row across a cut; and a wrong reading before the
character's name is known. None of them made up a sale. As a control, a count misread the same way twice still makes
up a sale, which is the limit the Gaps and Risks state. Reading visits.py (`news`, `confirmed`, `_at_top`, `twice`,
`steady`) confirms that no value from a single picture reaches the top view or a part's rows in the player's own shop.

Acceptance criteria:

1. Met: `test_the_player_s_own_shop_left_open_records_its_sales_while_open` (two Opal sales and one Garnet, recorded
   while open). It steps 5 seconds rather than the preamble's half second; harmless.
2. Met: `test_a_change_seen_in_one_picture_only_is_no_sale`.
3. Met: `test_a_change_not_seen_at_the_top_of_the_list_cuts_nothing`, with `top` False and absent.
4. Met: `test_another_player_s_shop_is_not_cut`, with another name and with no name.
5. Met: `test_a_change_otherwise_keeps_the_listings_current_but_counts_no_sale`.
6. Met: the covered-row tests and the nine round-3 tests (tests/test_market_analyzer.py:676-761), backed by the probes.
7. Met: `test_a_sale_made_while_the_window_was_hidden_is_seen_at_the_top`.
8. Met: `test_a_sale_is_dated_when_the_change_was_first_seen`, with store.py:74 storing `visit.started`.
9. Met: `test_a_new_part_gathers_nothing_from_before_its_cut`.
10. Met as amended: three older tests now show the owner's shop in two pictures and keep their assertions.
11. Met: the reviewer re-ran the own-parts script on both recordings. m0-p2-1366-sharp gave 480 pictures, all at the
    top, 1 visit and 0 sales. m0-p2-dell-2 gave 741 pictures, 653 at the top, 2 visits (split by LONGEST, not by a
    cut) and 0 sales.
12. Met: full suite, check-rules and validate as above.

capabilities.yaml (plugins/market-analyzer): the Gaps now describe the code. A row is kept only once two pictures in a
row agree. Only a count misread twice can make up a sale. A part begun by a change of item, price or bundle is not
compared. The pointer over the scroll bar is named as a reason the bar is not read. Sales are dated when the visit or
part began. Scenario 2 of the QA plan and the spec's Risks are now true.

Not repeated: the failing-first runs the implement handoff records.

Belongs to this change: none.

Needs a separate change (added as a comment to the item for one rule for recognising the player's own shop):
- If the character's name changes after a visit is marked as the player's own, the visit goes back to gathering rows
  from single pictures.
- A look at the player's own shop lasting one picture lists nothing.

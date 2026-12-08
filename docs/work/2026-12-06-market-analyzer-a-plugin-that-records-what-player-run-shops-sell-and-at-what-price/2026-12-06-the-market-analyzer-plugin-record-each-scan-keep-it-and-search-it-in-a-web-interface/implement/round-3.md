# Implement, round 3

Answers review round 2: the stack check counts every row seen of an item at a price, sold ones included, so a stack
that sold out still counts as seen beside one that dropped. Test
`test_a_stack_that_sold_out_still_counts_as_seen_beside_one_that_dropped` (a sold row showing 0 or 10, both give 15);
the scroll case is still suppressed (`test_a_visit_that_did_not_see_every_stack_counts_no_drop`). The spec says
"sold ones included".

The two rare cases the review called separate are not changed here.

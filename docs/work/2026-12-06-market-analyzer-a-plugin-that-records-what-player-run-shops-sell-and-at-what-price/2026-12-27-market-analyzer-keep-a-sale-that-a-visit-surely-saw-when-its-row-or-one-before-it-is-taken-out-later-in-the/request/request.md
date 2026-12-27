# Market Analyzer: keep a sale that a visit surely saw when its row, or one before it, is taken out later in the same visit

Sales are worked out from the last sight of a visit, anew at each write. A stack falls from 100 to 75, and 25 are stored. Then a row before it goes while the shop is still in sight, so nobody knows any more where the stack stands, and the 25 are taken out of the record. The same happens when a sold row is cleared in another player's shop.

A third way to lose one: the last row of page 1 is taken out and one like it with fewer moves up into its place, which looks as if nothing moved. When page 2 then shows a row fewer, `Checks._move` takes page 1 for not known, though it was read after the change, and what sold on it is lost. `test_a_stack_that_moved_up_from_the_page_below_is_no_sale` holds this loss as it is now. A mend must not change which pieces need a new hover.

**Wanted:** what sold until a row goes stays counted.

**A way that does not work:** to keep the highest figure that the visit ever found. It was built on 27 December 2026 and dropped. While page 1 is newer than page 2, a stack that moved up can look sold from. The next look at page 2 puts that right, but not a figure that was kept.

**A way to try:** when a picture shows that rows moved, close the count there: what sold from the visit before to the last sight in which all pages fit together, and go on counting from that sight. Two sums over stretches that do not overlap are both the least that sold. A page that is older than a change on an earlier page counts as not known in such a sight.

## Origin

Finding 5 of the first and finding A of the second review of `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`, 2026-12-27.

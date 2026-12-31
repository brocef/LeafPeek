---
verdict: accepted
judges: 1
---
# Review, round 1

The criteria were checked by an agent that did not build the change, on 4ad65b122 on a Mac. It ran the item's own tests again (19 passed, 0 failed), and before that `cargo dev test picture reader market screen overlay web dev` (723 passed, 0 failed, 11 left out) and the comparisons with the books. The verdict is the orchestrating session's, from that report.

"Played book" is `rust/books/market-played.jsonl.gz`. LeafPeek wrote it itself, so its rows were compared with the spec by eye.

| Criterion | Result | Evidence |
|---|---|---|
| 1. Silver Ore at the limit of 100,000 | met | `a_price_is_for_a_spot_from_100_000_and_from_1_000_times_what_an_npc_pays`; the played book, "at the limits", with other bundles than the two that the criterion names |
| 2. Amethyst Ore at 1,000 times the NPC's price | met | the same test and situation |
| 3. Never a scroll, throwing item, equipment, Setup or Cash item | met | `only_etc_and_use_items_that_an_npc_pays_more_than_a_meso_for_can_have_one`, `dear_things_seen_in_shops_are_none` |
| 4. The made-up markets | met | `a_price_for_a_spot_counts_for_neither_value`, `a_value_needs_3_shops_that_are_left_after_the_leaving_out` |
| 5. A noticed sale changes nothing | met | `a_noticed_sale_of_a_spot_changes_no_figure` |
| 6. What a shop sold before still counts | met | `what_a_shop_sold_before_still_counts_and_what_it_asked_does_not_come_back` |
| 7. "spot?" on the overlay | met | `a_row_says_spot_in_place_of_a_percent_and_is_no_deal`, `it_stands_where_no_value_is_known_and_goes_with_the_deals`, `the_own_shop_says_it_too_at_every_text_size` |
| 8. "spot?" on the page | met | `the_page_says_it_in_the_open_shop_on_the_overview_and_in_what_was_recorded_last`, `an_item_s_details_leave_it_out_and_say_so` |
| 9. An item seen only as a spot has no figure | met | `an_item_seen_only_as_a_spot_has_no_figure` and the one on the list and the own spot |
| 10. The last own price passes over the own spot | met | `the_last_own_price_passes_over_the_own_spot`. Beside a row and beside "To sell" only the played book shows it |
| 11. Nothing kept is changed | met | The item changes the storage code only where it reads (`src/store/reading.rs`). Differences from Python's books are named one by one. No test compares a database before and after |
| 12. Less than 5 % slower | met | 0.72 to 0.79 ms before, 0.72 to 0.75 after, eight rounds in turns |
| 13. The spots in the owner's records | met | 4 among 610 listings, counted by a program of its own from the spec |
| 14. With the rule taken out the comparison fails | met | Done in a throwaway copy: the four situations "spots: ..." differ |

- **Records:** `spot-price` and `market-value` say what the code does. The capability named "spot?" only beside the rows of another player's shop; the own shop, sold rows and the web page were added with this round.
- **The ledger's check** at the move out of implement was passed over by force for `market-value`, since that stage was entered only after the change was in `main`. `git diff 75ce19b57 main -- docs/taxonomy/market-value` shows the change.

**For qa:** a real shop that sells its spot, on the overlay and on the page (the QA plan in the comments). The owner may still name items that should be an exception.

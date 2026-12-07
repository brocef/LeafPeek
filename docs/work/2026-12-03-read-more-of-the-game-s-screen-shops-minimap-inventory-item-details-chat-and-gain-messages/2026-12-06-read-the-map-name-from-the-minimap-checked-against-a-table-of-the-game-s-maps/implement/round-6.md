# Implement, round 6

For review round 5:

1. The "faded minimap" comment is back on `own-shop-open`.
2. `test_every_title_on_the_bar_reads_back` requires at least 358 titles (all but the one with `*`).
3. New test `test_no_street_is_another_followed_by_more_words`, beside `test_no_street_ends_with_another`.
4. The spec's "363 titles" corrected to 359, the table's count.

`tests/test_minimap.py` 48 passed. These are test and wording changes only.

Criterion 4 waits for the owner: the full title's letters cover 293 of 359 titles; the rest lack G ' - O Y 5-9 *.

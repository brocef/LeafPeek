---
verdict: rejected
judges: 5
---
# Review, round 5

A separate read-only reviewer (`tcw:reviewer`) judged implement round 5 only. No change in it can give a wrong
map: the trailing-space drop keeps the start rule; `<` and `>` share no ink with other glyphs and make no short
text ambiguous (searched exhaustively up to 3 characters); letter gap 4 changes only what `fitting` accepts, and
no two titles have the same letters; every capture and recording reads as expected. The measurements and counts
(51 letters, 293 of 359 titles full, 358 on the bar) were reproduced.

Belongs to this change (all accepted):

1. A test comment ("a faded minimap") had moved from `own-shop-open` onto `capture-20261207-103151`.
2. `test_every_title_on_the_bar_reads_back` still required only 279 titles; all 358 without `*` now read back.
3. Dropping spaces after the street relies on no street being another street followed by more words; nothing
   tested that.

Needs a separate change: none. Noted: the spec said 363 titles; the table has 359 (corrected in round 6).

Criterion 4 (every full title readable) is not met: 293 of 359 titles have their letters; the rest need more
captures. That is the owner's call (see round 6).

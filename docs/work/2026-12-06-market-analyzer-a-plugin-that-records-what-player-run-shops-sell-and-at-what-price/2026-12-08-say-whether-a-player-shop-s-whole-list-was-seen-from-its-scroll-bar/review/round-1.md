---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Criteria 1 to 8 met; check-rules and tcw validate clean; shop and Debugger
tests pass except the -123013 row that the font's J change now reads (expected; that item updates it). No way to get a
wrong True was found; a wrong False is possible only for an uncaptured short list or a thumb a pixel short of an end, and
a False only keeps the Market Analyzer careful. On the newer captures: -132223 reads sensibly (start shown); in -132232
the window is lost because the lit "BUY ITEM" fails the reader's button check (existing gap, now seen; the own-shop item
removes that check), while the bar itself reads sensibly there.

Belongs to this change, done after the report: a list that stops at an empty row is now seen whole (both ends True),
which removes the short-list risk for five rows or fewer; `test_a_list_shorter_than_the_window_is_seen_whole`. Gaps
updated.

Needs a separate change: the lit button (the own-shop item); a capture of a shop with exactly six rows (QA scenario 5).

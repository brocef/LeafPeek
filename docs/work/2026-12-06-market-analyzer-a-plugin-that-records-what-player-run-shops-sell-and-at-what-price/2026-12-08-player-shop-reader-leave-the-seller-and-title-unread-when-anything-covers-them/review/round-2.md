---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). tests/test_player_shop.py 64 passed; check-rules and tcw validate clean.

- Finding A fixed: round 1's probe and a fuller one (each readable title shifted right until its ink was gone, four
  captures and two recordings) gave only the right reading or None, never another reading. Eight columns is justified:
  across all pairs of the font's glyphs with a space between, the widest empty run is 7 (after "1").
- Seller, title, every row field and both scroll-bar values identical to HEAD on all 1,151 window frames.
- The tests fail when the module is deliberately broken (TITLE_END 2 or 7, background check off, centred check off,
  HEAD's module).
- Criteria 1-7 and 9 met; 8 met in part (full suite not re-run; round 2 reports 1208 passed).

Not blocking, moved to the follow-up item
2026-12-08-readers-check-where-text-should-start-and-leave-word-spaces-at-an-area-s-end-unread-for-player-shop-and:
two new test lines (tests/test_player_shop.py ~256 and ~368) and three older ones still print a real title or seller in
the terminal when they fail (assert on a value whose report shows the whole PlayerShop); nothing is written to the
repository. Also the description's wording (the seller's start check; "in the font").

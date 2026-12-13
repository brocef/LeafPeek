# Implement, round 2: small review fixes

On the Mac, branch `shop-rows`, rebased onto `origin/main` (main now asks every Python file to import annotations from
`__future__`; `tests/test_shop_covers.py`, new on this branch, gains that import). Three small fixes from the code review.

1. **`HAND_BODY`'s evidence, restated** (adversarial code reviewer). The comment on `HAND_BODY` and the docstring of
   `_hand_hides` in `leafpeek/builtin/slots.py` said item pictures beside a count had not been seen to share `HAND[:4]`.
   That is false for (204, 187, 153): the Mac places with 4 to 9 of these pixels are item pictures, not the hand. Their slot
   holds only (204, 187, 153) and (204, 187, 170), none of the hand's three light colours (for example
   `auto-session-20261204-105026` frame 473 and `auto-new-level-digit-20261211-113610` frame 10). At the 10 Mac places where
   the hand rule decides a count, the real hand has 21 or more. Both comments now say this, and that 4 is a low bar which only
   lets the hand be found where it is: an item's pixels of these colours make a count unread, never wrong. The value is
   unchanged.
2. **Criterion 1's crops with the Mac's letters** (the Windows session's reviewer). New test
   `test_each_covered_row_is_unread_with_the_mac_s_letters` in `tests/test_shop_covers.py`: with the `crossover` font set,
   rows 0 and 2 to 5 of `shop-covers` read None. It held already; nothing tested it. (Row 1 is None with that set too.)
3. **Four dots** (adversarial code reviewer). Spec Design 1 step 5 gains a sentence: the game's own shortening can produce
   "...." (for example "USA Soccer Uniform (No...."); a cover over its last dot leaves "(No...", still a true beginning of the
   name, so `shown_anywhere` gives the same item or None, never a wrong one.

Also recorded here:

- **Plan step 4 is done.** The Windows session's check of criterion 8 is comment `20261213T233027Z` on this item; it is on
  main.
- **What holds `HAND_BODY`.** The scroll sweeps of criterion 3 cannot tell `HAND_BODY` 4 from 8: they pass with either. The
  test that holds the threshold is `test_the_hand_hides_a_digit_s_place_wherever_it_could`, which needs `_hand_hides` at each
  of the test hand's 514 places.
- **A new item**, low priority: `with_capital_i` reads "Blue One-lined T-Shirt" as "Blue One-Iined T-Shirt" in both font
  sets, so that row is never read. It is a refusal, not a wrong value, and older than this item.

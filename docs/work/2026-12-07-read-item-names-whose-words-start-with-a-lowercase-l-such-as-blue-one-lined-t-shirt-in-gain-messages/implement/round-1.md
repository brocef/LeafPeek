# Implement, round 1

- `leafpeek/builtin/gain_messages.py`: `item_name(text, category)` tries every l of the name both ways (l and
  capital I) against `items.known`, whole or shortened, in the line's category. One reading in the table: that
  name. Several: None, and the line is not read (a fresh one is then told in `gain_unread`). None: `with_capital_i`'s
  guess, so the helper still tells it as `item_not_in_table`. More than 8 l's (256 readings): `with_capital_i` alone.
  `_item` now matches the message pattern on the text as read and takes the name from `item_name`.
- Tests (`tests/test_gain_messages.py`): made pictures of "Blue One-lined T-Shirt", "Pig Il...", "Return Scroll to
  El Nath", "Iron Hog's Tooth" and "Orange Potion"; two readings in a stand-in table give None; a name the table
  lacks keeps the usual guess.
- Measured over the whole item table, each name written with every I as l: 5149 whole names, 0 read wrong (2 before:
  "Blue One-lined T-Shirt" and "Return Scroll to El Nath"); 56904 shortened forms counted once per name (beginnings of 4 letters or more), 0 read wrong or left unread (498
  before). The reviewer counted every beginning once (46524, 447 before) with the same result. Whole names take 0.03 s; all shortened forms 0.37 s. No name in the table has more than 8 l's.
- Documents: none name the I/l guess for item names; the capability's Gaps are unchanged.

Not changed: shop rows and descriptions, which use `with_capital_i` with their own table checks.

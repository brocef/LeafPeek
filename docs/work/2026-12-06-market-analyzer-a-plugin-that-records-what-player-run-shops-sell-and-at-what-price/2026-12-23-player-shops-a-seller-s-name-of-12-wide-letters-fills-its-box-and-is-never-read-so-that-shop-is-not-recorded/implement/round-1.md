# Implement round 1

Branch `long-seller-names`, on `main` at `e16fcae3`.

- **The rule** (`_only` in `leafpeek/builtin/player_shop.py`): a centred name that has ink in the first or last two columns of its box is read only with exactly 12 letters (`LONGEST_NAME`) and an empty last column.
  It must still begin where the game centres it and hold no space.
- **Why that is safe:** a name has at most 12 letters, so none is hidden. The empty last column shows that the last letter is whole. A name that is cut at the left does not begin where its centre says.
- **The owner's four pictures of 2026-12-23** are read now, as LeafPeek takes them and as Chrome on Windows sends them (simulated). They stay in the data folder, since they show players' names.
- **Tests with made-up names, in both letter sets:** 12 letters are read, and are not when one column off. 11 letters that reach an edge are not read. 250 names wider than the box, cut at both ends or at the right alone, give no other name.

## Left as it is

- **A name of 12 letters with ink in the box's last column** (advance 85) stays unread, since its last letter could be cut off. So does a name wider than the box. What the game does with one is not known: none was seen.
- **A name of fewer letters that reaches an edge** stays unread.

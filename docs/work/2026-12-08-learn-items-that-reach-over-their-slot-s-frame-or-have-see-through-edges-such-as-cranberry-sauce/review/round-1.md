---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). The code is sound; rejected for its evidence.

- Criteria 1, 2 and 4 met: both captures, both orders, give Cranberry Sauce, 1, 2020031; the new test fails with the
  old code; the recording gives 73 pictures, 71 named, none wrongly, none missing from the table.
- A wrong name still needs an exact match, which a covered picture cannot give. Across the 100 kept pictures only three
  lose any compared pixels (Fragment of Magic 5, Squishy Shoes 1, Cranberry Sauce 1), and no two kept pictures match on
  what they keep.
- Belongs to this change: (1) the pointer test painted the hand on the frame, which the colour rule alone refuses, so
  it passed without the pointer check; (2) the `learned-items` record was not edited; (3) the round promised the full
  suite's result and gave none.
- Separate: hand colours are looked for only in the slot and its frame, so a pointer whose outline tip alone enters the
  slot passes; the most it can do is record a picture with no name.

# Implement round 3

Two fresh reviewers read d76c7471. This round mends what they found; main is merged in.

- **`NEAR_EDGE` is 10, not 14.** The boxes behind the portraits in the shop's own header have an empty slot's colour and a left line only 12 off. Laid over a full list in made browser pictures, one ended the list there: 192 of 240 at 14, 68 at 11, none at 10. True empty slots in 96 made pictures are all known at 10, and 13 are not at main's 8. The margin is thin on both sides. Whether a window with such a box can lie over a player's shop is not known.
- **A test draws that box** at every slot, five heights each. At 14 it failed from both kinds of Chrome at all four starts.
- **A known limit is back in `docs/design.md`:** the check of a hovered piece that goes while one alike takes its slot stays. The merge had dropped the sentence, and the limit still holds.

## Left as it is

- The conditions of `_empty_beside` back each other up: the reviewer removed several, one at a time, and no test failed. They found no wrong reading either way.
- With the inventory's edge over the first text columns, an empty slot in full sight can stay a row that does not read. That is the careful side.

## Tests

- Shops, pointer and dragged items: 2,492 passed, 33 skipped. `check-rules` exits 0.
- The reviewers' own: about 12,300 made pictures with no wrong value and no list too short or too long; 565 made evenings with no false sale, against 7 in about 555 on main.

## For the branch `open-store-button`

It is merged after this one. The shop that `tests/test_market_dragged.py` draws needs the grey Open Store button then, or the own shop waits a minute unrecorded and 39 tests fail.

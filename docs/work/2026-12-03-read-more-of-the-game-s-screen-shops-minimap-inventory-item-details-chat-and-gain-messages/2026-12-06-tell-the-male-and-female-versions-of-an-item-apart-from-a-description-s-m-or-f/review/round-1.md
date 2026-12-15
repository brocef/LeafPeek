---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** two reviewers that had not written the code, on implement round 1.

- **Codex**: accept, no defect. It checked the digit rule against all 5,275 entries of the item table.
- **Adversarial code reviewer**: accept, with notes.

Neither found a defect in what the code does. The verdict is rejected only because the notes below are fixed with code and
test changes, which belong in an implement round (round 2) rather than being made at review.

## Notes accepted, to fix in implement round 2

1. `tests/test_descriptions.py`: no test covers a gender that contradicts a name's only ID, which should give no ID.
   Changing `descriptions.py` to `item.of_gender(g) or item.id` passed every test. Add a made picture of a one-ID name with
   the wrong gender ("Blue Shark (M)", expecting no ID).
2. `tests/test_game_tables.py`: assert that the IDs with the digit 0 or 1 for thousands are exactly tops, bottoms and
   overalls that the Cash Shop does not sell, so that the next fetch of the tables has to check docs/game-data.md's claim
   again.
3. `docs/capabilities/reading/item-descriptions/description.md`: say that the ID is none when no ID of the name has the
   gender shown, even for a name with only one ID.
4. `leafpeek/builtin/descriptions.py`, the comment on `Description.name`: the name keeps its ending where the item's own
   name ends in one.
5. `_own_name`'s docstring states as fact that the game adds no gender to the eight Cash Shop names; it is an assumption (no
   recording shows a Cash Shop item that only men or only women can wear). Say so there, and in the spec's risks.

## Notes filed as a separate item

How the game shows a Cash Shop item that only men or only women can wear (Dark Force Horns (M) 1007167 against Dark Force
Horns 1007171) needs a picture from the game, so it goes to a low-priority follow-up, with a collection task once someone
has such an item.

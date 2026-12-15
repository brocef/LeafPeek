Found by the adversarial code reviewer in review round 1 of the gendered-descriptions item
(leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-tell-the-male-and-female-versions-of-an-item-apart-from-a-description-s-m-or-f).

The description reader reads the eight Cash Shop names that themselves end in "(M)" or "(F)", such as "Dark Force Horns
(M)" (1007167), whole and with no gender, on the assumption that the game adds no "(M)" or "(F)" of its own to Cash Shop
items: their IDs carry no gender digit (2, 5, 6 or 7 for thousands). No recording shows a Cash Shop item that only men or
only women can wear, so this is not seen, only assumed. Check how the game really shows one:

- If the game adds "(M)" or "(F)" from a gender requirement rather than from the ID's digit, the picture "Dark Force Horns
  (M)" could be the item "Dark Force Horns" (1007171) with an added ending, not 1007167.
- A Cash Shop item with one ID and a gender requirement, shown with an added ending, would then lose its ID, since no ID of
  its name has the gender digit. That is a safe failure (no ID rather than a wrong one).
- The orange (improved) "Dark Force Horns (M) (+N)" is still read as "Dark Force Horns" with gender M, which gives no ID
  now. The reviewer judged this unreachable in practice, since Cash Shop equipment is not
  expected to be improved with scrolls.

This needs a collection task (docs/recordings.md, "Collection tasks") once someone has such an item; none has been added yet.

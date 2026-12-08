# Spec

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/inventory`: items on cooldown are named.

## Design

Measured on capture-20261208-122122 against the item's description in -122127: under the band each colour becomes
0.468 times it plus (0, 18, 27) (blue, green, red), within 1; the slot's empty colour becomes (99, 122, 132). The band's top
edge is soft: two rows are neither. Above it the picture is unchanged.

- `slots.cooldown_top`: the first row where the darkened empty colour shows, if nothing below it has the empty colour
  itself; None in a browser's pictures.
- `slots.cooled_alike`: in the fingerprint's part, rows above the edge exactly, rows in the band darkened within 1, the
  edge rows skipped; at least 40 of the item's own pixels compared.
- `items.cooled`: the one kept picture that matches, by name; none or several give None. The inventory uses it only
  when the exact fingerprint is unknown. The count is read with darkened digit colours when the band covers it wholly.
- The learner: a picture under a band is never kept; it is named from the learned pictures in the same way.

## Acceptance criteria

1. capture-20261208-122122's slot 24 reads Return Scroll to My Home, 15, 2030010.
2. No kept picture is taken for a band (test); in the earlier captures no slot is.
3. Every kept picture under a made-up band at rows 8, 12, 16, 20 and 26 is named as itself or not at all, never as
   another, and at least 80% are named (test).
4. Counts are read under the band (test); an unknown item under a band gets no name (test).
5. The learner keeps no picture under a band, and names a learned one under it (test).
6. Full suite, check-rules and tcw validate pass.
7. In the game: an item on cooldown is named in the Debugger.

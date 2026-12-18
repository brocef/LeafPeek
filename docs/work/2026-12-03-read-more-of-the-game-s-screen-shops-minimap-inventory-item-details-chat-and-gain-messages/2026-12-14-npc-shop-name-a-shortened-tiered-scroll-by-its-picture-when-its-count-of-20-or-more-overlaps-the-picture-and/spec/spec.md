# Spec: an NPC shop's shortened scroll is named by its tier under a long count, and within the chosen tab

Line numbers are of main at 44868084.

## Capability changes

`leafpeek.capabilities/reading/shops` changes: the gap about stacks of 20 or more goes. No taxonomy change.

## Problem

"Dagger Attack Scroll:..." can be four items, told apart by the tier's picture (`leafpeek/builtin/shop.py`, `_named`). Two things
stop that, and the row then keeps its shortened name and gets no ID:

1. A count of 20 or more is drawn over the bottom of the part of the picture that is compared by an exact fingerprint.
2. On the player's side the tier is decided among the names of every category, not only the chosen tab's.

## Part 1, measured first

The compared part is 18 x 16 pixels, at rows 6 to 21 of the row's slot. A count, with its outline, begins at row 20. So only the
part's last 2 rows can be covered, and 14 rows (252 pixels) are always left.

| Two tiers | Pixels that differ in the 14 rows | by more than 32 in a colour |
|---|---|---|
| Lesser, Intermediate | 207 | 207 |
| Lesser, Greater | 207 | 204 |
| Intermediate, Greater | 207 | 201 |
| Chaos and any other | 211 | 210 |

- The nearest of the 100 item pictures LeafPeek keeps differs from every tier in at least 221 of the 252 pixels.
- On real rows a count never reaches above row 20. The recordings have 27 items with counts of two digits or more in NPC shops, on
  3,923 rows. The 14 rows were the same on all of them but one, where the pointer's hand was over the picture.
- No stack of 10 or more tiered scrolls in an NPC shop has been recorded. The tests draw counts over the real Dagger picture and
  over all four tiers' pictures.

So the tiers can be told apart safely, and part 1 is built.

## Part 2, measured

Of the 44,479 beginnings of table names, 809 are one kind's four tiers whatever the category, and 12 only within the Use tab:
beginnings of "Bow", "Claw", "Crossbow", "Polearm" and "Spear". The game never shortens a name that far, so nothing a player sees
changes with today's table. It is built because a later table could add a longer one, and it makes the rule simpler.

## Goals

1. A shortened scroll row is named by its tier whatever its count.
2. On the player's side a name of another category changes nothing.
3. Never a wrong tier: every pixel compared must be exactly the same.

## Non-goals

- The player shop, whose slot is cut elsewhere and whose count does not cover the part (`docs/items.md`).
- A browser's pictures, whose colours are never exact.

## Design

- `shop._rows` reads the count first and gives it to `_named`.
- With a count of 10 or more, the 14 rows above it must be exactly one tier's (`items.icon_above`). With a smaller count or none,
  the whole part's fingerprint is looked up as before, since nothing the game draws covers it then. An unread count is treated as
  none, so a row under the pointer gains nothing.
- `items.shown_anywhere` takes the categories to look in. It then does all that `_named` did in three steps.

## Acceptance criteria

1. Each tier is named under counts of 10, 11, 20, 47, 88, 150, 999 and 1,200, and the real Dagger row under 20.
2. One wrong pixel among the 252 names nothing. So does one in the last 2 rows when the count is one digit or absent.
3. A name of another category that begins the same way does not stop the tier on the player's side; one of the same category does.
4. On every recorded frame, no reading becomes wrong or is lost.

## Risks

- Lesser and Chaos have not been seen in an NPC shop. If they are drawn elsewhere they name nothing, as today.

## QA plan (for the orchestrator to post)

One product change, in NPC shops on the player's side.

- Scenario: with 20 or more of one equipment scroll whose name the shop shortens before the tier, open an NPC shop, Use tab, with
  the Debugger on. Expected: the row shows the full name, with the right tier.
- Every other row reads as before.
- Not tested by hand: part 2, which changes nothing with today's items.

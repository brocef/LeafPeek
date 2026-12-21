---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec and all of the code, and looked at the pictures of the labels and of the page. No second reviewer.
- **Full test suite** on the Mac at 461d183d, with main and the branches digit-9 and last-price merged in: 6786 passed, 117 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:** at the largest text size the age, and then the own price, is left out where it does not fit. **Not checked:** the running game, the label on the Windows overlay, and the pictures of the owner's own shop.

## Acceptance criteria

All met, by the builder's tests and figures: 31 of the 33 new tests failed before the code, and the other two failed once their rules were broken on purpose. Copies of both of the owner's databases keep the same rows.

## Autonomous decisions

The spec left seven choices open, and all were taken as it advises. The owner may change any of them at qa:

- Several prices at once are shown as the lowest and the highest.
- All of the player's characters count, and the newest price wins.
- Visits not marked as the own shop never count, also the 8 older ones of the same seller.
- The price is for one item, with the word "each" beside a bundle.
- Nothing new is shown in the player's own shop.
- It has a setting of its own, `show_own_prices`, on at the start.
- There is no list of all last prices on the page. The owner was asked whether they want one.

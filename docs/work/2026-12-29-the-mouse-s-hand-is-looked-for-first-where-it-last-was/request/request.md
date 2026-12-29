# The mouse's hand is looked for first where it last was

While a player's shop is open, LeafPeek searches the whole shop for the mouse's hand in every picture. Without a hand in sight, or while an item is dragged, that costs the most: up to 5.7 ms in the own shop. Shops are now the slowest scenes, with 8.6 to 10.6 ms a picture. A look near the hand's last place, before the wide search, should save about 1 ms. That number is a guess.

## What is wanted

- First a measuring: how often the hand is where it was or near it, and what each part of the search costs. If the saving is small, that is the answer, and nothing is built.
- What is read stays the same for every stored picture, also with a hand that is covered in part, two places that fit, a hand that jumps, and pictures that do not follow one another.
- The reader's answer for a single picture must not depend on the pictures before it. The last place may only change the order of the search, or prove that the wide search is not needed.
- It works in a web page (WebAssembly) too. The way for a browser's pictures may stay as it is.
- Numbers before and after.

## Origin

The measuring of 28 December 2026, and the owner's yes to this step on 29 December 2026.

## References

- 2026-12-28-leafpeek-needs-less-than-half-of-the-computer-time-for-each-picture-and-its-plugins-start-without-a-crash: the first two steps, which left this out
- `rust/reader/src/pointer.rs`: the search for the hand

No blockers.

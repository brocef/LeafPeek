# The world stays known during a visit to the Cash Shop at 2560 x 1440

A bug. ("bug" is no registered tag of this project, so the item has none.)

## What and why

At 2560 x 1440 LeafPeek forgets the world during a visit to the Cash Shop, though no other world can be entered from there. The Cash Shop has no status bar, and at this size
the world ends 5 seconds after the last picture that shows one. In the owner's recording of 2026-12-26 a visit took 10.8 seconds from bright to bright, and the world was lost.
It then stays unknown until the next login, or until the window "Change Channel" is opened.

## Product changes

- **Changed:** at 2560 x 1440 the world stays known while the Cash Shop is open, however long, and after leaving it.

## Out of scope

- Keeping the world on any unknown screen. The owner says that the resolution and full screen can be changed in play and on the screens before it, so a login could pass unseen.
- Keeping the channel.
- Hiding the overlay in the Cash Shop.

## Constraints

- A wrong world is worse than none.
- Nobody knows yet whether the size can be changed while the Cash Shop is open. It is taken as possible.
- One visit, at one size, on one computer is all that was recorded. Whole pictures of it exist only on the Windows computer.

## References

- `tests/fixtures/windows/cash-shop/`: 25 cuts from three to four pictures of that visit; the only material on this Mac.
- `docs/design.md`, section 7.4: the rules for how long the world is known.
- The item `2026-12-25-the-world-chosen-at-login-is-read-at-2560-x-1440-too-without-the-channel`: where the 5 seconds come from.

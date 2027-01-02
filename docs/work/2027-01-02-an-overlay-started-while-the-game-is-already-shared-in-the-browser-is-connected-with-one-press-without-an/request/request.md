# An overlay started while the game is already shared in the browser is connected with one press, without an address to paste

The owner, on 2 January 2027, while testing on Windows: "Okay so this has been bothering me. I feel like if I have LeafPeek running in the browser with my screen sharing already going and then I start the Overlay afterwards, I should be able to connect the Overlay with LP in then browser without much difficulty."

## What happened

The game was shared on the local site, in development mode (main at 606921da8). The overlay was started afterwards, without `--join`. It had a key kept for that address, printed "Share the game on localhost:3000 to start. If the page does not know this overlay, start it with --join", and told of no connection some minutes later. What the page said was not seen, so the cause is open: the browser may have had no key or another one, or may not have allowed access to programs on the computer. The day before, in a demonstration, the owner also had to ask what belongs in the field "connect with this address".

## What should change

- With the game shared and the overlay started, in either order, the page that shares offers to connect it. The player presses once, and needs neither an address, nor an option such as `--join`, nor the terminal.
- An overlay whose key the page does not know can be joined anew in the same way.
- Where the browser does not allow it, or something else stands in the way, the page says so and what to do.

## What must stay

Only the player's own page can draw on the game, only the player's own overlay learns what the page reads, the player acts before the two are joined, and no secret stands in a log or reaches the site's server. A person reviews each change to `rust/link/` before it is merged.

## To settle in the spec

- The cause of today's case, first.
- The spec of 26 December turned down finding the overlay by itself, since any program that answers at the port could say that it is the overlay. One idea of the Windows session, decided by nobody: the page looks for the overlay after the press, both show the same short number, worked out from fresh keys of both sides, and the player confirms that they match. Each side has to be bound to its key before it sees the other's, or a program in between could choose a matching one. The overlay can show its number on the game's screen.
- Whether the field for pasting an address is then still needed, for instance where the overlay opens another browser.

## Origin

The owner's test on Windows on 2 January 2027, passed on by the Windows session.

## References

- leafpeek.work/2026-12-26-official-web-app-connect-the-overlay-for-the-first-time-from-the-tab-that-already-shares-the-game-and-keep: the field for the address, built and at qa. It does not meet this wish.
- docs/design.md, section 2, "The overlay joined to a page in the browser"

## Added 2027-01-02

The owner added, as a requirement: "I should not need to open any new tabs, refresh the browser (which stops sharing) or anything like that".

So the whole joining happens in the tab that already shares, whichever of the two was started first. No other tab is opened, by the player or by the overlay, and nothing makes the player load the page again, since that ends the sharing.

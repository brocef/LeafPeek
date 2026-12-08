# Market Analyzer overlay: how far each shop row's price is from the market's

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

The Market Analyzer's user story "visually alert the user to good and bad deals when they see them". Beside each row of
another player's shop, the percent difference between its price and the observed market price, coloured by value:
progressively greener below market value, progressively redder above it, black at 0%. Settings: deal overlay visible;
good deal threshold (-10, that is 10% under market value); bad deal threshold (10); lookback period in days for the
market price (7). Shown with the Debugger off.

## Assumptions

- Black text must stay readable on the game; the spec says how (an outline or a backing, for example).
- Rows without a market price (too few observations) show nothing rather than a guess.

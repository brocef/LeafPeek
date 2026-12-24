QA plan

**This is tried together with the overlay beside the site,** since the site is the first page whose pictures the overlay draws. You need that item's set-up: Windows, Chrome, the game, and the overlay joined to the site.

1. **Full screen.** Share the game's window and open a player shop. The marks lie on the rows, not above or below them.
2. **In a window.** Set the game to a window and share it again. The marks lie on the rows here too. If the overlay says instead that the shared window is not the game's, note the size of the game's window and keep
   `logs/overlay.log`.
3. **The whole screen.** Share the whole screen. Only the dock is there, with "Share the game's window, not the whole screen."
4. **A tab.** Share a tab. The same, with "not a tab".
5. **Back.** Share the game's window again: the cards and the marks return.
6. **As before.** `leafpeek run --overlay` draws as it did.

**Not tested here:** a Mac with a share from the site, monitors with different scaling, the overlay on another computer.

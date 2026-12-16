## Changed

- When a window such as the inventory covers the middle of the left side, the card above it shows fewer lines and stays in
  place, rather than moving below the window or folding to its title. It shows at least 4 lines; with less room than that
  above the window, it goes below it as before.
- When a card above grows and leaves less room at the bottom of the left side, the card below it shows fewer lines at once,
  rather than folding to its title for 3 seconds first. It folds only when fewer than 4 lines fit.
- A card is never kept at the bottom of a column past where that column ends (above the chat box, or the status bar):
  when it no longer fits there, it moves to the next column at once.

Two small notes from the review of the overlay beside a page of the player's browser (merged 24 to 25 December 2026):

- `Screen.shapes` (`leafpeek/host/screen.py`) makes an entry under the kept places for each size of the picture it sees, also when nothing was ever dragged at that size. While a shared window is being resized, each size on the way leaves an empty entry for as long as the overlay runs. The file is not touched: empty entries are left out when it is written.
- `Overlay._told` (`leafpeek/overlay.py`) reads the whole traceback of an error and then uses its last five places. For an error deep inside many calls that is wasted at every drawing while the error lasts.

Nothing that the player sees changes.

In a table's row without an `id`, a button in a cell is drawn with its text cut: "Reset" becomes "R…". The column's width seems to be counted without the button's own padding (`leafpeek/host/overlay_layout.py`, where the column widths are taken with `click=None`).

Origin: found by the worker of "On the overlay, the tone of a stat, a progress bar and a table row is lost"; on main before that change too. Not reproduced by the orchestrator.

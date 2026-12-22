Two small faults of the overlay's layout (`leafpeek/host/overlay_layout.py`), both older than the change that found them:

- **Buttons in neighbouring table rows without an `id` overlap by 4 pixels.** A button is as high as the least size to click, which is more than the row's height.
- **A `row` part wider than its card may draw its "…" outside the card,** as tables did. Read in the code, not reproduced.

Origin: found by the worker of the two items on tables of 2026-12-22. Not reproduced by the orchestrator.

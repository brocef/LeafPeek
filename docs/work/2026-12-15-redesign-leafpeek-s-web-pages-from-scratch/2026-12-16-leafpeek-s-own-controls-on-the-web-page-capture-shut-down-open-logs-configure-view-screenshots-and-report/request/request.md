# LeafPeek's own controls on the web page

Once `leafpeek run` shows the web page by default and the overlay only with `--overlay`, LeafPeek's own controls are
still only in the overlay's settings window: Capture, Shut down, Open logs, Configure, View screenshots and Report issue.
A player without the overlay cannot reach them. Bring them to the web app.

The web app's spec (part 1) leaves them out: they need new messages from the page to the host, and each needs its own safety
checks (Shut down from a page, opening folders on the player's computer).

## Origin

Split out of part 1's spec (2026-12-16). The overlay opt-in item's spec expected part 1 to bring these to the page.

## References

- `2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay`: spec decision 5.
- Part 1's spec, "Out of scope".
- The settings window's code in `leafpeek/host/settings_window.py`.

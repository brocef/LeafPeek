# Tell UI Size Default at exactly double size from Ideal, so that a smoothed interface is not partly read

UI Size Default normally enlarges the interface by an amount LeafPeek does not read, and LeafPeek says so. In some cases the amount is exactly 2, the size it
does read, because Ideal doubles the interface from 1440 pixels tall. One such case is the game in full screen at 1280 × 720 on a 2560 × 1440 screen.

Ideal copies each pixel exactly. Default may smooth the picture instead. Then LeafPeek takes it for Ideal and reads part of it, with letters that are not
exact. What should happen is one of two things: such a picture is read in full and correctly, or the player is told that the setting is not supported.

**Not known yet:** whether Default at exactly double size looks different from Ideal at all. Design 6.2 says milestone 0 could not check it, because no screen
there was tall enough. The reviewer found the partial reading with made pictures, not in the game.

**First step:** a collection task for Windows with a 2560 × 1440 screen: UI Size Default, full screen at 1280 × 720, with the filter off and on, and the same
with Ideal. If the pictures are the same, only the documents change.

## Origin

The independent review of 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting, on 2026-12-18. That item leaves out the sizes LeafPeek
reads, 1 and 2, on purpose.

## References

- docs/design.md 6.2, the table of enlargements ("whole step above 1×").
- docs/findings-m0.md, "Not collected".
- `leafpeek/builtin/status_bar.py`, how the status bar is found at double size.
- tasks/ui-size-default-windows.yaml, which comes with the item above: it covers 1920 × 1080, not this case.

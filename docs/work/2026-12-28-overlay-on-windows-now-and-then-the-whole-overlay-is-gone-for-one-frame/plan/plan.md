# Plan

Written after the mend, as the spec. What was done, in this order:

1. **The rule**, `rust/windows/src/stacking.rs`: `Contest` with `eased`, and tests for each criterion of the spec: one window that insists, two beside each other, gone and come again, a new one at each look, the overlay's windows wrongly placed, windows that take clicks, the game topmost, another LeafPeek.
2. **Its use**, `rust/windows/src/canvas.rs`: the canvas keeps the `Contest` and counts how often the windows are placed anew (`placed`, for tests).
3. **The live test**, `rust/windows-dev/tests/own_overlay.rs`: a window of its own that raises itself every few milliseconds. First with the stacking of before, which has to fail, then with the mend.

## Documentation Sync

- `docs/design.md`, the part on stacking: the decision and its price.
- `docs/release-notes/upcoming/`: one line under "Fixed".
- No other entry fires: no option, no setting and nothing in what is read changes.

## Verification

The live test shows windows, so it runs only on the owner's word with the game closed. The whole suites run on Windows and on the Mac before the merge.

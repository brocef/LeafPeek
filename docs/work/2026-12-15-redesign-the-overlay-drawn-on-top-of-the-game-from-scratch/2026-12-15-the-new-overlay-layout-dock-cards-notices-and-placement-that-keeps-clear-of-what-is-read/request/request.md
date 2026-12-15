## What and why
Part 4 of the overlay redesign: replace the toolbar, the panels and the notice line in `leafpeek/host/screen.py` with the dock, cards and notices of the parent's spec and mockups.

## Product changes
The dock with plugin chips, foldable and movable cards, separate notices, keep-out placement and dimming, text size applied everywhere.

## Out of scope
The settings window (part 5); the plugins' own content (part 6).

## Constraints
Never takes the keyboard; places kept per picture size in `overlay.json` as now; parent's acceptance criteria 3, 4, 5 and 7.

## References
- Parent: `spec/spec.md` ("Where things go", "The dock", "Cards", "Notices", "Keep-out areas"); `spec/mockups/play.html`, `shop.html`, `states.html`.

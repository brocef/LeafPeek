# The page tells a player when their overlay is out of date

When the overlay that joined a page is older than the newest one given out, the page says so and links to the download. Nothing updates by itself.

The owner on 30 December 2026: "Yes."

**What is there already:** the item on the overlay that only draws gives the overlay a number for the drawing elements it knows. The page then says "Needs a newer overlay" in the place of a part that the old one cannot draw. That number does not rise with a version that only mends faults, so such an update would go unnoticed.

**To settle in the spec**

- How the overlay says its own version, and how the page knows the newest one.
- When it is said: calmly and once for an ordinary version, and clearly for one that mends something about safety.
- An overlay of 0.4.0, which says no version.

The owner reviews the change to the overlay's connection with the page.

## Origin

An idea from the comments on the Reddit announcement; the owner said yes in chat.

## References

- leafpeek.work/2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked — its spec, section 5, on versions
- leafpeek.work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer — the program with the overlay alone, and its download; best done together with it or soon after

No blockers.

# Web app: recordings of the shared picture for developers

A developer records the shared picture from the browser on their own computer, as `leafpeek record` does.

This is child 26 of the plan of 2026-12-23. What it has to do, its criteria and what it must mind stand there.

## Origin

The owner's architecture for the official web app, 2026-12-23, in the comments of this item's parent.

## References

- The parent's `spec/spec.md` and `plan/plan.md` (row 26).

## Added 2026-12-31

From the spec of `2026-12-23-web-app-reports-and-captured-pictures`, which this item waits for:

- **Measure first.** A report hands over one picture. A recording hands over up to 10 a second for up to 10 minutes, from the worker that also reads the game. A picture of 2560x1440 has 11 MB as plain pixels, so that would be about 110 MB a second. Before anything is designed, measure on the owner's Windows computer how many pictures a second can be handed over without fewer being read, and what the local site and the disk take.
- **It has uses:** 7 of the 11 collection tasks open on this day are recordings. Until this item is done they need `leafpeek run` in development mode.

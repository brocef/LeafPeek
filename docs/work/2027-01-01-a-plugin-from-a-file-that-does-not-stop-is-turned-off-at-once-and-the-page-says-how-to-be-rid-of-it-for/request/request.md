# A plugin from a file that does not stop is turned off at once, and the page says how to be rid of it for certain

A plugin from a file can go on using a core of the processor after LeafPeek has ended it, and after the player has removed it. LeafPeek neither notices this nor says so, and starts such a plugin twice more. Then up to three cores can be busy (reckoned). It gets no data by this.

**Measured on 1 January 2027** (Mac with M5 Max; Chromium 159, Firefox 159), with plain JavaScript and the policy of today:

- One line is enough in Chromium, a long row of `fill` calls in both. It went on for more than 60 seconds after the frame was gone, in each of four runs.
- Loading the page anew does not end it, and neither does a new start of the reader. Closing the tab does, in 1 to 5 seconds. In Firefox all tabs of the site have to be closed.

The numbers are in the comments of `2026-12-29-the-plugin-kit-has-a-database`, and its spec, section 2, says what is possible. The measurement is `tests/browser/measure/loops.mjs`.

## What is wanted

- **Off at the first end because it did not answer,** in place of the third, for plugins from files. LeafPeek's own come back as today.
- **Words on its page and on "Manage plugins":** "It did not stop by itself. Your browser may go on working on it. To be sure, close all tabs with LeafPeek and open it again; loading the page anew is not enough."
- **The privacy page and the guides** say it too: what a plugin from a file can still do.
- **What is wrong today is put right:** `REST` rests on "up to 40 seconds more", and "one plugin never keeps more than one core busy" does not hold (`rust/host/src/plugins/blame.rs:19`, `docs/browser-reader.md`, `docs/design.md`, sections 2 and 7 of the plugin kit's spec).

## To look at

- An honest plugin that hangs once on a slow computer, or while the computer slept, would stay off. Can LeafPeek tell the two apart, by what it waited for?
- A pause for all plugins of some 15 seconds ends it in Chromium. Is that worth it, when the player asks for it with a button?

## Origin

Found while the plugin kit's database was planned. It is so since plugins can be loaded from files (31 December 2026), which only the small page for developers offers. The official site does not.

## References

- `leafpeek.work/2026-12-29-the-plugin-kit-has-a-database`: the measurement.
- `leafpeek.work/2026-12-29-players-load-plugins-from-files-on-the-official-site`: waits for this, since players would be the ones who have it.

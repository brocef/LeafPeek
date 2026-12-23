## Fixed

- A plugin that does not end when asked, and that you turned off just before stopping LeafPeek, no longer goes on running after
  LeafPeek has stopped. LeafPeek then takes 2 to 3 seconds to stop, and at the very most about 8.

## For plugin authors

- A program can now run LeafPeek's host step by step, without threads and without starting programs, with the plugins inside its own
  Python (docs/displays.md, "Without threads"). It is meant for LeafPeek in a web browser, and no page uses it yet.
- Most Python plugins run there unchanged. docs/plugins.md, "In the host's own Python", says what is different, above all that code after
  `plugin.run()` runs at the start and not at the end.

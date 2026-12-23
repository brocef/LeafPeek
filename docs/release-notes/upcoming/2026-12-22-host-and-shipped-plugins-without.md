## For plugin authors

- A program can now run LeafPeek's host step by step, without threads and without starting programs, with the plugins inside its own
  Python (docs/displays.md, "Without threads"). It is meant for LeafPeek in a web browser, and no page uses it yet. `leafpeek run` works as before.
- Most Python plugins run there unchanged. docs/plugins.md, "In the host's own Python", says what is different, above all that code after
  `plugin.run()` runs at the start and not at the end.

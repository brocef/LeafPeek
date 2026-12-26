## Fixed

- On Windows, a settings file that another program had open for a moment (an editor that saves, a virus scanner) could be taken for a damaged one: LeafPeek put it aside as
  `.broken-…`, wrote a new one, and lost a change you had just made in the file. It now tries again, and leaves the file alone until it can be read. A change you make on the
  page or the overlay meanwhile holds, and is saved a moment later.
- A plugin you turned off no longer starts for a moment when its settings file is held open while LeafPeek starts.
- When the core's settings file stays held open, `leafpeek run` says so and ends. Before, it kept everything of that run in the usual data folder, also when you had chosen another.
- `leafpeek items` says in one line that its list is held open.

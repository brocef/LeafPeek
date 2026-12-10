# Plugins: use one name for apps and plugins, and for sessions

## What and why

The design and the taxonomy call a program that connects to the core an "app", while the project owner, the code and
`docs/plugins.md` call it a "plugin". And the word "session" means two different things: in the design and the
taxonomy it is one character in one game window (a stretch the core starts and ends by itself), and in the
Progression Tracker it is what the player starts, pauses and ends with buttons on the game. A reader of the design,
or a plugin author, cannot tell which is meant. Choose one name for each thing, and use it everywhere.

The owner has already chosen the first: the word is **plugin**, not "app" (passed on by the team lead when this item was planned, 2026-12-10).
For "session", which meaning keeps the word, and what the other is called, is for the spec to recommend.

## Product changes

None that change what anyone can do. Words change:

- documents, the taxonomy and the capabilities ledger say "plugin" where they said "app";
- one of the two meanings of "session" gets another name, in documents, records, code and, where the player or a
  plugin author sees it, in text and names they see.

## Out of scope

- Turning automatic recordings into a setting. That half of the first request is done (see "Narrowed 2026-12-09").
- Any change to what LeafPeek reads, records or shows, other than the words used.
- Rewriting the records of other work items in `docs/work`; they keep the words of their day.
- Other uses of the words that mean something else: a Mac "app" (an application such as `iTerm.app`), a "web
  application", pytest's "session", an operating-system process "session".

## Constraints

- No data the player has kept may become unreadable: files and folders in the data folder (`~/LeafPeekData` or
  `LEAFPEEK_DATA`), settings keys, database columns and JSON keys keep being read under their old names, or are moved
  with the safe move in `leafpeek/plugin.py`.
- The public interfaces are labelled unstable, version 0.x (design section 1.3), so names plugins use may change; the
  spec says whether an old name must keep working for a while.
- Each step of the work leaves the whole test suite passing.

## References

- `docs/plugins.md`: what a plugin is today, and the event message a plugin receives (`kind`, `session`, ...).
- `docs/design.md` sections 3 (terms), 7.4 (characters and sessions), 12.3 (apps and the app protocol), 12.5 (the
  host), 12.8 (drawing on top of the game) and open question 10: where the two words are defined and used.
- `docs/taxonomy/` and `docs/capabilities/`: the records that hold the words as identifiers.
- `leafpeek/plugins/progression_tracker/main.py`: the tracker's sessions, its buttons and its files.
- The review of the spec for plugins, 2026-12-03, findings 7 and 8, which raised this.

## Narrowed 2026-12-09

This item first also asked for automatic recordings to become a setting. That half is done by the configuration item
(2026-12-08-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted):
the core's `record_moments` and `debug_pictures` settings (leafpeek/host/settings.yaml, used in
leafpeek/host/diagnostics.py). Its blocker on that item is removed (that item's spec review 1, finding 12, and plan
step 11).

## Origin

The review of the spec for plugins, 2026-12-03 (findings 7 and 8).

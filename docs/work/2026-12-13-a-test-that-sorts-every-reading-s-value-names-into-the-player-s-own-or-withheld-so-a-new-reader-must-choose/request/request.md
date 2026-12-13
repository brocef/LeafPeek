# Every reading's value names sorted into "the player's own" or "withheld"

The Report menu item (leafpeek.work/2026-12-13-debugger-plugin-a-report-menu-that-captures-the-screen-with-what-leafpeek-read-for-things-it-failed-to)
saves everything LeafPeek read from a picture in `readings.json`, replacing other players' words with "withheld". Today only
`player_shop`'s `title` and `seller` are withheld (`WITHHELD`, planned for leafpeek/host/readings_file.py). A new reader of
another player's text (a party list, chat) would be saved as text unless someone remembered to add it.

Asked for: a test that lists, for every reader of `BUILT_IN_EXTENSIONS` (leafpeek/engine/loop.py:26), every field of its
value, each marked "the player's own" (or the game's own, such as item names) or "withheld", and fails when a reader or a
field appears that the list does not name, so that whoever adds one must choose. `WITHHELD` is built from, or checked against,
that list.

## Origin

Spec review round 1 of the Report menu item, 2026-12-13 (orchestrator's decision J).

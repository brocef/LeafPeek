# A plugin uses another plugin's data only where the player has allowed it

Each plugin has files and a database of its own, and reaches nobody else's. That stays the rule. What is missing is a way to allow an exception: a plugin that wants another plugin's data asks for it, and gets it only after that was granted explicitly.

The owner on 1 January 2027, when asked who may have a database: "I'm thinking that plugins should be restricted to using their own table in the database, they shouldn't be able to access data from other plugins unless granted that permission explicitly. That being said, let's leave a permissioning system as a follow-up in the backlog since it needs a lot of planning and consideration."

So until this item is done, no plugin reaches another plugin's data in any way.

## To plan, among other things

- Who grants it: the player, the plugin whose data it is, or both.
- What is granted: everything, named tables or views, reading alone or writing too.
- How the other plugin can change its tables without breaking the ones that read them.
- How the player sees what was granted, and takes it back.
- What holds for plugins from files, whose makers nobody knows, and for data with other players' names.

## Origin

The owner's answer to question 11.3, asked for `2026-12-29-the-plugin-kit-has-a-database`.

## References

- `docs/work/2026-12-29-the-plugin-kit-has-a-database/` — each plugin's own database, which this builds on
- `rust/host/src/plugins/loaded.rs` — what the player agrees to today when a plugin is loaded from a file

Blocked by leafpeek.work/2026-12-29-the-plugin-kit-has-a-database: there is no data in a database to share before that is done.

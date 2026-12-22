**The owner's thought, 2026-12-22.** To cut costs at the start, and for more privacy and decentralization, the web app could keep its data in the player's browser instead of in Postgres. Plugins that a player loads themselves could never use the site's database. So: "Let's consider making a good abstraction layer for persisted data so that storing values in the local browser or storing in the postgres database 'feels' similar from an API standpoint."

**What is there today**
- Each plugin has a folder of its own, `plugin.data_folder`, and writes files there as it likes. The Market Analyzer keeps an SQLite database in it. The host keeps settings in files.
- Postgres holds only accounts and sign-ins. No plugin data is in it yet, so nothing has to be moved.

**To weigh in the spec**
- **A small interface**, such as named values and lists of records that are added to and asked for by time or key, with one meaning in every place. No SQL in it, or a browser and Postgres would have to behave alike in every detail.
- **Where it lies:** a folder on the computer, the browser's storage, an account. The plugin does not know which. Whether an account's copy is a third place, or only a copy of the browser's that is kept in step.
- **The folder stays** for plugins that want files. In a browser it may be a stored folder that Python sees as an ordinary one.
- **Limits of a browser's storage:** it belongs to one browser on one computer, is lost when site data is cleared, and the browser may clear it by itself unless the site is allowed to keep it. So a way to save everything to a file and bring it back is needed from the start.
- **Keeping plugins apart:** none reads another's data; a stranger's plugin has a limit on how much it keeps.
- **What sign-in is for**, if nothing is kept on the server: data on several computers, and later whatever players share.

**Waits for** the findings of `2026-12-22-could-the-player-s-browser-read-the`, which also try the browser's storage.

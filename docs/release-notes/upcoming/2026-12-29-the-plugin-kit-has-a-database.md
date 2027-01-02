## Changed

- If you have LeafPeek's reader on a page of your own: the policy of `plugin-frame.html` is another one now, with `'wasm-unsafe-eval'`. Take it anew from LeafPeek's files, or no plugin with a database starts. Give out the new files `plugin-database.js` and `plugin-store.wasm` too (docs/browser-reader.md, "How a plugin is shut in").

## For plugin authors

- With the kit, a plugin can keep a database: write `database: true` in the manifest, and ask its records with SQL by `leafpeek.database`. It works the same in the browser, with `leafpeek run` and in a test. For a plugin from a file it counts in the 5 MB that its files may have (docs/plugins.md, "A database", with the example `boss-log.js`).
- All of a database lies in the computer's memory, twice. So sum up or remove what your plugin no longer needs.
- A plugin with a database has 60 seconds to start in place of 10. Players read before loading that it keeps one, and while it opens that it is still starting.

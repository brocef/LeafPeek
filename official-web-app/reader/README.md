# The reader's files, for `npm run dev`

LeafPeek's reader runs in the player's browser, as a worker. With `npm run dev`, its files are given out from this folder. Git ignores everything here but this page.

- **What belongs here:** one folder for each version, named by it, with plain files in it: `<version>/worker.js` and what that loads. No folder stands in it, and nothing compressed.
- **Names** hold only letters, digits, `.`, `_` and `-`. A version begins with a letter or digit, and no file with a `.`.
- **Changed files need a new version.** A browser keeps every file but `worker.js` for a year.
- **Who puts it here:** `npm run dev`, at each start, out of LeafPeek as it stands in this clone. It runs `tools/build_reader.py --rust --to official-web-app/reader`
  (`scripts/reader.ts`), and removes the version that it made before. The first time takes some minutes, since Rust compiles the reader.
  `shared/which-reader.ts` says which of the two readers it makes; for the one in Python it downloads 20 MB once.
- **It needs Python 3.13 or newer,** in the repository's `.venv` or on the `PATH`, and Rust ([browser-reader.md](../../docs/browser-reader.md#the-reader-in-rust)). When the files cannot be made, `npm run dev` says why, and starts with the version
  that was made last, or without a reader.
- **A folder of your own** may stand here too. The page gets the version whose folder was changed last.

In Docker this folder is not used: there the files come from the stage `reader` of the `Dockerfile`. See [docs/design.md](../docs/design.md), "The reader's files".

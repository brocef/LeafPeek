# The reader's files, for `npm run dev`

LeafPeek's reader runs in the player's browser, as a worker. With `npm run dev`, its files are given out from this folder. Git ignores everything here but this page.

- **What belongs here:** one folder for each version, named by it, with plain files in it: `<version>/worker.js` and what that loads. No folder stands in it, and nothing compressed.
- **Names** hold only letters, digits, `.`, `_` and `-`. A version begins with a letter or digit, and no file with a `.`.
- **Changed files need a new version.** A browser keeps every file but `worker.js` for a year.
- **Who puts it here:** nobody yet, since nothing makes these files so far. Until then the app runs without a reader.

In Docker this folder is not used: there the files come from the stage `reader` of the `Dockerfile`. See [docs/design.md](../docs/design.md), "The reader's files".
